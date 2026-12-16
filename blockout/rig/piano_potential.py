"""Bounded native piano candidate generator; experimental, not the controller.

One fixed wrist orientation per graph, native joint coordinates and finite
lateral/height wrist seeds. Hand ownership is an explicit caller decision.
Geometry is the existing effector/section-envelope proxy, NOT rendered skin.
"""
from dataclasses import dataclass
import itertools
import math

import numpy as np

from .hand import HandRig
from .hand_potential import (Budget, BudgetExceeded, Duty, Layer, Limits, State,
                             Weights, solve_matrix)


@dataclass(frozen=True)
class NativeSpec:
    wrist_offsets: tuple = (-.012, 0., .012)
    height_offsets: tuple = (0., .010)
    prepare_next: bool = True
    iterations: int = 8
    max_solves: int = 2048
    target_depth: float = .9
    minimum_hold_depth: float = .8
    contact_tolerance: float = .002
    environment_tolerance: float = .0005
    minimum_self_clearance: float = -.0005
    joint_speed: float = 12.
    joint_acceleration: float = 200.
    wrist_speed: float = 1.
    wrist_acceleration: float = 15.
    attack_lead: float = .03
    release_tail: float = .08


class NativeMatrix:
    """Build once, score with interchangeable soft weights, inspect matrices."""
    def __init__(self, duties, times, side, *, spec=NativeSpec(), budget=Budget()):
        from blockout import piano
        self.piano, self.spec, self.budget = piano, spec, budget
        if not piano.SOFT_ENV:
            raise ValueError('Native matrix requires metric SOFT_ENV residuals, not aggregate squared penalties')
        self.duties = tuple(duties)
        self.by_id = {d.source_id: d for d in self.duties}
        if side not in ('L', 'R'):
            raise ValueError('Explicit hand side L or R required')
        self.side = side
        for name in ('iterations', 'max_solves'):
            value = getattr(spec, name)
            if type(value) is not int or not 1 <= value <= (32 if name == 'iterations' else 65536):
                raise ValueError(f'Finite positive native {name} budget required')
        if type(spec.prepare_next) is not bool:
            raise ValueError('prepare_next must be Boolean')
        for name in ('wrist_offsets', 'height_offsets'):
            values = np.asarray(getattr(spec, name), float)
            if (values.ndim != 1 or not 1 <= len(values) <= 9 or not np.isfinite(values).all()
                    or len(set(values)) != len(values) or np.any(abs(values) > .05)):
                raise ValueError('One to nine unique finite wrist offsets within 50 mm required')
        for name in ('joint_speed', 'joint_acceleration', 'wrist_speed', 'wrist_acceleration',
                     'contact_tolerance', 'attack_lead', 'release_tail'):
            value = getattr(spec, name)
            if not math.isfinite(value) or value <= 0.:
                raise ValueError(f'Positive finite native {name} required')
        if (not 0. < spec.minimum_hold_depth <= spec.target_depth <= 1. or
                not math.isfinite(spec.minimum_self_clearance) or
                not math.isfinite(spec.environment_tolerance) or spec.environment_tolerance < 0.):
            raise ValueError('Finite native depth and clearance thresholds required')
        self.rig = HandRig(side)
        self.keyboard = {k['pitch']: k for k in piano.keyboard()}
        # A common reference is essential: no subtracting rotvecs in different frames.
        frame = piano.hand_frame_from_plan(1 if side == 'R' else -1, 0., 0., 0.)
        self.rotation, _ = self.rig.root_from_hand_frame(frame, np.zeros(3))
        self.frame = frame
        n = len(self.rig.lo)
        self.limits = Limits(tuple(np.r_[[-1., -.25, -.03], self.rig.lo]),
                             tuple(np.r_[[1.5, .10, .18], self.rig.hi]),
                             (spec.wrist_speed,)*3+(spec.joint_speed,)*n,
                             (spec.wrist_acceleration,)*3+(spec.joint_acceleration,)*n,
                             spec.wrist_speed, spec.wrist_acceleration)
        times = tuple(times)
        # Validate the source, time coverage and budgets before optimization.
        solve_matrix(tuple(Layer(t, ()) for t in times), self.duties, self.limits, budget=budget)
        if any(d.pitch not in self.keyboard for d in self.duties):
            raise ValueError('Out-of-keyboard duties are retained but unsupported by this native adapter')
        self.roles, self.solve_count = {}, 0
        layouts, counts = [], []
        for time in times:
            # At a release boundary also retain the just-ending contact pose:
            # omitting it would force the finger to lift BEFORE the source ends.
            physical = tuple(d for d in self.duties if d.start <= time <= d.end)
            pitches = sorted({d.pitch for d in physical})
            fingers = tuple(itertools.combinations(range(5), len(pitches))) if len(pitches) <= 5 else ()
            count = len(fingers)*len(spec.wrist_offsets)*len(spec.height_offsets)*(2 if spec.prepare_next else 1)
            layouts.append((time, physical, pitches, fingers)); counts.append(count)
        if (any(c > budget.max_states_per_layer for c in counts) or
                sum(a*b for a, b in zip(counts, counts[1:])) > budget.max_edges or
                sum(counts) > spec.max_solves):
            raise BudgetExceeded('Native candidate request exceeds declared solve/state/edge budget; no pruning')
        self.layers = tuple(self._layer(*layout) for layout in layouts)

    def _geometry(self, pose):
        x = np.r_[pose[:3], np.zeros(3), pose[3:]]
        rr, rp, points = self.rig.points(x, self.rotation)
        rots = self.rig._rots
        pads = np.asarray(self.rig.effectors(points, rots))
        samples = [ch.samples(p, r) for ch, p, r in zip(self.rig.chains, points, rots)]
        clearances = self.rig._skin_clearances(self.rig._skin_geometry(points, rots))
        return rr, rp, pads, samples, clearances

    def _layer(self, time, physical, pitches, fingerings):
        piano, rig, spec = self.piano, self.rig, self.spec
        active_ids = {d.source_id for d in physical if time < d.end}
        next_time = min((d.start for d in self.duties if d.start > time), default=None)
        upcoming = sorted({d.pitch for d in self.duties if d.start == next_time}) if next_time is not None else []
        anchor = pitches or upcoming
        if not anchor and self.duties:
            last = max(self.duties, key=lambda d: d.end)
            anchor = [last.pitch]
        states = []
        # The relaxed pads anchor wrist placement to actual native proportions.
        _, rest_pos = rig.root_from_hand_frame(self.frame, np.zeros(3))
        _, _, points = rig.points(np.r_[rest_pos, np.zeros(3), rig.q_rest], self.rotation)
        home = np.asarray(rig.effectors(points, rig._rots))
        for fingers, dx, dz, preparation in itertools.product(fingerings, spec.wrist_offsets,
                spec.height_offsets, (False, True) if spec.prepare_next else (False,)):
            order = fingers if self.side == 'R' else fingers[::-1]
            mapping = dict(zip(pitches, order))
            roles = tuple((d.source_id, mapping[d.pitch]) for d in physical)
            assignments = tuple((sid, f) for sid, f in roles if sid in active_ids)
            targets, weights = [None]*5, [0.]*5
            near_black = any(piano.is_black(p) for p in pitches)
            for p, f in mapping.items():
                target = piano.contact(p, near_black, f)
                key = self.keyboard[p]
                from blockout.rig_qa import key_surface
                target[2] = key_surface(key, target[1], spec.target_depth)
                targets[f], weights[f] = target, 20.
            placed = [(self.keyboard[p]['x']-home[f, 0]) for p, f in mapping.items()]
            shift = float(np.mean(placed)) if placed else (float(np.mean([piano.key_x(p) for p in anchor])) if anchor else 0.)
            readiness, ready_fingers = {}, {}
            free = set(range(5))-set(mapping.values())
            for p in upcoming:
                if p in mapping or not free:
                    continue
                compatible = [f for f in free if all((f-g)*(p-q)*(1 if self.side == 'R' else -1)>0
                                                    for q, g in mapping.items())]
                if not compatible:
                    continue
                f = min(compatible, key=lambda f: abs(home[f, 0]+shift-piano.key_x(p)))
                point = piano.contact(p, any(piano.is_black(q) for q in upcoming), f)
                point[2] += .012
                readiness[f] = point
                ready_fingers[p] = f
                if preparation:
                    targets[f], weights[f] = point, 3.
                free.remove(f)
            upcoming_ids = {d.source_id for d in self.duties if d.start == next_time}
            for d in self.duties:
                if d.source_id in upcoming_ids and d.pitch not in mapping:
                    if d.pitch in ready_fingers:
                        roles += ((d.source_id, ready_fingers[d.pitch]),)
            reference = np.array([rest_pos[0]+shift+dx, rest_pos[1],
                                  rest_pos[2]-float(np.mean(home[1:4, 2]))+dz])
            depth = {p: spec.target_depth for p in pitches}
            # Idle digits need a positive hover duty, not just a rest penalty:
            # the calibrated rest pose itself can depress adjacent keys.
            for f in range(5):
                if targets[f] is None:
                    hover = home[f]+reference-rest_pos
                    hover[2] = max(hover[2], piano.BLACK_H+.014 if hover[1] >= piano.WHITE_L-piano.BLACK_L else .014)
                    targets[f], weights[f] = hover, 3.
            keys = [next((p for p, f in mapping.items() if f == digit), None) for digit in range(5)]
            env = piano._key_env(depth, [p is not None for p in keys], rig=rig, pressing_keys=keys)
            x, _, _ = rig.solve(self.rotation, reference, targets, weights, env=env, iters=spec.iterations,
                W=dict(root_pos=.02, root_rot=0., comfort=9e-6, couple=5e-5,
                       env=20., self_gap=.001, self_compliance=.001,
                       root_bounds=[self.limits.lower[:3], self.limits.upper[:3]],
                       root_rotation_bounds=[[0.]*3, [0.]*3]))
            self.solve_count += 1
            q = np.r_[x[:3], x[6:]]
            active_fingers = {f for _, f in assignments}
            gains = np.ones(len(rig.lo))
            for f in active_fingers | set(readiness):
                gains[rig.sl[f]:rig.sl[f+1]] = .15
            comfort = float(np.mean(gains*((x[6:]-rig.q_rest)/np.maximum(rig.rng, 1e-6))**2))
            coupling = [(x[6+a+ch.i_dip]-ch.k_dip*x[6+a+ch.i_pip])/.2
                        for ch, a in zip(rig.chains, rig.sl[:-1]) if ch.k_dip]
            naturalness = float(np.mean(np.square(coupling))) if coupling else 0.
            # Preparation score is conditioned on the proposed action, not a
            # universal relaxed pose. It is a heuristic, not a learned prior.
            if readiness:
                _, _, pads, _, _ = self._geometry(q)
                naturalness += sum(float(np.sum(((pads[f]-point)/.0235)**2))
                                   for f, point in readiness.items())/len(readiness)
            name = f'{time:.17g}:{len(states)}'
            state = State(name, tuple(q), assignments, comfort, naturalness)
            self.roles[name] = roles
            states.append(state)
        return Layer(float(time), tuple(states))

    def geometry_reasons(self, time, pose, assignments, extra_roles=()):
        """Existing pad/section checks at ONE site, not a complete-skin gate."""
        from blockout.rig_qa import key_surface, pad_on_key
        rig, spec, piano = self.rig, self.spec, self.piano
        rr, rp, pads, samples, clearances = self._geometry(pose)
        if not all(np.isfinite(a).all() for a in (pads, clearances)):
            return ('nonfinite native geometry',)
        reasons, allowed = [], {}
        for sid, finger in tuple(extra_roles)+tuple(assignments):
            d = self.by_id[sid]
            if d.start-spec.attack_lead <= time <= d.end+spec.release_tail:
                allowed.setdefault(finger, set()).add(d.pitch)
        depth, keys = {}, [None]*5
        for f, pad in enumerate(pads):
            owned = [p for p in allowed.get(f, ()) if pad_on_key(pad, self.keyboard[p], self.keyboard)]
            if owned:
                p = min(owned, key=lambda p: abs(pad[0]-self.keyboard[p]['x']))
                key = self.keyboard[p]
                travel = key['top']-key_surface(key, pad[1], 1.)
                depth[p] = max(depth.get(p, 0.), float(np.clip((key['top']-pad[2])/max(travel, 1e-9), 0., 1.)))
                keys[f] = p
            for p, key in self.keyboard.items():
                if (p not in allowed.get(f, ()) and pad_on_key(pad, key, self.keyboard) and
                        pad[2] < key_surface(key, pad[1], .5)):
                    reasons.append('unintended key depression'); break
        near_black = any(piano.is_black(self.by_id[sid].pitch) for sid, _ in assignments)
        for sid, f in assignments:
            d, pad = self.by_id[sid], pads[f]
            key = self.keyboard[d.pitch]
            lo, hi = piano.hitpad(d.pitch, f, near_black)
            if (not pad_on_key(pad, key, self.keyboard) or not lo <= pad[1] <= hi or
                    pad[2] > key_surface(key, pad[1], spec.minimum_hold_depth)+1e-9 or
                    pad[2] < key_surface(key, pad[1], 1.)-spec.contact_tolerance):
                reasons.append('source hold contact')
        env = piano._key_env(depth, [p is not None for p in keys], rig=rig, pressing_keys=keys)
        residual = np.asarray(env(samples, rr, rp), float)
        if not np.isfinite(residual).all():
            reasons.append('nonfinite environment')
        elif np.max(residual, initial=0.) > spec.environment_tolerance:
            reasons.append('instrument envelope collision')
        if np.min(clearances, initial=math.inf) < spec.minimum_self_clearance:
            reasons.append('self envelope collision')
        return tuple(sorted(set(reasons)))

    def add_contact_preparations(self, *, horizon=.16, hover_heights=(.002, .006)):
        """Add, never replace, contact-conditioned poses; gates remain unchanged.

        Donors are statically valid ORIGINAL poses. Their wrist and every digit
        except a no-longer-active contact digit are locked exactly. Such digits
        lift above the undeformed key, even inside the permissive attack/release
        role envelope. Continuing source identities must retain their donor
        digit. This is a bounded proposal family, not a transition admission.
        """
        from blockout.rig_qa import key_surface
        if any(s.name.startswith('contact-prep:') for l in self.layers for s in l.states):
            raise ValueError('Contact preparation may only augment the original graph once')
        if not math.isfinite(horizon) or not 0. < horizon <= .5:
            raise ValueError('Preparation horizon must be finite in (0, .5]')
        heights = tuple(hover_heights)
        if (not 1 <= len(heights) <= 4 or len(set(heights)) != len(heights) or
                any(not math.isfinite(h) or not 0. < h <= .03 for h in heights)):
            raise ValueError('One to four unique positive hover heights up to 30 mm required')
        original = self.layers
        donors = []
        for j, layer in enumerate(original):
            for k, state in enumerate(layer.states):
                roles = tuple((sid, f) for sid, f in self.roles[state.name]
                              if self.by_id[sid].start <= layer.time <= self.by_id[sid].end)
                if not roles or self.geometry_reasons(layer.time, state.q, state.assignments,
                                                      self.roles[state.name]):
                    continue
                q = np.asarray(state.q)
                if np.any(q < self.limits.lower) or np.any(q > self.limits.upper):
                    continue
                donors.append((j, k, state, roles))
        requests = []
        for i, layer in enumerate(original):
            physical = tuple(d for d in self.duties if d.start <= layer.time <= d.end)
            for j, k, state, roles in donors:
                if i == j or abs(original[j].time-layer.time) > horizon:
                    continue
                mapping = dict(roles)
                if any(d.source_id not in mapping for d in physical):
                    continue
                assignments = tuple((d.source_id, mapping[d.source_id]) for d in physical
                                    if layer.time < d.end)
                retained = {mapping[d.source_id] for d in physical}
                lift = tuple(sorted({f for sid, f in roles}-retained))
                for height in (heights if lift else (heights[0],)):
                    requests.append((i, j, k, state, roles, assignments, lift, height))
        counts = [len(l.states) for l in original]
        for i, *_ in requests:
            counts[i] += 1
        if (any(c > self.budget.max_states_per_layer for c in counts) or
                sum(a*b for a, b in zip(counts, counts[1:])) > self.budget.max_edges or
                self.solve_count+sum(bool(r[-2]) for r in requests) > self.spec.max_solves):
            raise BudgetExceeded('Contact preparation request exceeds declared budget; no pruning')
        additions = [[] for _ in original]
        roles_added, provenance = {}, []
        for i, j, k, donor, roles, assignments, lift, height in requests:
            q = np.asarray(donor.q, float).copy()
            if lift:
                _, _, pads, _, _ = self._geometry(q)
                targets, weights, floors = [None]*5, [0.]*5, {}
                for f in lift:
                    target = pads[f].copy()
                    pitches = [self.by_id[sid].pitch for sid, finger in roles if finger == f]
                    floors[f] = max(key_surface(self.keyboard[p], target[1], 0.) for p in pitches)+height
                    target[2] = floors[f]+.002  # IK slack; admission still requires the requested floor
                    targets[f], weights[f] = target, 20.
                depth = {self.by_id[sid].pitch: self.spec.target_depth for sid, _ in assignments}
                keys = [next((self.by_id[sid].pitch for sid, digit in assignments if digit == f), None)
                        for f in range(5)]
                env = self.piano._key_env(depth, [p is not None for p in keys], rig=self.rig, pressing_keys=keys)
                x0 = np.r_[q[:3], np.zeros(3), q[3:]]
                x = self.rig.solve_fingers(self.rotation, x0, targets, weights, env=env,
                    iters=self.spec.iterations,
                    W=dict(fixed_fingers=tuple(f for f in range(5) if f not in lift),
                           comfort=9e-6, couple=5e-5, env=20., self_gap=.001, self_compliance=.001))
                self.solve_count += 1
                q = np.r_[x[:3], x[6:]]
                locked = list(range(3))
                for f in range(5):
                    if f not in lift:
                        locked.extend(range(3+self.rig.sl[f], 3+self.rig.sl[f+1]))
                if not np.array_equal(q[locked], np.asarray(donor.q)[locked]):
                    raise RuntimeError('Contact preparation moved a locked wrist or digit')
                _, _, pads, _, _ = self._geometry(q)
                # IK residual minimization alone does not enforce a lift.
                if any(pads[f, 2] < floors[f] for f in lift):
                    continue
            gains = np.ones(len(self.rig.lo))
            for f in {f for _, f in assignments} | set(lift):
                gains[self.rig.sl[f]:self.rig.sl[f+1]] = .15
            comfort = float(np.mean(gains*((q[3:]-self.rig.q_rest)/np.maximum(self.rig.rng, 1e-6))**2))
            coupling = [(q[3+a+ch.i_dip]-ch.k_dip*q[3+a+ch.i_pip])/.2
                        for ch, a in zip(self.rig.chains, self.rig.sl[:-1]) if ch.k_dip]
            naturalness = float(np.mean(np.square(coupling))) if coupling else 0.
            name = f'contact-prep:{i}:{j}:{k}:{height:.17g}'
            state = State(name, tuple(q), assignments, comfort, naturalness)
            # Native static/transition checks are still applied by solve().
            additions[i].append(state)
            roles_added[name] = roles
            provenance.append(dict(layer=i, name=name, donor_layer=j, donor_state=k,
                                   lifted_digits=lift, hover_height=height))
        self.layers = tuple(Layer(l.time, l.states+tuple(a)) for l, a in zip(original, additions))
        self.roles.update(roles_added)
        return dict(requested=len(requests), added=len(provenance), proposals=provenance,
                    source_times_changed=False, limits_changed=False, performance_accepted=False)

    def solve(self, *, weights=Weights(), samples=9):
        def state_gate(layer, state, active):
            return self.geometry_reasons(layer.time, state.q, state.assignments, self.roles[state.name])
        def transition_gate(a, b, time, pose, assignments):
            # Incoming/ending source roles remain visible during attack/release;
            # they NEVER replace the immutable active-duty list from the graph.
            return self.geometry_reasons(time, pose, assignments, self.roles[a.name]+self.roles[b.name])
        return solve_matrix(self.layers, self.duties, self.limits, weights=weights,
                            budget=self.budget, samples=samples,
                            state_gate=state_gate, transition_gate=transition_gate)


def note_duties(notes, source_ids=None):
    """Copy only immutable source identity/timing; no slicing, rolls or release edits."""
    from blockout.key_actions import source_records
    records = source_records(notes)
    source_ids = tuple(range(len(notes))) if source_ids is None else tuple(source_ids)
    if len(source_ids) != len(records) or len(set(source_ids)) != len(source_ids):
        raise ValueError('One unique source ID per original note required')
    return tuple(Duty(sid, row['pitch'], row['start'], row['end']) for sid, row in zip(source_ids, records))
