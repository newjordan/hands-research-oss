"""Matched actual Blender roll comparison; rejected physical rows remain visible."""
import copy
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.palm_inward_repair import BASE, OUT
from lab.free_thumb_review import camera, render
from lab.coordinated_free_review import run, PYTHON
from lab.native_joint_path_trial import publish, sha
from blockout.rig.playing_posture import audit_playing_posture
from PIL import Image, ImageDraw, ImageFont

# Predeclared source-native entry, thumb-onset neighborhood, middle, sustained
# bass and exit; not selected from whichever candidate samples look cleanest.
SITES = (0, 11, 42, 64, 66, 95)


def low_camera(animation):
    import numpy as np
    a = copy.deepcopy(animation)
    centre = np.array([-.085, -.070, .020])
    direction = np.array([.16, -.66, .73])
    eye = centre + 1.85 * direction / np.linalg.norm(direction)
    for f in a['frames']:
        f['cam'] = dict(pos=eye.tolist(), look=centre.tolist(), up=[0,0,1],
                        lens=65, hide_head=True, hide_body=True)
    a['review_camera'] = dict(fixed=True, lens_mm=65, geometry_unchanged=True,
                            purpose='Front-oblique; overhead remains primary roll check')
    return a


def render_review(path, destination, frames, res):
    destination.mkdir(parents=True, exist_ok=True)
    run(['/usr/bin/blender','-b','--factory-startup','-t','2','--python-exit-code','1',
        '-P','blockout/blender_piano.py','--',str(path),str(destination),
        '--frames',','.join(map(str,frames)), '--res',res, '--view','edit',
        '--hide','body', '--quality','draft'], destination/'RENDER.log')


def movie():
    baseline = json.loads(BASE.read_text())
    candidate = json.loads((OUT / 'candidate.anim.json').read_text())
    folder = OUT / 'review'
    folder.mkdir(exist_ok=True)
    inputs = {}
    for kind, animation in (('baseline', baseline), ('candidate', candidate)):
        path = folder / (kind + '.anim.json')
        publish(path, low_camera(animation))
        render_review(path, folder / kind, list(range(96)), '760x460')
        inputs[str(path.relative_to(ROOT))] = sha(path)
        overhead = folder / (kind + '_overhead.anim.json')
        publish(overhead, camera(animation, [-.085, -.075, .025], 1.38, 65))
        render_review(overhead, folder / (kind+'_overhead'), [0,64,95], '760x460')
        inputs[str(overhead.relative_to(ROOT))] = sha(overhead)
    seq = folder / 'sequence'
    seq.mkdir(exist_ok=True)
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 21)
    for index in range(96):
        image = Image.new('RGB', (1520, 556), '#101923')
        d = ImageDraw.Draw(image)
        d.text((16, 8), 'OUTWARD PALM ROLL REPAIR | exact source 280-284s | 24fps | diagnostic only', font=font, fill='white')
        for col, kind in enumerate(('baseline', 'candidate')):
            source = folder / kind / f'f_{index:05d}.png'
            image.paste(Image.open(source).convert('RGB'), (col*760, 48))
            d.text((col*760+16, 518), 'Previous: symmetric +/-8deg' if kind=='baseline' else 'Repair: level to 3deg inward; no outward flip', font=font, fill='#ffbf92')
            inputs[str(source.relative_to(ROOT))] = sha(source)
        image.save(seq / f'f_{index:05d}.png')
    path = folder / 'PALM_ROLL_COMPARISON.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-n', '-framerate', '24',
        '-i', str(seq/'f_%05d.png'), '-c:v', 'libx264', '-threads', '2', '-crf', '19',
        '-pix_fmt', 'yuv420p', '-an', '-movflags', '+faststart', str(path)], check=True)
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames',
        '-show_streams', '-show_format', '-of', 'json', str(path)]))
    v = probe['streams'][0]
    if (v['nb_read_frames'] != '96' or v['avg_frame_rate'] != '24/1'
            or (v['width'],v['height']) != (1520,556)
            or abs(float(probe['format']['duration'])-4.) > .001):
        raise ValueError('Export shape/rate/timing mismatch')
    subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'null', '-'], check=True)
    still = Image.new('RGB', (1520, 1696), '#101923')
    for row, site in enumerate((0,64,95)):
        still.paste(Image.open(seq/f'f_{site:05d}.png'),(0,row*556))
    ImageDraw.Draw(still).text((16, 1670), 'Entry / held-bass / exit. Mesh clipping and score contact remain unaccepted.', font=font, fill='#ffbf92')
    still.save(folder/'MINI_VIZ.png')
    top = Image.new('RGB', (1520, 1456), '#101923')
    for row, site in enumerate((0,64,95)):
        for col, kind in enumerate(('baseline','candidate')):
            source = folder/(kind+'_overhead')/f'f_{site:05d}.png'
            top.paste(Image.open(source).convert('RGB'), (col*760,row*460))
            inputs[str(source.relative_to(ROOT))] = sha(source)
    d = ImageDraw.Draw(top)
    d.text((16,1386), 'Matched overhead: previous / level-to-small-inward repair. Entry / bass / exit.', font=font, fill='white')
    d.text((16,1420), 'Not a clearance/contact certificate. No body crop used to claim arm acceptance.', font=font, fill='#ffbf92')
    top.save(folder/'OVERHEAD.png')
    inputs.update({str(p.relative_to(ROOT)):sha(p) for p in (BASE, OUT/'candidate.anim.json', OUT/'RESULT.json', Path(__file__))})
    publish(folder/'VIDEO_RECEIPT.json', dict(status='reported', video_sha256=sha(path),
        image_sha256=sha(folder/'MINI_VIZ.png'), overhead_sha256=sha(folder/'OVERHEAD.png'), input_sha256=inputs, ffprobe=probe,
        full_decode_errors=0, source_seconds=[280.,284.], audio_included=False,
        baseline_posture=audit_playing_posture(baseline), candidate_posture=audit_playing_posture(candidate),
        geometry_resized=False, post_solve_rotated=False, performance_accepted=False,
        scope='Matched actual rendered 4-second before/after signed-roll diagnostic. NOT contact/whole-performance acceptance.'))
    print('PALM_ROLL_COMPARISON_READY', path, flush=True)


