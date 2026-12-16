"""Bounded lab-only all-digit skin solve for a held/preparing-note transition.

No score, rig, anatomy or controller is modified. Proposed key travel is ONLY an
optimization scene, never exported as achieved action. Independent L2 skin action
and both-diagonal triangle audits determine the reported outcome.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from blockout.rig.skin_contact import pose_vector, continuous_elbow
from blockout.rig.skin_envelope import ExposedTopEnvelope
from blockout.rig.hand import rotvec
from blockout.skin_action import skin_key_action
from blockout.rig.skin_pair_constraints import SkinPairConstraints
from blockout.contact import smooth01
from lab.piano_random_probe import piano
from lab.short_hand_continuous_skin_repair import surface_geometry

SOLVER_BYTES = Path(__file__).read_bytes()


def duties(animation, time, side):
    """Literal ORIGINAL gates, retaining scheduled digit identity, never activation."""
    result = []
    for row in animation['key_action_ledger']['records']:
        s = row['source']
        if row['hand'] != side or not s['start'] <= time < s['end']:
            continue
        actions = row['scheduled_actions']
        if len(actions) != 1 or actions[0].get('finger') is None:
            raise ValueError('Ambiguous duty identity')
        result.append((int(actions[0]['finger']), int(s['pitch'])))
    if len({f for f, _ in result}) != len(result):
        raise ValueError('Simultaneous duties share a digit; not a feasible test case')
    return result


def export_hand(rig, reference, x, rotation, shoulder):
    hand = copy.deepcopy(reference)
    rr, rp, points = rig.points(x, rotation)
    hand['root'] = {**hand['root'], 'pos': rp.tolist(), 'rot': rr.tolist()}
    hand['wrist'] = rp.tolist()
    hand['angles'] = rig.angles(x)
    hand['fingers'] = np.asarray(points).tolist()
    hand['pads'] = np.asarray(rig.effectors(points, rig._rots)).tolist()
    hand['elbow'] = continuous_elbow(shoulder, rp, reference['elbow']).tolist()
    return hand


def evaluate(animation, frame, side, hand, skin, surface, distal):
    """Recompute EVERY nearby key from achieved distal skin, not assignments."""
    op, faces = surface
    vertices = np.asarray(op @ skin.from_frame(hand))
    actions, per_digit = {}, []
    for digit, (ids, tris) in distal.items():
        points = vertices[ids]
        for key in animation['keyboard']:
            p, half = int(key['pitch']), float(key['w']) / 2
            if (points[:, 0].max() < key['x']-half or points[:, 0].min() > key['x']+half
                    or points[:, 1].max() < key['y0'] or points[:, 1].min() > .150):
                continue
            action = skin_key_action(points, lambda d, p=p: scene_from_animation(animation,
                dict(frame, keys={**frame['keys'], str(p): d})), p, triangles=tris)
            if action.depth > 0 or action.supported:
                per_digit.append(dict(digit=digit, pitch=p, depth=action.depth,
                                      supported=action.supported, reason=action.reason))
                actions[str(p)] = max(actions.get(str(p), 0.), action.depth)
    # Both saved scene and a skin-derived scene are audited; neither substitutes
    # for interhand, self intersection, continuous clearance or naturalness.
    triangles = np.concatenate([faces[:, [0,1,2]], faces[:, [0,2,3]],
                                faces[:, [0,1,3]], faces[:, [1,2,3]]])
    audit = {}
    for name, keys in [('saved_scene', frame['keys']), ('achieved_scene', actions)]:
        scene = scene_from_animation(animation, dict(frame, keys=keys))
        ds, _ = scene.closest(vertices, scene.candidates(vertices))
        hits = scene.triangle_contacts(vertices, triangles, tolerance=1e-5)
        audit[name] = dict(max_penetration_mm=float(max(0., -ds.min())*1000),
                          vertices_over_1mm=int((ds < -.001).sum()),
                          triangle_box_pairs=sum(len(t) for _, t in hits))
    return dict(actions=actions, per_digit=per_digit, **audit)


def solve_site(animation, index, side, max_nfev=120, seed_y_mm=0., allow_rotation=False,
               self_rounds=0, initial_hand=None, max_joint_correction_deg=None,
               pip_max_deg=None, white_pad_front=False, prepare_next=False,
               mcp_max_deg=None, dip_max_deg=None, rest_preparations=None,
               contact_depth_ranges=None, free_digits=None, free_root=False,
               guard_triangle_pitches=None):
    frame = animation['frames'][index]
    source = frame['hands'][side]
    rig = piano._rig(side)
    skin = Skin(side, scale=animation['hand_scale'])
    surface, distal = surface_geometry(skin)
    original = pose_vector(rig, source)
    rotation = np.asarray(source['root']['rot'])
    if free_digits is not None:
        if initial_hand is None:
            raise ValueError('A frozen-root digit solve needs an explicit seed pose')
        # Retain the seed attitude in the native rotation coordinates, even if
        # rotation is not requested as a free search DOF. Otherwise a digit-only
        # solve silently reverts the wrist to the source attitude.
        allow_rotation = True
    shoulder = np.asarray(frame['body']['shoulders'][side])
    time = float(animation['start'] + frame['t'])
    required = duties(animation, time, side)
    held = {f: p for f, p in required}
    objectives = dict(held)
    height_offsets = {f: 0. for f in held}
    proposed_depths = {p: .85 for p in held.values()}
    preparation = []
    if prepare_next:
        upcoming = sorted((r for r in animation['key_action_ledger']['records']
                           if r['hand']==side and time < r['source']['start'] <= time+.120),
                          key=lambda r:r['source']['start'])
        for row in upcoming:
            actions = row['scheduled_actions']
            if len(actions)!=1 or actions[0].get('finger') is None:
                raise ValueError('Preparation requires unambiguous original scheduled digit')
            f,p = int(actions[0]['finger']),int(row['source']['pitch'])
            if f in objectives:
                continue   # never displace a current source obligation
            until = row['source']['start']-time
            depth = .85*smooth01(1.-until/.065)
            height = .010*smooth01((until-.065)/.055)
            objectives[f]=p; height_offsets[f]=height; proposed_depths[p]=depth
            preparation.append(dict(digit=f+1,pitch=p,until_onset_s=until,
                                    proposed_depth=depth,normal_offset_m=height))
    # Lab-only support on a future key at REST, not an early source strike.
    # Independently inferred travel still detects an accidental early press.
    for f, pitch in (() if rest_preparations is None else rest_preparations):
        if type(f) is not int or not 0 <= f < 5 or f in objectives:
            raise ValueError('A rest preparation needs a free zero-based digit')
        if type(pitch) is not int or pitch not in {int(k['pitch']) for k in animation['keyboard']}:
            raise ValueError('Rest preparation pitch is outside the keyboard')
        objectives[f] = pitch
        proposed_depths[pitch] = 0.
        height_offsets[f] = .00005
        preparation.append(dict(digit=f+1, pitch=pitch, proposed_depth=0.,
                                policy='explicit rest contact, not source duty'))
    if any(source['assigned_keys'][f] != p for f,p in required):
        raise ValueError('Source gate and digit assignment disagree')
    # Proposed depths are only optimization geometry, never achieved motion.
    depths = {str(p): d for p,d in proposed_depths.items()}
    proposed = scene_from_animation(animation, dict(frame, keys=depths))
    # L1 complete skin + L2 distal skin, fixed stencils throughout optimization.
    op1, _ = catmull_clark(len(skin.vertices), skin.faces, 1, limit=True)
    op2, _ = surface
    ids = np.unique(np.concatenate([v[0] for v in distal.values()]))
    from scipy.sparse import vstack
    op = vstack([op1, op2[ids]]).tocsr()
    weights = np.asarray(op @ skin.weights)
    local = np.asarray(op @ skin.weighted_local.reshape(len(skin.vertices), -1)).reshape(op.shape[0], len(skin.names), 3)
    offset = op1.shape[0]
    distal_rows = {d: offset + np.flatnonzero(np.isin(ids, v[0])) for d,v in distal.items()}
    contact_depth_ranges = {} if contact_depth_ranges is None else dict(contact_depth_ranges)
    if any(f not in objectives for f in contact_depth_ranges):
        raise ValueError('A depth corridor must refer to a contact objective')
    envelopes = {f: ExposedTopEnvelope(proposed, p, normal_offset=height_offsets[f],
                                      depth_range=contact_depth_ranges.get(f))
                 for f,p in objectives.items()}
    keys_by_pitch = {int(k['pitch']): k for k in animation['keyboard']}
    # Broad phase remains fixed and includes every piano solid in this bounded
    # root workspace (20 mm translation plus finger reach).
    initial_vertices = op @ skin.from_frame(source)
    boxes = proposed.candidates(initial_vertices, padding=.15)
    triangle_guards = []
    if guard_triangle_pitches:
        from blockout.piano_geometry import triangle_box_margin
        # Exact SAT constraints on fixed distal L2 triangles. A face can cut
        # through a raised black key without any vertex entering its footprint;
        # point-distance residuals and top-contact residuals cannot detect that.
        for f in objectives:
            digit_ids, digit_triangles = distal[f+1]
            rows = offset+np.searchsorted(ids,digit_ids[digit_triangles])
            for pitch in guard_triangle_pitches:
                key_boxes = [box for box,spec in enumerate(proposed.specs) if spec.pitch==pitch]
                if not key_boxes:
                    raise ValueError('Triangle-guard pitch is outside the keyboard')
                for box in key_boxes:
                    triangle_guards.append((rows,box))
    rot_size = 3 if allow_rotation else 0
    pairs = SkinPairConstraints(op2, surface[1], .00002, mode='complete_interior')

    def unpack(z):
        return np.r_[original[:3] + z[:3]/1000,
                     z[3:6] if allow_rotation else np.zeros(3), z[3+rot_size:]]

    def residual(z):
        x = unpack(z)
        elbow = continuous_elbow(shoulder, x[:3], source['elbow'])
        m = skin.transforms(rotvec(x[3:6]) @ rotation, x[:3], rig.angles(x), elbow)
        vertices = (np.einsum('bij,nbj->ni', m[:, :3, :3], local)
                    + weights @ m[:, :3, 3])
        ds = proposed.distances(vertices, boxes).min(1)
        terms = [np.maximum(.00005-ds, 0.) * 1000 * 4]
        for rows,box in triangle_guards:
            geometry = (vertices[rows]-proposed.origins[box]) @ proposed.rotations[box]
            margin = triangle_box_margin(geometry,proposed.lower[box],proposed.upper[box])
            terms.append(np.maximum(.00002-margin,0.)*1000*20)
        for f, env in envelopes.items():
            pad = vertices[distal_rows[f+1]]
            distance, _ = env.distances(pad)
            terms.append(np.array([distance.min()*1000*40]))
            if f in contact_depth_ranges:
                # Constrain one real support point, not the whole curved pad's
                # centroid. The latter can drag an unrelated held thumb under
                # the key front while trying to prepare a ring finger.
                terms.append(np.array([max(-env.support_slack(pad),0.)*1000*40]))
            if white_pad_front and not keys_by_pitch[objectives[f]]['black']:
                # Search a real white-key front corridor rather than letting a
                # ring-pad triangle straddle the neighboring raised black key.
                # Experimental placement policy; score and key geometry unchanged.
                terms.append(np.maximum(pad[:, 1]-.050, 0.)*1000*10)
                terms.append(np.array([(pad[:, 1].mean()-.025)*1000*2]))
        terms.extend([z[:3]*.015, (x[6:]-original[6:])*.15])
        if pairs.stencil is not None:
            base = (np.einsum('bij,nbj->ni', m[:, :3, :3], skin.weighted_local)
                    + skin.weights @ m[:, :3, 3])
            terms.append(np.maximum(-pairs.evaluate(base), 0.)*1000*30)
        if allow_rotation:
            terms.append(z[3:6]*.5)
        return np.concatenate(terms)

    z = np.r_[0., seed_y_mm, 0., np.zeros(rot_size), original[6:]]
    if initial_hand is not None:
        from scipy.spatial.transform import Rotation
        initial = pose_vector(rig, initial_hand)
        delta_rotation = Rotation.from_matrix(np.asarray(initial_hand['root']['rot']) @ rotation.T).as_rotvec()
        z = np.r_[(initial[:3]-original[:3])*1000,
                  delta_rotation if allow_rotation else [], initial[6:]]
    lo = np.r_[[-20.]*3, [-.25]*rot_size, rig.lo]
    hi = np.r_[[20.]*3, [.25]*rot_size, rig.hi]
    if max_joint_correction_deg is not None:
        if not np.isfinite(max_joint_correction_deg) or max_joint_correction_deg <= 0:
            raise ValueError('Joint correction limit must be finite and positive')
        limit = np.deg2rad(max_joint_correction_deg)
        lo[3+rot_size:] = np.maximum(rig.lo, original[6:]-limit)
        hi[3+rot_size:] = np.minimum(rig.hi, original[6:]+limit)
    if pip_max_deg is not None:
        if not np.isfinite(pip_max_deg) or not 0 < pip_max_deg < 103:
            raise ValueError('Experimental PIP policy must be between 0 and 103 degrees')
        for f in range(1, 5):
            # A posture search restriction, NOT altered anatomical model bounds.
            hi[3+rot_size+rig.sl[f]+2] = min(hi[3+rot_size+rig.sl[f]+2], np.deg2rad(pip_max_deg))
    if mcp_max_deg is not None:
        if not np.isfinite(mcp_max_deg) or not 0 < mcp_max_deg < 90:
            raise ValueError('Experimental MCP policy must be between 0 and 90 degrees')
        for f in range(1, 5):
            hi[3+rot_size+rig.sl[f]+1] = min(hi[3+rot_size+rig.sl[f]+1], np.deg2rad(mcp_max_deg))
    if dip_max_deg is not None:
        if not np.isfinite(dip_max_deg) or not 0 < dip_max_deg < 85:
            raise ValueError('Experimental DIP policy must be between 0 and 85 degrees')
        for f in range(1, 5):
            hi[3+rot_size+rig.sl[f]+3] = min(hi[3+rot_size+rig.sl[f]+3], np.deg2rad(dip_max_deg))
    if np.any(lo >= hi):
        raise ValueError('Posture-search and correction bounds do not intersect')
    if free_digits is not None:
        frozen = np.ones(len(z),dtype=bool)
        if free_root:
            frozen[:3+rot_size] = False
        for f in free_digits:
            if type(f) is not int or not 0 <= f < 5:
                raise ValueError('Free digits must be zero-based indices')
            frozen[3+rot_size+rig.sl[f]:3+rot_size+rig.sl[f+1]] = False
        if np.any(z[frozen] < lo[frozen]-1e-8) or np.any(z[frozen] > hi[frozen]+1e-8):
            raise ValueError('Frozen seed coordinates violate the search bounds')
    z = np.clip(z, lo+1e-9, hi-1e-9)
    free = np.arange(len(z))
    if free_digits is not None:
        if not free_digits or any(type(f) is not int or not 0 <= f < 5 for f in free_digits):
            raise ValueError('Free digits must be nonempty zero-based indices')
        free = np.concatenate([np.arange(3+rot_size+rig.sl[f],3+rot_size+rig.sl[f+1])
                               for f in sorted(set(free_digits))])
        if free_root:
            free = np.r_[np.arange(3+rot_size),free]

    def optimize(seed):
        # Freeze all other native DOFs at the seed, rather than approximating
        # fixed coordinates with epsilon-width bounds. This can test finger
        # preparation without sacrificing a separately verified held digit.
        def expand(part):
            full = seed.copy()
            full[free] = part
            return full
        fit = least_squares(lambda part:residual(expand(part)), seed[free],
                            bounds=(lo[free],hi[free]), max_nfev=max_nfev,
                            diff_step=1e-4, ftol=1e-7, xtol=1e-7, gtol=1e-7)
        fit.x = expand(fit.x)
        return fit

    fit = optimize(z)
    self_history = []
    for turn in range(self_rounds):
        trial = export_hand(rig, source, unpack(fit.x), rotation, shoulder)
        audit = pairs.update(op2 @ skin.from_frame(trial))
        self_history.append(dict(round=turn, unexpected=audit['unexpected_surface_intersections']))
        print('SELF_WITNESSES', self_history[-1], flush=True)
        if audit['surface_intersection_clear']:
            break
        pairs.build()
        fit = optimize(fit.x)
    candidate = export_hand(rig, source, unpack(fit.x), rotation, shoulder)
    baseline = evaluate(animation, frame, side, source, skin, surface, distal)
    after = evaluate(animation, frame, side, candidate, skin, surface, distal)
    held_results = []
    for f,p in required:
        matches = [r for r in after['per_digit'] if r['digit']==f+1 and r['pitch']==p]
        held_results.append(bool(matches and matches[0]['supported'] and matches[0]['depth'] >= .8))
    # Explicit, unchanged physical audit, no solver-status shortcut.
    admitted = (all(held_results) and bool(held_results)
                and after['achieved_scene']['triangle_box_pairs']==0
                and after['achieved_scene']['max_penetration_mm']<=.01)
    return dict(status='reported', frame=index, side=side, time=time,
        required=[[f+1,p] for f,p in required], seed_y_mm=seed_y_mm, pip_max_deg=pip_max_deg,
        white_pad_front=white_pad_front,
        mcp_max_deg=mcp_max_deg,
        dip_max_deg=dip_max_deg,
        preparation=preparation,
        contact_depth_ranges=contact_depth_ranges,
        free_digits=free_digits,
        free_root=free_root,
        guard_triangle_pitches=guard_triangle_pitches,
        optimizer=dict(success=bool(fit.success), nfev=fit.nfev, cost=float(fit.cost)),
        self_history=self_history, self_witnesses=pairs.summary(),
        wrist_delta_mm=((np.asarray(candidate['wrist'])-source['wrist'])*1000).tolist(),
        max_joint_delta_deg=float(np.max(np.abs(unpack(fit.x)[6:]-original[6:]))*180/np.pi),
        baseline=baseline, candidate=after, instrument_contact_admission=admitted,
        naturalness_reviewed=False, temporal_admission=False, promoted=False), candidate


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--frame', type=int, default=18)
    p.add_argument('--side', choices=['L','R'], default='R')
    p.add_argument('--seed-y-mm', type=float, default=0.)
    p.add_argument('--max-nfev', type=int, default=120)
    p.add_argument('--allow-rotation', action='store_true')
    p.add_argument('--self-rounds', type=int, default=0)
    p.add_argument('--initial', type=Path)
    p.add_argument('--initial-frame', type=int)
    p.add_argument('--max-joint-correction-deg', type=float)
    p.add_argument('--pip-max-deg', type=float)
    p.add_argument('--white-pad-front', action='store_true')
    p.add_argument('--prepare-next', action='store_true')
    p.add_argument('--mcp-max-deg', type=float)
    p.add_argument('--dip-max-deg', type=float)
    a=p.parse_args()
    if a.self_rounds < 0 or a.max_nfev < 1:
        raise ValueError('Nonnegative self rounds and positive optimizer budget required')
    a.out.mkdir(parents=True, exist_ok=False)
    source_bytes = a.source.read_bytes()
    animation=json.loads(source_bytes)
    from blockout.rig.pose_io import require_current_hand_model, animation_hand_scale
    require_current_hand_model(animation)
    if abs(piano._rig(a.side).sk.scale-animation_hand_scale(animation)) > 1e-8:
        raise ValueError('Solver and saved animation hand scales differ')
    initial_index = a.frame if a.initial_frame is None else a.initial_frame
    initial = json.loads(a.initial.read_text())['frames'][initial_index]['hands'][a.side] if a.initial else None
    report, hand=solve_site(animation,a.frame,a.side,a.max_nfev,a.seed_y_mm,a.allow_rotation,a.self_rounds,initial,a.max_joint_correction_deg,a.pip_max_deg,a.white_pad_front,a.prepare_next,a.mcp_max_deg,a.dip_max_deg)
    report['source']=str(a.source)
    if a.source.read_bytes() != source_bytes:
        raise ValueError('Frozen input changed during solve; refuse result export')
    report['source_sha256']=hashlib.sha256(source_bytes).hexdigest()
    report['solver_sha256']=hashlib.sha256(SOLVER_BYTES).hexdigest()
    report['solver_changed_during_run']=Path(__file__).read_bytes()!=SOLVER_BYTES
    (a.out/'solver.py').write_bytes(SOLVER_BYTES)
    (a.out/'RESULT.json').write_text(json.dumps(report,indent=2)+'\n')
    candidate=copy.deepcopy(animation)
    candidate['frames'][a.frame]['hands'][a.side]=hand
    candidate['frames'][a.frame]['body']['elbows'][a.side]=hand['elbow']
    # Keys deliberately remain unchanged; no proposed depth is smuggled into the animation.
    (a.out/'candidate.anim.json').write_text(json.dumps(candidate)+'\n')
    print('PHASE_SKIN_MEASURED', json.dumps(report),flush=True)


if __name__=='__main__':
    main()
