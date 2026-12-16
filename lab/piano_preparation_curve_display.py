"""Matched render assembly. Real-time and 4x review are labelled, never retime source."""
import argparse,json,subprocess
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('review',type=Path);a=p.parse_args()
    timing=json.loads((a.review/'TIMING.json').read_text());dt=timing['interval_s']
    font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
    small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
    cols=5;cellw,cellh=400,355
    sheet=Image.new('RGB',(cols*cellw,cellh*2+110),'#141923');draw=ImageDraw.Draw(sheet)
    draw.text((15,10),'SAME ENDPOINTS / SAME 0.125s — direct vs native C2 detour',font=font,fill='white')
    draw.text((15,43),'Blender skin; diagnostic only; dense audit pending; neither candidate is admitted',font=small,fill='#f0c883')
    for row,name in enumerate(('direct','detour')):
        for col,ix in enumerate((0,4,8,12,16)):
            im=Image.open(a.review/(name+'_frames')/f'f_{ix:05d}.png').convert('RGB');im.thumbnail((400,300))
            x,y=col*cellw,row*cellh+90;sheet.paste(im,(x,y))
            draw.text((x+10,y+302),f'{name}: +{dt*ix/16*1000:.2f} ms',font=small,fill='white')
    sheet.save(a.review/'MATCHED.png')
    video=a.review/'video_frames';video.mkdir(exist_ok=False)
    for j in range(256):
        slow=j>=128;local=(j%128)/64.;move=dt*(4 if slow else 1);u=min(1.,(local%.75)/move);ix=round(u*16)
        frame=Image.new('RGB',(1280,570),'#141923');d=ImageDraw.Draw(frame)
        for col,name in enumerate(('direct','detour')):
            im=Image.open(a.review/(name+'_frames')/f'f_{ix:05d}.png').convert('RGB');im.thumbnail((640,480));frame.paste(im,(col*640,90))
            d.text((col*640+15,63),name.upper(),font=small,fill='white')
        d.text((15,8),'4x SLOW diagnostic replay' if slow else 'REAL TIME — 0.125 s (with review dwell/repeat)',font=font,fill='white')
        d.text((15,37),'Not accepted: speed/jerk, source joins, continuous clearance and naturalness remain separate gates',font=small,fill='#f0c883')
        frame.save(video/f'f_{j:05d}.png')
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-n','-framerate','64','-i',str(video/'f_%05d.png'),'-c:v','libx264','-crf','18','-pix_fmt','yuv420p','-movflags','+faststart',str(a.review/'MATCHED.mp4')],check=True)
    (a.review/'DISPLAY_TIMING.json').write_text(json.dumps(dict(status='reported',source_duration_s=dt,fps=64,frames=256,display_duration_s=4,slow_factor=4,source_retimed=False,naturalness_accepted=False),indent=2))
    print('MATCHED_DISPLAY_REPORTED',a.review/'MATCHED.png',a.review/'MATCHED.mp4')


if __name__=='__main__':main()
