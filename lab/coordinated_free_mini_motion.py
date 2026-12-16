"""Matched slow-motion research mini-viz, not a performance roughcut.

Uses the serialized evaluator at 96Hz; does NOT silently replay the saved
24fps candidate through linear interpolation. Sound deliberately omitted.
"""
import copy, json, os, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.coordinated_free_trial import OUT
from lab.coordinated_free_audit import initialize, frame
from lab.free_thumb_transfer import SOURCE
from lab.free_thumb_review import camera, render
from lab.native_joint_path_trial import publish, sha
from PIL import Image, ImageDraw, ImageFont


def main():
    source=json.loads(SOURCE.read_text())
    descriptors={k:json.loads((OUT/k/'PATH.json').read_text()) for k in ('thumb','coordinated')}
    initialize(source,descriptors)
    folder=OUT/'mini_motion';folder.mkdir(exist_ok=True)
    sites=[60+i*.25 for i in range(57)]
    a=copy.deepcopy(source);a.pop('qa',None);a['frames']=[];mapping=[]
    for site in sites:
        for kind in ('source','coordinated'):
            a['frames'].append(frame(kind,site));mapping.append(dict(site=site,treatment=kind))
    anim=folder/'camera.anim.json';publish(anim,camera(a,[-.18,.035,.035],.88,65))
    publish(folder/'DISPLAY_MAP.json',mapping)
    render(anim,folder/'renders',list(range(len(a['frames']))),'640x400')
    seq=folder/'sequence';seq.mkdir(exist_ok=True)
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',20)
    audit=json.loads((OUT/'AUDIT.json').read_text())
    rows={(r['treatment'],r['site']):r for r in audit['records']}
    for j,site in enumerate(sites):
        canvas=Image.new('RGB',(1280,480),'#111b26');d=ImageDraw.Draw(canvas)
        for col,kind in enumerate(('source','coordinated')):
            canvas.paste(Image.open(folder/'renders'/f'f_{2*j+col:05d}.png').convert('RGB'),(640*col,40))
            r=rows[(kind,site)]
            d.text((640*col+12,10),f'{kind.upper()} | original suite {280+site/24:.4f}s',font=font,fill='white')
            d.text((640*col+12,440),f"crossings {r['self_intersections']} | key penetration {r['instrument']['maximum_penetration_mm']:.3f} mm",font=font,fill='#ffd09d')
        canvas.save(seq/f'f_{j:05d}.png')
    movie=folder/'MINI_MOTION.mp4'
    subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-framerate','24','-i',str(seq/'f_%05d.png'),'-c:v','libx264','-threads','2','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(movie)],check=True)
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',str(movie)]))
    v=next(s for s in probe['streams'] if s['codec_type']=='video')
    if v['nb_read_frames']!='57' or v['avg_frame_rate']!='24/1':raise ValueError('Mini-motion frame/timing mismatch')
    subprocess.run(['ffmpeg','-v','error','-i',str(movie),'-f','null','-'],check=True)
    inputs=[SOURCE,anim,OUT/'AUDIT.json',OUT/'coordinated/PATH.json',OUT/'thumb/PATH.json',Path(__file__)]
    publish(folder/'RECEIPT.json',dict(status='reported',video_sha256=sha(movie),input_sha256={str(p.relative_to(ROOT)):sha(p) for p in inputs},ffprobe=probe,full_decode_errors=0,display_speed=.25,audio=False,performance_accepted=False,scope='57 matched serialized-evaluator sites played at four-times slow motion. Research mini-viz, not Chopin/audio/full-suite improved-performance roughcut. No continuous geometry or naturalness acceptance.'))
    print('MATCHED_SLOW_MOTION_MINI_VIZ_READY')


if __name__=='__main__':main()
