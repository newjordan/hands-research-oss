"""Emit a labelled real-time local paired diagnostic, not a complete passage."""
import json,sys,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from PIL import Image,ImageDraw,ImageFont
from lab.contact_spline_trial import FOLDER_OUT
from lab.native_joint_path_trial import publish,sha


def main():
    folder=FOLDER_OUT/'actual'
    sequence=folder/'real_sequence';sequence.mkdir(exist_ok=True)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20)
    total=208
    for k in range(total):
        # 25 samples are .25/24 seconds apart. Eight 24-frame replay loops
        # each last .25s at 96fps; the final 16 frames hold the endpoint.
        sample=k%24 if k<192 else 24
        frame=Image.new('RGB',(1520,556),'#101923');d=ImageDraw.Draw(frame)
        d.text((16,10),'REAL-TIME LOCAL DIAGNOSTIC: linear contact path / optimized total joints',font=font,fill='white')
        for col,index in enumerate((2*sample,2*sample+1)):
            frame.paste(Image.open(folder/'renders'/f'f_{index:05d}.png').convert('RGB'),(col*760,48))
        caption='Repeated 0.25s local loops; replay cuts are NOT joins to the source performance.' if k<192 else 'Endpoint held for review. Original source entry/exit and full performance are unaccepted.'
        d.text((16,518),caption,font=font,fill='#ffbf92')
        frame.save(sequence/f'f_{k:05d}.png')
    movie=folder/'LOCAL_REAL_TIME.mp4'
    subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate','96','-i',str(sequence/'f_%05d.png'),
        '-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-an','-movflags','+faststart',str(movie)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]))
    stream=probe['streams'][0]
    if stream['nb_read_frames']!=str(total) or stream['width']!=1520 or stream['height']!=556:raise ValueError('Export shape mismatch')
    subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True)
    publish(folder/'REAL_TIME_RECEIPT.json',dict(status='reported',video_sha256=sha(movie),ffprobe=probe,
        replay_cuts_are_not_source_joins=True,source_sample_delta_seconds=.25/24,frames=total,
        full_decode_errors=0,audio_included=False,performance_accepted=False))

if __name__=='__main__':main()
