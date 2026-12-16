"""Retired oversized archive montage; explicit historical use only.

Current native-size delivery: lab/normal_hand_delivery.py.
"""
import json,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.coordinated_free_trial import OUT
from lab.native_joint_path_trial import publish,sha

def run(args):subprocess.run(['ffmpeg','-v','error','-nostdin','-n']+args,check=True)
def main():
 if '--historical-archive-only' not in sys.argv:
  raise SystemExit('Oversized archive review retired. Use lab/normal_hand_delivery.py --full-suite --out NEW_DIRECTORY for native .7284 hands. Historical montage requires explicit --historical-archive-only; never use it as the current performance.')
 result=json.loads((OUT/'bass_scope/ACTUAL.json').read_text());assert result['records'][1]['sampled_action_clear'];folder=OUT/'suite_review_final';folder.mkdir(exist_ok=True)
 panel=OUT/'bass_scope/MINI_VIZ.png';fresh=OUT/'contact_chopin_review/CHOPIN_CONTACT_ROUGHCUT.mp4';old=ROOT/'artifacts/realism/full_suite_progress_preview.mp4';old_receipt=ROOT/'lab/realism_results/full_suite_progress_20261011.json';saved=ROOT/'lab/realism_results/full_suite_preview_20261011.json';pedal=ROOT/'artifacts/realism/key_action_recovered_pedal.json'
 assert sha(old)==json.loads(old_receipt.read_text())['video_sha256'];offset=json.loads(saved.read_text())['main']['presentation_offset_seconds'];start=json.loads(pedal.read_text())['domain'][0]+offset
 caption=folder/'caption.txt';caption.write_text('SAVED CONTROLLER ARCHIVE | native hands37.3% larger than .7284 research\nNew calibrated bass-contact gain is ONLY in the preceding diagnostic, NOT this archive.\nOriginal source timing/audio; clipping, extreme roll and whole-piece playing still unresolved.\n')
 intro=folder/'INTRO.mp4';run(['-loop','1','-i',str(panel),'-f','lavfi','-i','anullsrc=r=48000:cl=stereo','-t','6','-vf','scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1','-r','24','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k',str(intro)])
 archive=folder/'ARCHIVE_LABELLED.mp4';vf='scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,drawbox=x=0:y=0:w=iw:h=87:color=black:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:textfile='+str(caption)+':expansion=none:fontsize=18:fontcolor=white:x=12:y=8';run(['-i',str(old),'-vf',vf,'-r','24','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k',str(archive)])
 inputs=[panel,fresh,OUT/'contact_chopin_review/RECEIPT.json',old,old_receipt,saved,pedal,Path(__file__),OUT/'bass_scope/ACTUAL.json'];pins={str(p.relative_to(ROOT)):sha(p) for p in inputs};records=[]
 for kind,time in [('CHOPIN',start),('SUITE',0.)]:
  movie=folder/(kind+'_REVIEW.mp4');g=f'[0:v]setpts=PTS-STARTPTS[v0];[0:a]asetpts=PTS-STARTPTS[a0];[1:v]setpts=PTS-STARTPTS[v1];[1:a]asetpts=PTS-STARTPTS[a1];[2:v]trim=start={time},setpts=PTS-STARTPTS[v2];[2:a]atrim=start={time},asetpts=PTS-STARTPTS[a2];[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[v][a]';run(['-i',str(intro),'-i',str(fresh),'-i',str(archive),'-filter_complex',g,'-map','[v]','-map','[a]','-r','24','-fps_mode','cfr','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(movie)])
  probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]));v=next(s for s in probe['streams'] if s['codec_type']=='video');assert v['width']==1280 and v['height']==720 and v['avg_frame_rate']=='24/1' and any(s['codec_type']=='audio' for s in probe['streams']);subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True);records.append(dict(kind=kind,path=str(movie.relative_to(ROOT)),sha256=sha(movie),ffprobe=probe,full_decode_errors=0,archive_start_seconds=time))
 assert all(sha(ROOT/p)==h for p,h in pins.items());publish(folder/'RECEIPT.json',dict(status='reported',input_sha256=pins,records=records,static_intro_seconds=6,fresh_diagnostic_seconds=4,archive_scale_linear_excess_percent=(1/.7284-1)*100,archive_source_audio_timing_preserved=True,production_controller_changed=False,full_suite_new_gain_integrated=False,performance_accepted=False,scope='New review edit of retained archived performances with actual contact-gain prologue and fresh calibrated4s diagnostic. NOT a newly corrected full suite.'))
 print('CHOPIN_AND_SUITE_REVIEW_FULL_AV_DECODE_OK')
if __name__=='__main__':main()
