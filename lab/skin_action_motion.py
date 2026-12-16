"""Chronological native-rate metrics; never a clinical smoothness certificate."""
import argparse
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scipy.spatial.transform import Rotation
from lab.contact_feasibility_trial import sha, save


def metrics(hands, fps):
    wrist = np.asarray([h['wrist'] for h in hands])
    result = {}
    for n, name in ((1,'wrist_speed_m_s'),(2,'wrist_acceleration_m_s2'),(3,'wrist_jerk_m_s3')):
        v = np.linalg.norm(np.diff(wrist,n=n,axis=0)*fps**n,axis=1)
        result[name] = dict(maximum=float(v.max()),rms=float(np.sqrt(np.mean(v*v)))) if len(v) else None
    q = [Rotation.from_matrix(h['root']['rot']) for h in hands]
    v = np.asarray([np.linalg.norm((b*a.inv()).as_rotvec())*fps for a,b in zip(q,q[1:])])
    result['root_angular_speed_rad_s'] = dict(maximum=float(v.max()),rms=float(np.sqrt(np.mean(v*v)))) if len(v) else None
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    args = p.parse_args(); root = args.directory.resolve()
    report = json.loads((root/'report.json').read_text())
    animation = json.loads((root/'diagnostic.anim.json').read_text())
    source_path = ROOT/report['source']; source = json.loads(source_path.read_text())
    accepted = [r for r in report['records'] if r['accepted']]
    indices = [r['frame'] for r in accepted]
    if not indices or any(b!=a+1 for a,b in zip(indices,indices[1:])):
        raise ValueError('Nonempty chronological accepted samples required')
    side = report['side']; fps = animation['fps']
    baseline = metrics([source['frames'][i]['hands'][side] for i in indices],fps)
    candidate = metrics([animation['frames'][i]['hands'][side] for i in indices],fps)
    release = []
    ledger = source['key_action_ledger']['records']
    for i in indices:
        frame = animation['frames'][i]; absolute=animation['start']+frame['t']*animation.get('speed',1.)
        for event in ledger:
            note=event['source'];pitch=note['pitch']
            if event['hand']!=side or not note['end']+.04<=absolute<=note['end']+.15:
                continue
            reheld=any(e['hand']==side and e['source']['pitch']==pitch and e['source']['start']<=absolute<e['source']['end'] for e in ledger)
            if not reheld:
                d=float(frame['keys'].get(str(pitch),0.))
                release.append(dict(frame=i,pitch=pitch,absolute=absolute,source_end=note['end'],depth=d,released=d<=.1))
    result=dict(schema='piano-skin-action-motion/v1',status='reported',side=side,frames=indices,fps=fps,
        input_sha256={str(p.relative_to(ROOT)):sha(p)for p in (root/'report.json',root/'diagnostic.anim.json',source_path)},
        code_sha256=sha(Path(__file__)),baseline=baseline,candidate=candidate,release=release,
        release_complete=bool(release)and all(r['released']for r in release),
        boundary_connections_audited=False,subframe_clearance_audited=False,force_or_comfort_validated=False,
        performance_accepted=False,rig_promoted=False)
    save(root/'motion_summary.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