def actual():
    baseline = json.loads(BASE.read_text())
    candidate = json.loads((OUT/'candidate.anim.json').read_text())
    folder = OUT/'actual'
    folder.mkdir(exist_ok=True)
    animation = copy.deepcopy(baseline)
    animation.pop('qa', None)
    animation['frames'] = []
    mapping = []
    for site in SITES:
        for kind, a in (('baseline',baseline), ('candidate',candidate)):
            mapping.append(dict(frame=len(mapping), source_site=site, treatment=kind))
            animation['frames'].append(copy.deepcopy(a['frames'][site]))
    path = folder/'display.anim.json'
    publish(path, animation)
    publish(folder/'DISPLAY_MAP.json',mapping)
    indices = ','.join(str(i) for i in range(len(mapping)))
    parity = folder/'PARITY.json'
    run(['/usr/bin/blender', '-b', '--factory-startup', '-t', '2', '--python-exit-code', '1',
        '-P', 'lab/skin_parity.py', '--', str(path), str(parity), '--frames', indices, '--levels','2'], folder/'EXPORT.log')
    run([PYTHON,'lab/skin_parity_check.py',str(parity)], folder/'PARITY_CHECK.log')
    codes = {}
    for side in ('L','R'):
        codes[side] = run([PYTHON,'lab/contact_window_rendered_audit.py',str(folder),
            '--source',str(BASE),'--animation',str(path),'--parity',str(parity),
            '--side',side,'--release-source-ownership','--out',str(folder/(side+'_ACTUAL.json'))],
            folder/(side+'_ACTUAL.log'), (0,2))
    run([PYTHON,'lab/surface_contact_context.py',str(folder),'--frames',indices,
         '--parity','PARITY.json','--output','CONTEXT.json'],folder/'CONTEXT.log')
    reports={side:json.loads((folder/(side+'_ACTUAL.json')).read_text()) for side in ('L','R')}
    summary={}
    for side,r in reports.items():
        summary[side]={}
        for kind in ('baseline','candidate'):
            rows=[row for row,m in zip(r['records'],mapping) if m['treatment']==kind]
            summary[side][kind]=dict(samples=len(rows), sampled_action_clear=sum(x['sampled_action_clear'] for x in rows),
                maximum_penetration_mm=max(x['instrument']['maximum_penetration_mm'] for x in rows),
                maximum_self_intersections=max(x['self_intersections'] for x in rows))
    paths=[BASE,OUT/'candidate.anim.json',path,parity,folder/'DISPLAY_MAP.json',folder/'CONTEXT.json',
           folder/'L_ACTUAL.json',folder/'R_ACTUAL.json']
    publish(folder/'RECEIPT.json',dict(status='reported', audit_exit_codes=codes,summary=summary,
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},
        performance_accepted=False,continuous_time_certified=False,
        scope='Both-hand actual Blender skin/source duties and interhand samples; selected 6 paired native sites only.'))
    print('PALM_REPAIR_BOTH_HAND_ACTUAL',json.dumps(summary),flush=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase',choices=['movie','actual'],required=True)
    args=p.parse_args()
    deadline=time.monotonic()+3600
    while not (OUT/'RESULT.json').exists():
        if time.monotonic()>deadline:raise SystemExit('No matched solved candidate within timeout')
        time.sleep(10)
    movie() if args.phase=='movie' else actual()
