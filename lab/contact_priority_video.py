"""Package two unchanged 84-frame Brahms diagnostics; no acceptance implied."""
import hashlib
import json
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'artifacts/realism/contact_priority_20261013/brahms_regression'
REF = ROOT / 'lab/references/contact_priority_20261013'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    modes = ('planned', 'locked')
    fingerprints, inventory = {}, {}
    for mode in modes:
        source = BASE / f'{mode}.anim.json'
        a = json.loads(source.read_text())
        assert len(a['frames']) == 84 and a['fps'] == 24 and a['hand_scale'] == .7284
        fingerprints[str(source.relative_to(ROOT))] = sha(source)
        frames = sorted((BASE / f'{mode}_motion_frames').glob('f_*.png'))
        assert [p.name for p in frames] == [f'f_{i:05d}.png' for i in range(84)]
        assert 'done 84 frames' in (REF / f'{mode}_motion_render.log').read_text()
        inventory[mode] = {}
        for p in frames:
            with Image.open(p) as im:
                im.load(); assert im.size == (768, 432)
            inventory[mode][str(p.relative_to(ROOT))] = sha(p)
    video = BASE / 'contact_priority_diagnostic.mp4'
    if video.exists():
        raise ValueError('Do not replace a published diagnostic')
    font = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    filt = (f"[0:v]drawtext=fontfile={font}:text='Planned formation':x=12:y=12:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.75[l];"
            f"[1:v]drawtext=fontfile={font}:text='Contact-first carry - experimental':x=12:y=12:fontsize=22:fontcolor=white:box=1:boxcolor=black@0.75[r];"
            '[l][r]hstack=inputs=2,'
            f"drawtext=fontfile={font}:text='Normal-size rig - BOTH FAIL music and actual skin clearance':x=12:y=h-32:fontsize=22:fontcolor=0xffc57d:box=1:boxcolor=black@0.8[v]")
    subprocess.run(['ffmpeg', '-n', '-hide_banner', '-loglevel', 'warning', '-framerate', '24', '-i',
        str(BASE / 'planned_motion_frames/f_%05d.png'), '-framerate', '24', '-i',
        str(BASE / 'locked_motion_frames/f_%05d.png'), '-filter_complex', filt, '-map', '[v]',
        '-an', '-c:v', 'libx264', '-crf', '20', '-preset', 'fast', '-threads', '4',
        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(video)], check=True)
    probe = json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams',
                                                '-show_format','-of','json',str(video)]))
    v = next(s for s in probe['streams'] if s['codec_type'] == 'video')
    assert (v['width'],v['height'],v['nb_read_frames'],v['avg_frame_rate']) == (1536,432,'84','24/1')
    assert abs(float(v['duration'])-3.5) < .001
    decode = subprocess.run(['ffmpeg','-v','error','-i',str(video),'-f','null','-'],capture_output=True,text=True)
    assert decode.returncode == 0 and not decode.stderr
    assert all(sha(ROOT / p) == h for p,h in fingerprints.items())
    panel = Image.new('RGB',(1536,3*464),'#131923')
    font = ImageFont.truetype(font,22)
    for row,i in enumerate((0,13,60)):
        for col,mode in enumerate(modes):
            with Image.open(BASE / f'{mode}_motion_frames/f_{i:05d}.png') as im:
                panel.paste(im.convert('RGB'),(col*768,row*464))
            d=ImageDraw.Draw(panel)
            d.text((col*768+12,row*464+12),f'{mode} - frame {i} - diagnostic FAIL',font=font,fill='#ffc57d',stroke_width=2,stroke_fill='black')
        d.text((12,row*464+436),'Same anatomy, music and wrist path. Local locking is not trajectory feasibility.',font=font,fill='white')
    picture = BASE / 'contact_priority_comparison.png'; panel.save(picture)
    receipt = dict(schema='contact-priority-video/v1',status='reported',video=str(video.relative_to(ROOT)),
        video_sha256=sha(video),comparison=str(picture.relative_to(ROOT)),comparison_sha256=sha(picture),
        animation_sha256=fingerprints,frame_inventory_sha256=inventory,frames=84,fps=24,duration_seconds=3.5,
        encoded_stream=v,complete_decode_returncode=decode.returncode,silent=True,
        unmodified_solved_frames=True,no_audio_alignment_claim=True,performance_accepted=False)
    with (REF/'video_receipt.json').open('x') as f:
        json.dump(receipt,f,indent=2); f.write('\n')
    print(json.dumps(dict(video=receipt['video'],comparison=receipt['comparison'],encoding_checked=True,performance_accepted=False),indent=2))


if __name__ == '__main__':
    main()
