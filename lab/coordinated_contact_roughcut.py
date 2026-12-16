"""Fresh96Hz calibrated Chopin diagnostic using off-grid skin-driven bass keys.
Only source-owned bass44 native64..70 is corrected. Exterior/RH unaccepted.
"""
import copy,json,sys,subprocess,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_complete_frame
from lab.coordinated_bass_contact_eval import initialize,corrected_frame
from lab.coordinated_free_trial import OUT
from lab.coordinated_bass_motion_trial import FOLDER
from lab.free_thumb_transfer import SOURCE
from lab.free_thumb_review import camera,render
from lab.native_joint_path_trial import publish,sha

def main():
 gate=json.loads((FOLDER/'CONTACT_EVAL.json').read_text());assert gate['summary']['combined_eligible_clear']==25
 actual=json.loads((FOLDER/'contact_eval_actual/RECEIPT.json').read_text());assert actual['actual_clear']==3
 source=json.loads(SOURCE.read_text());native=copy.deepcopy(source);files=[OUT/'bass_scope/accepted_static.frame.json' if i==67 else FOLDER/f'site{i}.frame.json' for i in range(64,71)];frames={i:json.loads(p.read_text()) for i,p in zip(range(64,71),files)}
 for i,f in frames.items():native['frames'][i]=f
 initialize(source,frames);rigs={s:HandRig(s) for s in 'LR'};a=copy.deepcopy(source);a.pop('qa',None);a['frames']=[];a['fps']=96
 for j in range(384):
  site=j/4;i=int(site);u=site-i
  if 64<=site<=70:f=corrected_frame(i,u)[0]
  elif u==0:f=copy.deepcopy(native['frames'][i])
  elif i==95:f=copy.deepcopy(native['frames'][95]);f['t']=site/24
  else:f=interpolate_complete_frame(*native['frames'][i:i+2],u,rigs)
  a['frames'].append(f)
 a['review_scope']='Fresh calibrated96Hz same-skin key actuation at64..70 only. Interior25/25 CPU and3/3 actual selected holds; source joins/RH/force/naturalness unaccepted.'
 folder=OUT/'contact_chopin_review';folder.mkdir(exist_ok=True);anim=folder/'camera.anim.json';publish(anim,camera(a,[-.12,-.015,.035],1.38,65));render(anim,folder/'renders',list(range(384)),'1280x720')
 archive=ROOT/'artifacts/realism/full_suite_progress_preview.mp4';saved=ROOT/'lab/realism_results/full_suite_preview_20261011.json';offset=json.loads(saved.read_text())['main']['presentation_offset_seconds'];old=ROOT/'lab/realism_results/full_suite_progress_20261011.json';assert sha(archive)==json.loads(old.read_text())['video_sha256']
 title=folder/'caption.txt';title.write_text('CHOPIN CALIBRATED CONTACT ROUGHCUT | .7284 hands | actual held-bass gain\nSkin-derived key44 replay ONLY282.6667-282.9167s:25/25 sampled LH holds clear.\nExternal joins/RH still fail; NOT corrected full suite or natural/force acceptance.\n');movie=folder/'CHOPIN_CONTACT_ROUGHCUT.mp4';vf='drawbox=x=0:y=0:w=iw:h=87:color=black:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:textfile='+str(title)+':fontsize=18:fontcolor=white:x=12:y=8'
 subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate','96','-i',str(folder/'renders/f_%05d.png'),'-ss',str(source['start']+offset),'-i',str(archive),'-t','4','-map','0:v','-map','1:a','-vf',vf,'-r','24','-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(movie)],check=True)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]));v=next(s for s in probe['streams'] if s['codec_type']=='video');assert v['nb_read_frames']=='96' and v['avg_frame_rate']=='24/1' and any(s['codec_type']=='audio' for s in probe['streams']);subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True)
 pins={str(p.relative_to(ROOT)):sha(p) for p in [SOURCE,anim,archive,old,saved,FOLDER/'CONTACT_EVAL.json',FOLDER/'contact_eval_actual/RECEIPT.json',Path(__file__)]}
 publish(folder/'RECEIPT.json',dict(status='reported',video_sha256=sha(movie),input_sha256=pins,ffprobe=probe,full_decode_errors=0,source_seconds=[280,284],audio_start_seconds=source['start']+offset,geometry_source='384 fresh native96Hz renders, not archive-scaled',source_owned_bass_interval=[64,70],external_joins_accepted=False,right_hand_accepted=False,performance_accepted=False,scope='Four-second diagnostic, only. Contact evaluator used96Hz before24Hz display. Not C2, CCD, natural playing or new full suite.'))
 print('CALIBRATED_SKIN_DRIVEN_CHOPIN_REVIEW_FULL_AV_DECODE_OK')
if __name__=='__main__':main()
