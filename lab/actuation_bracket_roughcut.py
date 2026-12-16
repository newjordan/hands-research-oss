"""Conditional review edit from measured gain + unchanged saved suite footage.
No diagnostic pose is substituted into a Chopin performance. Explicitly labels
an old controller, original audio timing, diagnostic static poses, and remaining
failures. Publishes fresh files exclusively and checks complete AV decode.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from lab.actuation_bracket_review import FOLDER


def run(argv):
    subprocess.run(argv,check=True,env={**os.environ,'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1'})


def main():
    idle_mode='--idle-local-gain' in sys.argv
    clean_v2='--clean-caption-v2' in sys.argv
    scale_warning='--archive-size-warning-v3' in sys.argv
    suffix='_v3' if scale_warning else '_v2' if clean_v2 else ''
    if idle_mode:
        idle=FOLDER/'idle_rest'
        review=json.loads((idle/'REVIEW.json').read_text())
        actual=json.loads((idle/'ACTUAL_LEFT.json').read_text())
        crossings=review['actual_crossings']
        local_gain=crossings[0]>=50 and crossings[-1]==0 and all(v==0 for v in review['actual_instrument_mm'])
        evidence=[idle/'REVIEW.json',idle/'ACTUAL_LEFT.json',idle/'SEED_REPLAY.json',idle/'MEASUREMENTS.json',Path(__file__)]
        scope='Measured static idle-hand clipping gain; transition NOT integrated into saved Chopin performance'
        decision=dict(local_gain=local_gain)
    else:
        decision=json.loads((FOLDER/'COMPARISON.json').read_text())
        evidence=[FOLDER/'COMPARISON.json',FOLDER/'PANEL_RECEIPT.json',Path(__file__)]
        scope='Measured short-window contact/motion proposal; bracket NOT integrated into saved Chopin performance'
    if not decision['local_gain']:
        publish(FOLDER/'ROUGH_CUT_DECISION.json',dict(status='reported',produced=False,
            reason='No decent joint contact/motion gain against matched control under predeclared criteria',
            comparison_sha256=sha(FOLDER/'COMPARISON.json'),rig_promoted=False))
        print('ROUGH_CUT_DEFERRED_NO_JOINT_GAIN');return
    source=ROOT/'artifacts/realism/full_suite_progress_preview.mp4'
    panel=FOLDER/'idle_rest/IDLE_PANEL.png' if idle_mode else FOLDER/'MATCHED_PANEL.png'
    expected=json.loads((ROOT/'lab/realism_results/full_suite_progress_20261011.json').read_text())['video_sha256']
    if sha(source)!=expected:raise ValueError('Saved suite hash differs from archived receipt')
    hashes={p.relative_to(ROOT).as_posix():sha(p) for p in [source,panel]+evidence}
    # Saved source presentation includes an opening 479/12 - 39.9 seconds offset.
    archive=json.loads((ROOT/'lab/realism_results/full_suite_preview_20261011.json').read_text())
    offset=archive['main']['presentation_offset_seconds']
    pedal=json.loads((ROOT/'artifacts/realism/key_action_recovered_pedal.json').read_text())
    chopin_start=pedal['domain'][0]+offset
    if idle_mode:
        description=f'Actual static inactive-hand skin crossings {crossings[0]} -> {crossings[-1]}; wrist and music unchanged.'
    else:
        c=decision['treatments']['matched_control']['summary'];b=decision['treatments']['inner_bracket']['summary']
        description=f'New short-window diagnostic: {c["sampled_playing_clear"]}/81 -> {b["sampled_playing_clear"]}/81.'
    title=FOLDER/('cut_banner'+suffix+'.txt')
    title.write_text('CHOPIN / KNIGHTS SUITE - ROUGH REVIEW\nSaved controller footage; new local repair NOT integrated. Contact/clipping unresolved.\n'+('Archive anatomy HAND_SCALE=1: 37.3% oversized vs .7284 research; wrist roll still under review.\n' if scale_warning else '')+description+' No whole-piece acceptance.\n')
    intro=FOLDER/('review_intro'+suffix+'.mp4');suite=FOLDER/('suite_labelled'+suffix+'.mp4')
    for file in (intro,suite,FOLDER/('chopin_roughcut'+suffix+'.mp4'),FOLDER/('suite_roughcut'+suffix+'.mp4')):
        if file.exists():raise FileExistsError(file)
    run(['ffmpeg','-v','error','-nostdin','-n','-loop','1','-i',str(panel),'-f','lavfi','-i','anullsrc=r=48000:cl=stereo',
         '-t','8','-vf','scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1',
         '-r','12','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k',str(intro)])
    banner="drawbox=x=0:y=0:w=iw:h="+str(116 if scale_warning else 96)+":color=black:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:textfile="+str(title)+":fontsize=18:fontcolor=white:x=12:y=8"
    run(['ffmpeg','-v','error','-nostdin','-n','-i',str(source),'-vf',
         'scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1,'+banner,
         '-r','12','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k',str(suite)])
    for label,start in [('suite',0.),('chopin',chopin_start)]:
        out=FOLDER/(label+'_roughcut'+suffix+'.mp4')
        graph=f'[0:v]setpts=PTS-STARTPTS[v0];[0:a]asetpts=PTS-STARTPTS[a0];[1:v]trim=start={start},setpts=PTS-STARTPTS[v1];[1:a]atrim=start={start},asetpts=PTS-STARTPTS[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]'
        run(['ffmpeg','-v','error','-nostdin','-n','-i',str(intro),'-i',str(suite),'-filter_complex',graph,
            '-map','[v]','-map','[a]','-c:v','libx264','-threads','2','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-movflags','+faststart',str(out)])
        probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(out)]))
        video=next(s for s in probe['streams'] if s['codec_type']=='video')
        assert video['width']==1280 and video['height']==720 and video['avg_frame_rate']=='12/1'
        assert any(s['codec_type']=='audio' for s in probe['streams'])
        check=subprocess.run(['ffmpeg','-v','error','-i',str(out),'-f','null','-'],capture_output=True,text=True)
        if check.returncode or check.stderr:raise ValueError('Full decode failed: '+check.stderr)
        assert all(sha(ROOT/p)==h for p,h in hashes.items())
        publish(FOLDER/(label+'_roughcut_receipt'+suffix+'.json'),dict(status='reported',schema='skin-bracket-rough-review/v1',
            video=out.relative_to(ROOT).as_posix(),sha256=sha(out),input_sha256=hashes,ffprobe=probe,
            full_decode_errors=0,diagnostic_prologue_seconds=8.,source_presentation_start=start,
            source_performance_playback_speed=1.,source_chopin_domain=pedal['domain'],original_source_audio_timing_preserved=True,
            controller_integrated=False,rig_promoted=False,whole_piece_accepted=False,review_trigger=scope,
            scope='New review edit of SAVED controller footage with static diagnostic prologue; NOT a newly corrected Chopin performance'))
        print('ROUGH_REVIEW_FULL_DECODE_OK',out,flush=True)


if __name__=='__main__':main()
