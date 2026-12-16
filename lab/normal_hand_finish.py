"""Seal completed normal-size diagnostic evidence without accepting a rig."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PIL import Image, ImageDraw, ImageFont
from blockout.contact import key_depth, on_key


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    directory = ROOT / 'artifacts/realism/normal_hand_20261013'
    motion_path = ROOT / 'lab/realism_results/normal_hand_20261013.motion.json'
    motion = json.loads(motion_path.read_text())
    modes = ('planned', 'fixed_carry')
    frames = motion['selected_surface_frames']
    animations, records = {}, {}
    for mode in modes:
        record = motion['records'][mode]
        path = ROOT / record['animation']
        if sha(path) != record['animation_sha256']:
            raise ValueError('Animation changed after motion audit')
        animations[mode] = json.loads(path.read_text())
        audits = {}
        for suffix in ('skin', 'parity', 'actual_mesh'):
            audit_path = directory / f'{mode}.{suffix}.json'
            audit = json.loads(audit_path.read_text())
            if [r['frame'] for r in audit['records']] != frames:
                raise ValueError('Audited frame identity changed')
            if suffix == 'skin' and audit['source_sha256'] != sha(path):
                raise ValueError('Skin audit source mismatch')
            if suffix == 'parity' and not (audit['passed'] and audit['validation'] == 'complete'):
                raise ValueError('Production mesh parity is incomplete')
            if suffix == 'actual_mesh' and audit.get('status') != 'complete':
                raise ValueError('Mesh measurement incomplete')
            audits[suffix] = dict(path=str(audit_path.relative_to(ROOT)), sha256=sha(audit_path), result=audit)
        records[mode] = dict(animation=record['animation'], animation_sha256=sha(path), audits=audits)
    notes = json.loads((ROOT / motion['records']['planned']['notes']).read_text())
    witnesses = []
    for change in motion['original_hold_changes']:
        if change['delta'] >= 0:
            continue
        on, off, pitch, *_ = notes[change['note']]
        for i, (p, c) in enumerate(zip(animations['planned']['frames'], animations['fixed_carry']['frames'])):
            t = animations['planned']['start'] + p['t']
            if not (on + .04 <= t < off - .02 and p['keys'].get(str(pitch), 0.) >= .5
                    and c['keys'].get(str(pitch), 0.) < .5):
                continue
            example = dict(note=change['note'], pitch=pitch, frame=i, score_time=t, modes={})
            for mode, frame in (('planned', p), ('fixed_carry', c)):
                keys = {k['pitch']: k for k in animations[mode]['keyboard']}
                k = keys[pitch]
                digits = []
                for side, hand in frame['hands'].items():
                    for f, assigned in enumerate(hand['assigned_keys']):
                        if assigned != pitch:
                            continue
                        pad = hand['pads'][f]
                        digits.append(dict(hand=side, digit=f + 1, pad=pad,
                            on_finite_exposed_top=on_key(pitch, pad, keys),
                            independently_computed_key_depth=key_depth(pitch, pad, keys, .010),
                            lateral_margin_mm=(k['w']/2 - k.get('gap', 0.) - abs(pad[0]-k['x'])) * 1000))
                example['modes'][mode] = dict(saved_depth=frame['keys'].get(str(pitch), 0.), assigned_digits=digits)
            witnesses.append(example)
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 23)
    panel = Image.new('RGB', (1920, 1190), '#171b20')
    draw = ImageDraw.Draw(panel)
    images = []
    for row, index in enumerate(frames):
        for col, mode in enumerate(modes):
            image_path = directory / f'{mode}_frames/f_{index:05d}.png'
            with Image.open(image_path) as image:
                if image.size != (960, 528):
                    raise ValueError('Matched image dimensions changed')
                panel.paste(image.convert('RGB'), (col*960, row*576+44))
            draw.text((col*960+16, row*576+10), f'{mode} | normal scale .7284 | frame {index}', fill='white', font=font)
            images.append(dict(path=str(image_path.relative_to(ROOT)), sha256=sha(image_path)))
    draw.text((16, 1160), 'Diagnostic only: BOTH FAIL held-note support and actual skin clearance.', fill='#ffc57d', font=font)
    panel_path = directory / 'normal_size_comparison.png'
    panel.save(panel_path)
    summary = dict(schema='normal-size-evidence-seal/v1', status='reported',
        motion_report=str(motion_path.relative_to(ROOT)), motion_sha256=sha(motion_path),
        records=records, lost_support_witnesses=witnesses, images=images,
        comparison_image=str(panel_path.relative_to(ROOT)), comparison_image_sha256=sha(panel_path),
        performance_accepted=False, carry_promoted=False,
        conclusion='Normal-size geometry corrected. Carry reduces sampled travel with identical wrists, but loses original held support and actual skin intersects keys and itself. Keep carry opt-in.')
    output = ROOT / 'lab/realism_results/normal_hand_20261013.sealed.json'
    with output.open('x') as stream:
        stream.write(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(dict(status=summary['status'], comparison=summary['comparison_image'],
                         witnesses=len(witnesses), performance_accepted=False), indent=2))


if __name__ == '__main__':
    main()