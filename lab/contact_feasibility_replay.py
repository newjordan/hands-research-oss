"""Assemble explicit diagnostic states for production-mesh replay, never music acceptance.

Accepted or rejected states are labeled per frame. The untouched source frames
between selected static snapshots are NOT part of a corrected trajectory.
"""
import argparse
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from lab.root_contact_trial import sha, dump, encode
from blockout.rig.hand import HandRig
from blockout.rig.skeleton import hand_scale


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    args = p.parse_args()
    directory = args.directory.resolve()
    result = json.loads((directory/'report.json').read_text())
    source_path = ROOT/result['source']
    if sha(source_path) != result['source_sha256']:
        raise ValueError('Frozen source changed')
    source = json.loads(source_path.read_text())
    if source['hand_scale'] != .7284 or hand_scale() != .7284:
        raise ValueError('Replay must use original normal scale')
    output = copy.deepcopy(source)
    rig = HandRig(result['side'])
    altered = []
    for row in result['records']:
        index = row['frame']; frame = output['frames'][index]; h = frame['hands'][result['side']]
        if row['accepted']:
            candidate = json.loads((directory/f'frame{index}.hand.json').read_text())
        else:
            z = np.asarray(row['restoration']['numerical_iterate']['solver_coordinates'])
            x = np.r_[np.asarray(h['root']['pos'])+z[:3]/1000., z[3:]]
            candidate = encode(rig,x,np.asarray(h['root']['rot']),h,
                np.asarray(frame['body']['shoulders'][result['side']]),np.asarray(h['elbow']))
        frame['hands'][result['side']] = candidate
        frame['body']['elbows'][result['side']] = candidate['elbow']
        if frame['keys'] != source['frames'][index]['keys']:
            raise ValueError('Diagnostic must not edit key commands')
        altered.append(dict(frame=index, pose_accepted=row['accepted'],
            scene='Only altered hand was restored; other hand uncorrected'))
    output['hard_contact_diagnostic'] = dict(schema='piano-hard-contact-render-replay/v1',
        mode=result['mode'], rows=altered, source_sha256=result['source_sha256'],
        result_sha256=sha(directory/'report.json'), static_counterfactual=result['mode']=='static',
        missing_frames_not_corrected=True, performance_accepted=False, rig_promoted=False,
        interpretation='Rejected states visible for diagnosis; no full performance or two-hand acceptance')
    target = directory/'diagnostic.anim.json'; dump(target, output)
    print(target)


if __name__ == '__main__':
    main()
