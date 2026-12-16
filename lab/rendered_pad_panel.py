"""Static matched diagnostics and handbook photograph; deliberately not motion evidence."""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
REF = ROOT / 'lab/references/rendered_pad_20261013'
ART = ROOT / 'artifacts/realism/rendered_pad_20261013/mozart_challenge6'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font = ImageFont.truetype(font_path, 27)
    small = ImageFont.truetype(font_path, 22)
    sources = [ART / 'proxy_stills/f_00042.png', ART / 'rendered_stills/f_00042.png']
    photo = ROOT / 'lab/references/hand_style_20261012/checked_crops/raised_Fig5_6_print7_pdf19_caption_checked.png'
    for mode in ('proxy', 'rendered'):
        log = (REF / f'mozart_{mode}_still.log').read_text()
        if 'done 1 frames' not in log:
            raise ValueError('Completed single-frame production render required')
    panel = Image.new('RGB', (2048, 1120), '#141a22')
    draw = ImageDraw.Draw(panel)
    draw.text((18, 14), 'Normal-size rig | Mozart K331, 42.75 s | STATIC counterfactuals, not a trajectory', font=font, fill='white')
    for i, (source, label) in enumerate(zip(sources, ('Proxy target + 20-iteration solve', 'Rendered-skin target + 20-iteration solve'))):
        with Image.open(source) as image:
            image.load()
            if image.size != (1024, 576):
                raise ValueError('Unexpected production image dimensions')
            panel.paste(image.convert('RGB'), (i * 1024, 96))
        draw.text((18 + i * 1024, 59), label, font=font, fill='white')
    with Image.open(photo) as image:
        image.load()
        image = image.convert('RGB')
        image.thumbnail((760, 340))
        panel.paste(image, (18, 698))
    notes = [
        'Reference: Bree / Leschetizky (1905), Figs. 5-6, printed p. 7.',
        'Genuine posed photographs; shadows obscure exact contact.',
        'Held/free digits have different curvature; thumb uses its side.',
        'Do not treat this historical pose as a universal joint-angle limit.',
        '',
        'Both rig variants FAIL original held support and skin clearance.',
        'The held right index, pitch 80, is unsupported in BOTH.',
        'Rendered target is a measurement/solver experiment, not promotion.'
    ]
    for j, line in enumerate(notes):
        draw.text((800, 715 + j * 36), line, font=small, fill='#ffc57d' if j >= 5 else '#d8e3ef')
    draw.text((18, 1070), 'No hand resizing, score edits, or fingering changes. No comfort / continuous-time clearance claim.', font=font, fill='#ffc57d')
    target = ART / 'rendered_pad_static_comparison.png'
    if target.exists():
        raise ValueError('Do not replace a published panel')
    panel.save(target)
    value = dict(schema='rendered-pad-static-panel/v1', status='reported',
                 panel=str(target.relative_to(ROOT)), panel_sha256=sha(target),
                 sources={str(p.relative_to(ROOT)): sha(p) for p in sources + [photo]},
                 performance_accepted=False, motion_evidence=False)
    with (REF / 'panel_receipt.json').open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')
    print(json.dumps(value, indent=2))


if __name__ == '__main__':
    main()
