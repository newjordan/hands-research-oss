"""Find simultaneous ledger finger-order conflicts hidden by thumb exemptions.

No pose or source edit. Thumb-under during sequential scale playing is not
inferred from isolated frames. Only overlapping held original obligations count.
For this no-crossing objective, thumb exemption is not a feasible contact plan.
"""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.palm_inward_repair import BASE,OUT
from lab.skin_action_trial import original_duties
from lab.native_joint_path_trial import publish,sha


def main():
    source=json.loads(BASE.read_text());candidate_path=OUT/'candidate.anim.json'
    candidate=json.loads(candidate_path.read_text());rows=[]
    for i,frame in enumerate(candidate['frames']):
        for side,sign in (('L',-1),('R',1)):
            duties=original_duties(source,frame,side);pairs=[]
            for j,first in enumerate(duties):
                for second in duties[j+1:]:
                    if first['digit'] is None or second['digit'] is None:continue
                    if (first['digit']-second['digit'])*(first['pitch']-second['pitch'])*sign<0:
                        pairs.append(dict(first=first,second=second))
            if pairs:rows.append(dict(site=i,side=side,absolute_time=source['start']+frame['t'],pairs=pairs))
    publish(OUT/'FINGER_ORDER_ATTRIBUTION.json',dict(schema='held-finger-order-attribution/v1',status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in [BASE,candidate_path,Path(__file__),ROOT/'blockout/piano.py']},
        observed_hand_frames=192,violating_hand_frames=len(rows),records=rows,
        controller_thumb_exemptions=['fingering held-order transition penalty','_conflicts reallocation check'],
        thumb_under_musically_permitted_in_general=True,no_crossing_objective_satisfied=False,
        scope='Simultaneously held ledger pitch/digit ordering only. Not geometric finger crossing/clearance or a claim that natural pianists never pass thumbs under.',
        performance_accepted=False))
    print('ORIGINAL_SIMULTANEOUS_FINGER_ORDER_CONFLICTS',len(rows),flush=True)


if __name__=='__main__':main()
