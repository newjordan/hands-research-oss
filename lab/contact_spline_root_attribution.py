"""Causal diagnostic ONLY: isolate inherited root/arm kinks from joint motion.

The frozen-root counterfactual is never exported as playable motion or audited
contact. Actual motion/geometry acceptance comes from the unchanged-root path.
"""
import copy
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.contact_spline_trial import FOLDER_OUT, SOURCE, seeds, at
from lab.contact_spline_compare import rms_difference
from lab.native_joint_path_trial import publish, sha
from blockout.rig.contact_spline import ContactJointSpline
from blockout.rig.hand import HandRig
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
import numpy as np


def main():
    source=json.loads(SOURCE.read_text()); rig=HandRig('L'); restored=seeds(source)
    file=FOLDER_OUT/'constrained0.PATH.json'
    path=ContactJointSpline.from_descriptor(json.loads(file.read_text()))
    skin=Skin('L',scale=.7284)
    operator,_=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
    times=np.linspace(path.begin,path.end,241)
    center=at(source,rig,restored,path,(path.begin+path.end)/2)['hands']['L']
    conditions={kind:[] for kind in ('actual','frozen_root_and_elbow')}
    for t in times:
        frame=at(source,rig,restored,path,float(t))
        hand=frame['hands']['L']
        conditions['actual'].append(operator@skin.from_frame(hand))
        counterfactual=copy.deepcopy(hand)
        counterfactual['root']=copy.deepcopy(center['root'])
        counterfactual['elbow']=copy.deepcopy(center['elbow'])
        conditions['frozen_root_and_elbow'].append(operator@skin.from_frame(counterfactual))
    diagnostic={k:rms_difference(np.array(v)*1000,times) for k,v in conditions.items()}
    result=dict(schema='contact-spline-root-attribution/v1',status='reported',
        source_sha256=sha(SOURCE),path_sha256=sha(file),grid_hz=960.,sites=241,
        material_mm=diagnostic,
        frozen_root_jerk_ratio=diagnostic['frozen_root_and_elbow']['jerk']/diagnostic['actual']['jerk'],
        root_counterfactual_contact_audited=False,root_counterfactual_exported=False,
        scope='Diagnostic attribution only, NOT feasible playing. Actual candidate root remains unchanged.',
        performance_accepted=False)
    publish(FOLDER_OUT/'ROOT_ATTRIBUTION.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
