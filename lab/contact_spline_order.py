"""Bounded residual audit of source hand order in the total contact experiment."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.contact_spline import ContactJointSpline
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from lab.contact_spline_trial import FOLDER_OUT,SOURCE,seeds,at
from lab.native_joint_path_trial import publish,sha

def main():
    source=json.loads(SOURCE.read_text());rig=HandRig('L');restored=seeds(source)
    file=sorted(FOLDER_OUT.glob('constrained*.PATH.json'))[-1]
    path=ContactJointSpline.from_descriptor(json.loads(file.read_text()))
    skin=Skin('L',scale=.7284);op,faces=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    weight=op@skin.weights
    regions=[np.flatnonzero(weight[:,skin.bone_index[f'finger{d}-3']]>.2) for d in range(1,6)]
    rows=[]
    for t in np.linspace(path.begin,path.end,241):
        hand=at(source,rig,restored,path,float(t))['hands']['L'];vertices=op@skin.from_frame(hand)
        centroid=np.array([vertices[ids].mean(axis=0) for ids in regions])
        # Left-hand spatial order runs from thumb toward little finger in -x.
        gaps=-np.diff(centroid[:,0])*1000.
        rows.append(dict(time=float(t),adjacent_centroid_x_gaps_mm=gaps.tolist()))
    result=dict(status='reported',input_sha256={str(file.relative_to(ROOT)):sha(file)},
        sites=len(rows),minimum_adjacent_centroid_gap_mm=float(min(min(r['adjacent_centroid_x_gaps_mm']) for r in rows)),
        records=rows,scope='Distal centroid order only, weaker than the independently audited full triangle skin nonintersection. No interhand or human comfort certificate.',
        performance_accepted=False)
    publish(FOLDER_OUT/'DIGIT_ORDER_DIAGNOSTIC.json',result)
    print('DIGIT_CENTROID_ORDER_REPORTED',result['minimum_adjacent_centroid_gap_mm'])

if __name__=='__main__':main()
