"""One executed shallow strike, same objective and bounds; diagnostic, not motion."""
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from lab.piano_random_probe import ROOT, configure_draft, load_piece, piano
from blockout.rig.hand import HandRig
from blockout.contact import key_depth


def main():
    configure_draft()
    notes, options = load_piece(ROOT / 'examples/piano/burgmuller_op100_no2.mid')
    score = piano.compile_score(notes, preserve_source_holds=True)
    plan = piano.prepare_plan(compiled_score=score, fps=24, start=9.473664,
                              dur=.125, physical_warmup=True, **options)
    original_frame, original_solve = piano._solve_frame, HandRig.solve
    context = {}

    class Captured(Exception):
        pass

    def inspect(self, ref_rot, ref_pos, targets, weights, prev=None, env=None,
                forearm=None, iters=12, W=None, last=None, fix_root=False):
        baseline = original_solve(self, ref_rot, ref_pos, targets, weights,
            prev=prev, env=env, forearm=forearm, iters=iters, W=W,
            last=last, fix_root=fix_root)
        if self.side != 'L' or context.get('j') != 48 or fix_root:
            return baseline
        w = dict(comfort=4e-5, couple=5e-5, root_pos=.5, root_rot=2e-4,
                 wrist=1e-3, env=1., **{})
        w.update(W or {})
        w = self._contact_weights(w, weights)
        x = np.r_[ref_pos, np.zeros(3), self.q_rest] if prev is None else np.array(prev, float)
        if prev is not None:
            x[:3] = .5 * x[:3] + .5 * np.asarray(ref_pos)
            x[3:6] *= .5
        qlo, qhi = self._motion_bounds(x, w)
        lo, hi = np.r_[np.full(6, -np.inf), qlo], np.r_[np.full(6, np.inf), qhi]
        if w.get('root_bounds') is not None:
            lo[:3], hi[:3] = w['root_bounds']
        if w.get('root_rotation_bounds') is not None:
            lo[3:6], hi[3:6] = w['root_rotation_bounds']
        ml, mh = self._translation_bounds(w)
        lo[:3], hi[:3] = np.maximum(lo[:3], ml), np.minimum(hi[:3], mh)
        if np.any(lo > hi):
            raise ValueError('Frozen solve bounds are inconsistent')
        free = np.flatnonzero(lo < hi)
        anchor = np.clip(baseline[0], lo, hi)
        args = ref_rot, ref_pos, targets, weights, env, forearm, w, last

        def unpack(v):
            result = anchor.copy()
            result[free] = v
            return result

        # Scheduler membership, not an invented activation threshold, defines
        # which targets are secondary. Approach/release assignments stay intact.
        assigned = context['assigned']['L']
        secondary = [f for f, key in enumerate(assigned) if key is None]
        ablated_weights = [np.zeros_like(weight) if f in secondary else weight
                           for f, weight in enumerate(weights)]
        ablated_w = {**w, 'comfort': 0.}
        ablated_args = (ref_rot, ref_pos, targets, ablated_weights, env, forearm, ablated_w, last)

        def optimize(arguments, initial):
            return least_squares(lambda v: self.residuals(unpack(v), *arguments)[0],
                np.clip(initial[free], lo[free], hi[free]), bounds=(lo[free], hi[free]),
                max_nfev=80, ftol=1e-9, xtol=1e-9, gtol=1e-9)

        fit = optimize(args, anchor)
        ablated = optimize(ablated_args, anchor)
        cross = optimize(args, unpack(ablated.x))
        # Separate a soft preferred path from hard joint/chronological bounds.
        # This is a static diagnostic only, not an admissible motion controller:
        # the eventual path must also satisfy physical wrist/arm continuity.
        contact_w = {**ablated_w, 'root_pos': 0., 'root_rot': 0.,
                     'wrist': 0., 'smooth': 0.}
        contact_args = (ref_rot, ref_pos, targets, ablated_weights,
                        env, forearm, contact_w, last)
        contact_fit = optimize(contact_args, unpack(ablated.x))
        held = context['held']['L']
        # Distinguish a currently held source duty from an airborne preparation.
        # This remains an isolation test, not a proposal to omit preparations.
        duty_weights = [weight if assigned[f] in held else np.zeros_like(weight)
                        for f, weight in enumerate(weights)]
        duty_args = (ref_rot, ref_pos, targets, duty_weights,
                     env, forearm, contact_w, last)
        duty_fit = optimize(duty_args, unpack(contact_fit.x))

        def blocks(value):
            all_r, (_, _, _, pads) = self.residuals(value, *args)
            total = float(all_r @ all_r)
            costs = {'total_original': total}
            for label, changes in [('comfort', {'comfort': 0.}),
                    ('temporal', {'smooth': 0.}), ('instrument_interhand', {'env': 0.}),
                    ('self_separation', {'self_collision': 0.}),
                    ('root_prior', {'root_pos': 0., 'root_rot': 0., 'wrist': 0.})]:
                rr = self.residuals(value, ref_rot, ref_pos, targets, weights, env,
                                    forearm, {**w, **changes}, last)[0]
                costs[label] = total - float(rr @ rr)
            target_costs = [float(np.sum((np.asarray(weight) * (pad - target)) ** 2))
                            for weight, pad, target in zip(weights, pads, targets)]
            costs['required_approach_targets'] = sum(c for f, c in enumerate(target_costs) if f not in secondary)
            costs['idle_targets'] = sum(target_costs[f] for f in secondary)
            costs['other'] = total - sum(c for k, c in costs.items() if k != 'total_original')
            return costs

        keys = {k['pitch']: k for k in piano.keyboard()}
        records = []
        for name, value in [('native_draft', anchor), ('same_objective_bounded_trf', unpack(fit.x)),
                            ('no_idle_attraction_no_comfort', unpack(ablated.x)),
                            ('contact_collision_only_static', unpack(contact_fit.x)),
                            ('current_duties_only_static', unpack(duty_fit.x)),
                            ('original_cross_start_from_ablation', unpack(cross.x))]:
            residuals, (rr, rp, pts, pads) = self.residuals(value, *args)
            sample = [ch.samples(P, R) for ch, P, R in zip(self.chains, pts, self._rots)]
            environment = np.asarray(env(sample, rr, rp))
            clear = self._skin_clearances(self._skin_geometry(pts, self._rots))
            records.append(dict(method=name, squared_objective=float(residuals @ residuals),
                root=rp.tolist(), x=value.tolist(), pads=np.asarray(pads).tolist(),
                target_error_mm=(1000 * np.linalg.norm(np.asarray(pads) - targets, axis=1)).tolist(),
                selected_A2_key_depth=key_depth(57, pads[4], keys, piano.KEY_TRAVEL),
                original_objective_blocks=blocks(value),
                digits=[dict(finger=f+1, assigned_pitch=assigned[f],
                    secondary_target=f in secondary, activation=float(w['activation'][f]),
                    original_target=np.asarray(targets[f]).tolist(), pad=np.asarray(pads[f]).tolist(),
                    key_depth=None if assigned[f] is None else key_depth(assigned[f], pads[f], keys, piano.KEY_TRAVEL))
                    for f in range(5)],
                max_environment_residual_mm=float(1000 * environment.max(initial=0)),
                minimum_self_clearance_mm=float(1000 * clear.min()),
                joint_and_motion_bounds_pass=bool(np.all(value >= lo) and np.all(value <= hi))))
        result = dict(schema='piano-frozen-shallow-objective/v1', piece='burgmuller_op100_no2.mid',
            score_time=9.473664, internal_frame=48, hand='L',
            scope='First whole-hand call, one frame. Same targets, objective and bounds. No path or exact-skin certificate.',
            targets=np.asarray(targets).tolist(), weights=[np.asarray(v).tolist() for v in weights],
            activation=np.asarray(w['activation']).tolist(), lower=lo.tolist(), upper=hi.tolist(),
            secondary_digits=secondary, ablation='Only scheduler-unassigned pad attraction and comfort disabled; other objective terms and all bounds identical',
            held_source_pitches=sorted(held),
            records=records, optimizer=dict(nfev=fit.nfev, optimality=float(fit.optimality),
                termination=fit.message, ablated_nfev=ablated.nfev,
                ablated_termination=ablated.message, cross_start_nfev=cross.nfev,
                contact_only_nfev=contact_fit.nfev, contact_only_termination=contact_fit.message,
                duty_only_nfev=duty_fit.nfev, duty_only_termination=duty_fit.message),
            performance_accepted=False, rig_promoted=False)
        direction = unpack(ablated.x) - unpack(fit.x)
        before, after = blocks(unpack(fit.x)), blocks(unpack(fit.x) + 1e-4 * direction)
        result['original_cost_directional_derivatives_toward_ablation'] = {
            k: (after[k]-before[k])/1e-4 for k in before}
        dest = ROOT / 'artifacts/realism/piano_shallow_press_objective.json'
        dest.write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result), flush=True)
        raise Captured

    def frame(hands, j, *args, **kwargs):
        context['j'] = j
        context['assigned'] = {n: [None if a is None else a[0] for a in h['act'][j]]
                               for n, h in hands.items()}
        context['held'] = {n: {pitch for on, off, pitch in h['score_notes']
                              if on <= plan.times[j] < off} for n, h in hands.items()}
        return original_frame(hands, j, *args, **kwargs)

    piano._solve_frame, HandRig.solve = frame, inspect
    try:
        piano.solve_plan(plan)
    except Captured:
        print('FROZEN_SHALLOW_OBJECTIVE_CAPTURE_COMPLETE', flush=True)
    finally:
        piano._solve_frame, HandRig.solve = original_frame, original_solve


if __name__ == '__main__':
    main()
