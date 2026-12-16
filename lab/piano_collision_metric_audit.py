"""Compare legacy capsule QA with the actual native ellipse environment objective.

This is a sampled proxy consistency diagnostic, not triangle-skin clearance.
Neither metric is replaced or relaxed. Reconstruct exported full-precision FK.
"""
import hashlib
import json
from pathlib import Path
import numpy as np
from lab.piano_random_probe import ROOT, piano

ART = ROOT/'artifacts/realism'


def inspect_animation(path):
    animation = json.loads(path.read_text())
    records, errors = [], []
    for frame in animation['frames']:
        depth = {int(k): float(v) for k, v in frame['keys'].items()}
        for side, hand in frame['hands'].items():
            rig = piano._rig(side)
            q = np.array([hand['angles'][b][d] for ch in rig.chains for b, d, *_ in ch.dofs])
            x = np.r_[hand['root']['pos'], np.zeros(3), q]
            rotation = np.array(hand['root']['rot'])
            rr, rp, points = rig.points(x, rotation)
            errors.append(float(np.max(np.abs(np.array(points)-hand['fingers']))))
            samples = [ch.samples(p, r) for ch, p, r in zip(rig.chains, points, rig._rots)]
            assigned = hand['assigned_keys']
            pressing = [p is not None for p in assigned]
            # No other hand: isolate exactly the instrument residual that both
            # whole and fixed-finger native optimizers use. env is raw metres.
            native = piano._key_env(depth, pressing, rig=rig, pressing_keys=assigned)(samples, rr, rp)
            count = sum(map(len, samples))
            assert len(native) == count * (2 if piano.KEYBED_STOP_W > 0 else 1)
            # First block is metre-valued instrument skin residuals; second is
            # weighted mechanical-bed safety, not another set of digit samples.
            native = native[:count]
            offset = 0
            for finger, chain in enumerate(samples):
                residual = native[offset:offset+len(chain)]
                offset += len(chain)
                worst = int(np.argmax(residual))
                bone, u, centre, low, width = chain[worst]
                capsule = piano._penetration(points[finger], piano.FINGER_R[finger], depth,
                                               skip_tip=pressing[finger])
                records.append(dict(time=float(animation['start']+frame['t']), side=side,
                    finger=finger, assigned=assigned[finger], capsule_mm=1000*capsule,
                    native_env_mm=1000*float(np.max(residual)), worst_native_bone=int(bone),
                    worst_native_u=float(u), native_sample_low_z_mm=1000*float(low)))
    parity = max(errors, default=0.)*1000
    if parity > .001:
        raise ValueError(f'Export/FK parity failure {parity}mm')
    caps = np.array([r['capsule_mm'] for r in records])
    native = np.array([r['native_env_mm'] for r in records])
    return dict(frames=len(animation['frames']), fk_export_max_mm=parity,
        finger_frames=len(records), capsule_over_1mm=int(sum(caps>1.)),
        native_env_over_1mm=int(sum(native>1.)),
        capsule_only_over_1mm=int(sum((caps>1.) & (native<=1.))),
        native_only_over_1mm=int(sum((native>1.) & (caps<=1.))),
        capsule_max_mm=float(max(caps)), native_env_max_mm=float(max(native)),
        worst_native=sorted(records,key=lambda r:r['native_env_mm'],reverse=True)[:12],
        records=records)


def main():
    output=dict(status='reported', scope='Visible frames only; sampled native ellipses vs legacy capsules. NOT rendered skin.',
                native_compression_exemptions_retained=True, thresholds_unchanged=True, windows=[])
    for scope in ('dev','holdout'):
        row=dict(window=scope, variants={})
        for variant, stem in [('baseline',f'prior_{scope}_seed-fix_20261015'),
                              ('root_refit',f'temporal_root_{scope}_20261015')]:
            path=ART/f'{stem}.0.anim.json'
            values=inspect_animation(path)
            values['animation_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
            row['variants'][variant]=values
            print(scope,variant,json.dumps({k:v for k,v in values.items() if k not in ('records','worst_native')}),flush=True)
        output['windows'].append(row)
    output['sources_sha256']={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in
        ('blockout/piano.py','blockout/rig/hand.py','blockout/rig/ik.py','lab/piano_collision_metric_audit.py')}
    with (ART/'piano_collision_metric_audit_20261015.json').open('x') as f:
        json.dump(output,f,indent=1)
        f.write('\n')


if __name__=='__main__':
    main()
