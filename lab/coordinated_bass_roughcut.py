"""Fresh calibrated four-second Chopin diagnostic after actual static contact gain.
Only audited original-bass native64..70 proposals substituted. External joins
unaccepted and labelled. Not an improved full suite or C2/natural playing claim.
"""
import copy,json,os,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.coordinated_free_trial import OUT
from lab.coordinated_bass_motion_trial import FOLDER
from lab.free_thumb_transfer import SOURCE
from lab.free_thumb_review import camera,render
from lab.native_joint_path_trial import publish,sha

def main():
 actual=json.loads((OUT/'bass_scope/ACTUAL.json').read_text());assert actual['records'][1]['sampled_action_clear']
 gate=json.loads((FOLDER/'PATH_AUDIT.json').read_text());assert gate['summary']['hold_pass']>0
 receipt=json.loads((FOLDER/'actual/RECEIPT.json').read_text());assert receipt['restored_actual_clear'][0] and receipt['restored_actual_clear'][-1] and not receipt['restored_actual_clear'][1]
 folder=OUT/'chopin_review';folder.mkdir(exist_ok=True);a=json.loads(SOURCE.read_text());a.pop('qa',None)
 for i in range(64,71):
  q=OUT/'bass_scope/accepted_static.frame.json' if i==67 else FOLDER/f'site{i}.frame.json'
  a['frames'][i]=json.loads(q.read_text())
 a['review_scope']='Diagnostic calibrated Chopin: source-owned bass restored64..70 only. Failed external splice/RH/whole performance. Not natural-playing acceptance.'
 anim=folder/'camera.anim.json';publish(anim,camera(a,[-.12,-.015,.035],1.38,65));frames=list(range(96));render(anim,folder/'renders',frames,'1280x720')
 archive=ROOT/'artifacts/realism/full_suite_progress_preview.mp4';old=ROOT/'lab/realism_results/full_suite_progress_20261011.json';saved=ROOT/'lab/realism_results/full_suite_preview_20261011.json'
 assert sha(archive)==json.loads(old.read_text())['video_sha256'];offset=json.loads(saved.read_text())['main']['presentation_offset_seconds']
 title=folder/'caption.txt';title.write_text('CHOPIN CALIBRATED CONTACT ROUGHCUT | .7284 hands | actual static bass gain\nSource-owned bass restored ONLY282.6667-282.9167s. External joins and RH still fail.\nDiagnostic4s excerpt:8/25 interior samples FAIL; external joins/RH fail. NOT a corrected suite.\n')
 movie=folder/'CHOPIN_CONTACT_ROUGHCUT.mp4';vf='drawbox=x=0:y=0:w=iw:h=87:color=black:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:textfile='+str(title)+':fontsize=18:fontcolor=white:x=12:y=8'
 subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate','24','-i',str(folder/'renders/f_%05d.png'),'-ss',str(a['start']+offset),'-i',str(archive),'-t','4','-map','0:v','-map','1:a','-vf',vf,'-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(movie)],check=True)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]));v=next(s for s in probe['streams'] if s['codec_type']=='video');assert v['nb_read_frames']=='96' and v['avg_frame_rate']=='24/1' and any(s['codec_type']=='audio' for s in probe['streams']);subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True)
 inputs=[SOURCE,anim,archive,old,saved,OUT/'bass_scope/ACTUAL.json',FOLDER/'PATH_AUDIT.json',FOLDER/'actual/RECEIPT.json',Path(__file__)]
 publish(folder/'RECEIPT.json',dict(status='reported',video_sha256=sha(movie),input_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},ffprobe=probe,full_decode_errors=0,source_seconds=[280,284],audio_start_seconds=a['start']+offset,source_owned_bass_only_native_frames=list(range(64,71)),external_joins_accepted=False,right_hand_accepted=False,performance_accepted=False,scope='Fresh96-frame diagnostic; real local static/short-window gain, not natural/complete Chopin suite acceptance'))
 print('CALIBRATED_CHOPIN_CONTACT_REVIEW_FULL_AV_DECODE_OK')
if __name__=='__main__':main()
