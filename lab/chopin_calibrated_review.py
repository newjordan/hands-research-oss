"""Fresh calibrated-size performance pixels, not a pose warp of the archive.

Produces a fixed longer-lens two-hand camera and a declared 12fps review sample
of the native 24fps clock. Source-controller defects are labelled in the video.
No static repair/fold is silently integrated. The original archived soundtrack
segment is aligned using its saved source/presentation offset, not guessed.
"""
import copy,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
import numpy as np
FOLDER=ROOT/'artifacts/realism/chopin_calibrated_excerpt_20261013'
ENV={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','LP_NUM_THREADS':'2','LIBGL_ALWAYS_SOFTWARE':'1','MESA_SHADER_CACHE_DISABLE':'true'}
def run(argv,log=None):
    if log:
        with log.open('w') as f:subprocess.run(argv,cwd=ROOT,env=ENV,stdout=f,stderr=subprocess.STDOUT,check=True)
    else:subprocess.run(argv,cwd=ROOT,env=ENV,check=True)
def main():
    source=FOLDER/'excerpt.anim.json';a=json.loads(source.read_text());frames=list(range(0,len(a['frames']),2))
    if a['hand_scale']!=.7284 or a['fps']!=24 or len(frames)!=48:raise ValueError('Unexpected physical review clock/anatomy')
    c=copy.deepcopy(a);centre=np.array([-.12,-.015,.035]);eye=centre+1.38*np.array([.08,-.50,.86])/np.linalg.norm([.08,-.50,.86])
    for f in c['frames']:f['cam']=dict(pos=eye.tolist(),look=centre.tolist(),up=[0,0,1],lens=65,hide_head=True,hide_body=True)
    c['review_camera']=dict(fixed=True,lens_mm=65,source_geometry_unchanged=True,scope='View only; long lens is not a proof of human proportions')
    cam=FOLDER/'review_camera.anim.json';publish(cam,c)
    dest=FOLDER/'renders';dest.mkdir(exist_ok=True)
    if not all((dest/f'f_{i:05d}.png').exists() for i in frames):
        run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1','-P','blockout/blender_piano.py','--',str(cam),str(dest),'--frames',','.join(map(str,frames)),'--res','1280x720','--view','edit','--hide','body'],FOLDER/'review_render.log')
    seq=FOLDER/'sequence';seq.mkdir(exist_ok=True)
    pins={source.relative_to(ROOT).as_posix():sha(source),cam.relative_to(ROOT).as_posix():sha(cam)}
    for j,i in enumerate(frames):
        p=dest/f'f_{i:05d}.png';pins[p.relative_to(ROOT).as_posix()]=sha(p);q=seq/f'f_{j:05d}.png'
        if q.exists():
            if sha(p)!=sha(q):raise FileExistsError(q)
        else:os.link(p,q)
    archive=ROOT/'artifacts/realism/full_suite_progress_preview.mp4'
    report=ROOT/'lab/realism_results/full_suite_progress_20261011.json';saved=ROOT/'lab/realism_results/full_suite_preview_20261011.json'
    if sha(archive)!=json.loads(report.read_text())['video_sha256']:raise ValueError('Archived soundtrack provenance changed')
    offset=json.loads(saved.read_text())['main']['presentation_offset_seconds'];audio_start=float(a['start'])+offset
    pins.update({p.relative_to(ROOT).as_posix():sha(p) for p in (archive,report,saved,Path(__file__))})
    banner=FOLDER/'review_banner.txt'
    text='CHOPIN - FRESH CALIBRATED-SIZE REVIEW  |  HAND_SCALE .7284  |  65 mm fixed camera\nOriginal suite time 280-284 s. New inward fold/idle repair NOT integrated.\nCurrent-controller diagnostic: contact, clipping, anatomy and naturalness still FAIL / unaccepted.'
    if banner.exists() and banner.read_text()!=text:raise FileExistsError(banner)
    if not banner.exists():banner.write_text(text)
    out=FOLDER/'calibrated_review.mp4'
    if not out.exists():
        vf='drawbox=x=0:y=0:w=iw:h=85:color=black:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:textfile='+str(banner)+':fontsize=18:fontcolor=white:x=12:y=8'
        run(['ffmpeg','-v','error','-nostdin','-n','-framerate','12','-i',str(seq/'f_%05d.png'),'-ss',str(audio_start),'-i',str(archive),'-t','4','-map','0:v:0','-map','1:a:0','-vf',vf,'-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(out)])
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(out)]));v=next(s for s in probe['streams'] if s['codec_type']=='video')
    if v['nb_read_frames']!='48' or v['avg_frame_rate']!='12/1' or not any(s['codec_type']=='audio' for s in probe['streams']):raise ValueError('Review clock/AV mismatch')
    decoded=subprocess.run(['ffmpeg','-v','error','-i',str(out),'-f','null','-'],capture_output=True,text=True)
    if decoded.returncode or decoded.stderr:raise ValueError('AV decode failed '+decoded.stderr)
    if not all(sha(ROOT/p)==h for p,h in pins.items()):raise ValueError('Inputs changed while rendering')
    publish(FOLDER/'VIDEO_RECEIPT.json',dict(status='reported',video_sha256=sha(out),input_sha256=pins,ffprobe=probe,original_physical_source_seconds=[a['start'],a['start']+4],archived_audio_presentation_offset_seconds=offset,archived_audio_start_seconds=audio_start,full_decode_errors=0,hand_scale=.7284,display_fps=12,native_fps=24,frames=48,controller_integrated=False,performance_accepted=False,scope='Fresh native smaller-scale controller geometry rendered in a new four-second review excerpt. Not the full suite and not accepted piano playing. Original archived soundtrack is review audio, not independent note/contact evidence.'))
    print('FRESH_CALIBRATED_REVIEW_AV_READY',flush=True)
if __name__=='__main__':main()
