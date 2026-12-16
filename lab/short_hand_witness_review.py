"""Review rejected witness-pass iterates; never substitute them into performance.

Reconstructs solver coordinates only in a separate tagged diagnostic file. Actual
Blender parity and geometry/duty checks are required. A negative physical audit
is an expected result, not hidden by successful exporter exit status.
"""
import copy
import json
import os
import sys
from pathlib import Path

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from blockout import midi
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import continuous_elbow, pose_vector
from blockout.rig.pose_io import require_current_hand_model
from lab.native_joint_path_trial import publish, sha
from lab.short_hand_playing_audit import physical_gate_view

SOURCE = ROOT/'artifacts/realism/short_hand_front_keys_v1'
OUT = ROOT/'artifacts/realism/short_hand_witness_review_v1'
TREATMENTS = {
    'two_passes': ROOT/'artifacts/realism/short_hand_front_keys_skin_v1/RESULT.json',
    'three_passes': ROOT/'artifacts/realism/short_hand_front_keys_skin_three_passes_v2/RESULT.json',
    'four_passes': ROOT/'artifacts/realism/short_hand_front_keys_skin_four_passes_v1/RESULT.json',
}


def reconstruct(animation, report, rig):
    if report['accepted']:
        raise ValueError('This reviewer handles rejected iterates only')
    f = copy.deepcopy(animation['frames'][0])
    h = f['hands']['L']
    z = np.asarray(report['numerical_iterate']['solver_coordinates'], float)
    if z.shape != (len(rig.lo)+6,) or not np.isfinite(z).all() or np.any(z[3:6] != 0):
        raise ValueError('Finite locked-rotation numeric state required')
    x = z.copy()
    x[:3] = np.asarray(h['root']['pos']) + z[:3]/1000.
    rotation, root, points = rig.points(x, np.asarray(h['root']['rot']))
    elbow = continuous_elbow(f['body']['shoulders']['L'], root, h['elbow'])
    h.update(wrist=root.tolist(), angles=rig.angles(x), fingers=np.asarray(points).tolist(),
             pads=np.asarray(rig.effectors(points, rig._rots)).tolist(), elbow=elbow.tolist())
    h['root'].update(pos=root.tolist(), rot=rotation.tolist())
    f['body']['elbows']['L'] = elbow.tolist()
    # Same proposed held-key scene in all treatments, NOT an actuation assertion.
    f['keys']['44'] = 1.
    f['cam'] = dict(pos=[-.18, -.40, .30], look=[-.18, .025, .025], up=[0, 0, 1],
                    lens=65, hide_head=True, hide_body=True)
    if h['root']['rot'] != animation['frames'][0]['hands']['L']['root']['rot']:
        raise AssertionError('Locked wrist rotation changed')
    return f


def main():
    a = json.loads((SOURCE/'performance.anim.json').read_text())
    require_current_hand_model(a)
    results = {k: json.loads(p.read_text()) for k,p in TREATMENTS.items()}
    if any(d['first_failure']['frame'] != 0 or d['first_failure']['side'] != 'L'
           for d in results.values()):
        raise ValueError('All paired results must reject the same original site/hand')
    OUT.mkdir(exist_ok=False)
    rig = HandRig('L')
    display = copy.deepcopy(a)
    display['frames'] = []
    display.pop('qa', None)
    for label, d in results.items():
        display['frames'].append(reconstruct(a, d['first_failure']['report'], rig))
    display.update(performance_accepted=False, diagnostic_only=True,
                   diagnostic_scope='Rejected states at SAME source time, not playback or trajectory')
    notes = [midi.Note(*r) for r in json.loads((SOURCE/'notes.json').read_text())]
    view = physical_gate_view(a, notes)
    # Actual-duty consumer requires the identical validated physical-gate view
    # on both inputs. The score's separate sound ledger/physical plan stay exact.
    display['key_action_ledger'] = copy.deepcopy(view['key_action_ledger'])
    publish(OUT/'display.anim.json', display)
    publish(OUT/'duty_source.anim.json', view)
    pins = {str(p.relative_to(ROOT)): sha(p) for p in [SOURCE/'performance.anim.json',
        SOURCE/'notes.json', *TREATMENTS.values(), Path(__file__)]}
    publish(OUT/'PROTOCOL.json', dict(status='reported', source_sha256=pins,
        labels=list(TREATMENTS), same_site=0, selected_hand='L', scale=.7284,
        hand_model_id=a['hand_model_id'], rejected_iterates_only=True,
        proposed_key44_depth=1., skin_actuation_not_asserted=True,
        unchanged_opposite_hand=True, wrist_rotation_locked=True,
        playback_exported=False, performance_accepted=False))
    print('REJECTED_STATES_READY_FOR_ACTUAL_REVIEW', OUT, flush=True)


if __name__ == '__main__':
    main()
