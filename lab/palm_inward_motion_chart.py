"""Native clock palm-roll and skin-motion diagnostics for both hands.

Discrete 24Hz measurements, not continuous bounds or an elegance certificate.
Both versions use original four seconds and identical material vertex IDs.
"""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.palm_inward_repair import OUT, BASE
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from blockout.rig.skeleton import Skeleton
from blockout.skin import Skin
from lab.native_joint_path_trial import publish, sha


def derivatives(vertices, times):
    points = np.asarray(vertices) * 1000.
    grid = np.asarray(times)
    result = {}
    for name in ('speed', 'acceleration', 'jerk'):
        points = np.diff(points, axis=0) / np.diff(grid)[:,None,None]
        grid = (grid[:-1]+grid[1:])*.5
        result[name] = dict(rms=float(np.sqrt(np.mean(points**2))),
                           maximum_vertex_norm=float(np.linalg.norm(points,axis=-1).max()))
    return result


def main():
    paths = dict(previous=BASE, repair=OUT/'candidate.anim.json')
    animations = {k:json.loads(p.read_text()) for k,p in paths.items()}
    a,b = animations.values()
    times = np.array([f['t'] for f in a['frames']])
    if not np.array_equal(times, [f['t'] for f in b['frames']]):
        raise ValueError('Native clocks differ')
    if any(s['hand_scale'] != .7284 for s in animations.values()):
        raise ValueError('Normal scale changed')
    data, rolls = {}, {}
    for side in ('L','R'):
        sk = Skeleton(side,scale=.7284)
        skin = Skin(side,scale=.7284)
        inv = np.linalg.inv(sk.R0['wrist'])
        data[side], rolls[side] = {}, {}
        for kind, animation in animations.items():
            hands = [f['hands'][side] for f in animation['frames']]
            roll = []
            for h in hands:
                ac,fw,up = [np.asarray(h['root']['rot'])@inv@axis for axis in sk.rest_frame]
                roll.append(float(np.degrees(np.arctan2(ac[2],up[2]))))
            vertices = [skin.from_frame(h) for h in hands]
            rolls[side][kind] = roll
            data[side][kind] = dict(roll_deg=roll, maximum_outward_deg=max(0.,max(roll)),
                maximum_abs_roll_deg=max(abs(x) for x in roll),
                outward_frames=sum(x>1e-3 for x in roll),
                native_skin_mm=derivatives(vertices,times),
                native_root_mm=derivatives(np.array([h['root']['pos'] for h in hands])[:,None,:],times))
    folder = OUT/'motion';folder.mkdir()
    image = Image.new('RGB',(1200,660),'#101923')
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',22)
    draw.text((25,15),'MEASURED FK ROLL | positive = outward palm tilt on either hand',font=font,fill='white')
    for row,side in enumerate(('L','R')):
        x0,x1,y0,y1 = 75,1140,75+row*245,275+row*245
        draw.text((25,y0+65),side,font=font,fill='white')
        for tick in (-3,0,4,8):
            y=y1-(tick+4)/14*(y1-y0)
            draw.line((x0,y,x1,y),fill='#657080' if tick==0 else '#243441')
            draw.text((x0-38,y-12),str(tick),font=font,fill='#aec7db')
        for kind,color in (('previous','#ffbf92'),('repair','#75dca7')):
            points=[(x0+(t-times[0])/(times[-1]-times[0])*(x1-x0),y1-(r+4)/14*(y1-y0))
                    for t,r in zip(times,rolls[side][kind])]
            draw.line(points,fill=color,width=3)
    draw.text((75,565),'Previous +8deg outward limit (orange) / level-to-inward repair (green)',font=font,fill='white')
    draw.text((75,600),'Native 24Hz only. Smoothness, contact, arm/body and clipping remain separate.',font=font,fill='#ffbf92')
    image.save(folder/'ROLL.png')
    publish(folder/'MOTION.json',dict(schema='palm-inward-native-motion/v1',status='reported',
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in [*paths.values(),Path(__file__)]},
        records=data,frame_times=times.tolist(),grid_hz=24.,image_sha256=sha(folder/'ROLL.png'),
        scope='Both-hand matched material and wrist native finite differences only; no continuous derivative or contact/naturalness proof.',
        performance_accepted=False))
    print('BOTH_HAND_NATIVE_ROLL_CHART_REPORTED',flush=True)


if __name__=='__main__':main()
