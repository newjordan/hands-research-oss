"""Frozen challenge33 transfer of the measured 2 degree left idle-abduction offset.

No search after viewing challenge results; no easier song/sample redraw. Retain
all original native joints/root/keys except the same unassigned coordinate. Full
original held/release ledger remains the audit authority, not incoming key state.
"""
import copy,json,os,sys
from pathlib import Path
for n in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[n]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector
from lab.native_relaxation_trial import rebuild
from lab.skin_action_trial import original_duties
from lab.contact_feasibility_trial import save,sha

ART=ROOT/'artifacts/realism/two_hand_context_20261013'

def main():
    src=ART/'challenge33_source.anim.json';source=json.loads(src.read_text())
    frozen=ROOT/'lab/references/two_hand_context_20261013/challenge33.json';challenge=json.loads(frozen.read_text())
    if source['start']!=challenge['start']or source['hand_scale']!=challenge['hand_scale']or len(source['frames'])!=84:
        raise ValueError('Wrong frozen draw, time or scale')
    midi=ROOT/challenge['song']['midi']
    if sha(midi)!=challenge['song']['midi_sha256']:raise ValueError('Frozen song source changed')
    rig=HandRig('L');output=copy.deepcopy(source);rows=[]
    for i in (30,42,54):
        frame=output['frames'][i];hand=frame['hands']['L'];q=pose_vector(rig,hand)[6:].copy()
        held=original_duties(source,frame,'L')
        if hand['assigned_keys'][2]is not None or any(d['digit']==3 for d in held):
            raise ValueError('Frozen offset test site is not idle; retain ineligible failure, do not redraw')
        original=q.copy();q[rig.sl[2]]+=np.deg2rad(2.)
        if np.any(q<rig.lo-1e-9)or np.any(q>rig.hi+1e-9):raise ValueError('Frozen offset exceeds anatomy')
        hand2=rebuild(rig,hand,q)
        for duty in held:
            digit=duty['digit']-1
            if hand2['fingers'][digit]!=hand['fingers'][digit]:raise ValueError('Held finger moved')
        if hand2['root']!=hand['root']or hand2['elbow']!=hand['elbow']:raise ValueError('Wrist/arm moved')
        frame['hands']['L']=hand2
        rows.append(dict(frame=i,idle_digit=3,offset_deg=2.,held_digit_geometry_exact=True,
            native_root_exact=True,maximum_joint_correction_deg=float(np.max(abs(q-original))*180/np.pi)))
    output['experiment_provenance']=dict(scope='Fixed +2 deg left idle abduction, challenge33 static transfer only',
        performance_accepted=False,rig_promoted=False)
    save(ART/'challenge33_2deg.anim.json',output)
    save(ART/'challenge33_transfer_manifest.json',dict(status='reported',frames=[30,42,54],offset_deg=2.,
        source_sha256=sha(src),frozen_draw_sha256=sha(frozen),song_sha256=sha(midi),
        candidate_sha256=sha(ART/'challenge33_2deg.anim.json'),code_sha256=sha(Path(__file__)),
        no_redraw=True,fit_to_challenge33=False,records=rows,
        performance_accepted=False,rig_promoted=False,comfort_validated=False))
    print('FIXED_CHALLENGE33_LEFT_OFFSET_EMITTED; NOT_ACCEPTED')

if __name__=='__main__':main()
