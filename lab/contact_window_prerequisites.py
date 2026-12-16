"""Fail-closed original-score prerequisite gate for a frozen repertoire window."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_frame
from blockout.rig.contact_window import collocation_sites,uniform_timestep
from lab.skin_action_trial import original_duties,original_releases
from lab.contact_feasibility_trial import save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--challenge',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--frames',default='42,43,44,45,46,47')
    parser.add_argument('--substeps',type=int,default=4)
    parser.add_argument('--release-source-ownership',action='store_true',help=
        'Require known historical release ownership, not current assignment of the ended key')
    args=parser.parse_args()
    source_path=args.source.resolve();challenge_path=args.challenge.resolve()
    source=json.loads(source_path.read_text());challenge=json.loads(challenge_path.read_text())
    if source['hand_scale']!=.7284 or source['start']!=challenge['start'] or challenge['candidate_index']!=24:
        raise ValueError('Frozen normal-size candidate24 required; no redraw')
    indices=[int(i) for i in args.frames.split(',')]
    if not indices or any(b!=a+1 for a,b in zip(indices,indices[1:])):
        raise ValueError('Chronological original window required')
    frames=[source['frames'][i] for i in indices];uniform_timestep(frames)
    rows=[]
    for side in ('L','R'):
        rig=HandRig(side)
        for i,fraction in collocation_sites(len(indices),args.substeps):
            frame=frames[i] if fraction==0 else interpolate_frame(frames[i],frames[i+1],fraction,{side:rig})
            duties=original_duties(source,frame,side);releases=original_releases(source,frame,side)
            missing=[dict(role='held',pitch=d['pitch'],digit=d['digit']) for d in duties if not d['assigned']]
            missing.extend(dict(role='release',pitch=d['pitch'],digit=d['digit']) for d in releases
                if not (d['digit'] in range(1,6) if args.release_source_ownership else d['assigned']))
            valid=bool(duties+releases) and not missing
            rows.append(dict(side=side,index=indices[i],fraction=fraction,t=frame['t'],
                             original_duties=duties,original_releases=releases,missing=missing,ownership_retained=valid))
    valid=all(row['ownership_retained'] for row in rows)
    result=dict(schema='piano-window-prerequisites/v1',status='reported',input_sha256={
        str(p.relative_to(ROOT)):sha(p) for p in (source_path,challenge_path,Path(__file__),ROOT/'lab/skin_action_trial.py')},
        candidate_index=24,no_redraw=True,frames=indices,substeps=args.substeps,records=rows,
        release_ownership_mode='historical owner' if args.release_source_ownership else 'legacy current old-pitch assignment',
        preflight_valid=valid,performance_accepted=False,rig_promoted=False,
        reason='Original score ownership prerequisite only; no geometry/comfort acceptance')
    save(args.out,result)
    for side in ('L','R'):
        failed=[dict(index=r['index'],fraction=r['fraction'],t=r['t'],missing=r['missing'])
                for r in rows if r['side']==side and not r['ownership_retained']]
        print(json.dumps(dict(side=side,failed_samples=failed)),flush=True)
    print('ORIGINAL_WINDOW_OWNERSHIP_RETAINED' if valid else 'ORIGINAL_WINDOW_OWNERSHIP_FAILED')
    print('PERFORMANCE_NOT_ACCEPTED; RIG_NOT_PROMOTED')
    raise SystemExit(0 if valid else 2)


if __name__=='__main__':
    main()
