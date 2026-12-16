"""Actual-mesh check of a static level-wrist bass seed, never a playback splice."""
import copy
import json
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.palm_inward_repair import OUT, BASE
from lab.palm_inward_review import low_camera, render_review, camera
from lab.native_joint_path_trial import publish, sha
from lab.coordinated_free_review import run, PYTHON
from PIL import Image, ImageDraw, ImageFont


def main():
    parent = OUT / 'static_level_bass_v2'
    seed = parent / 'accepted_static.frame.json'
    deadline = time.monotonic() + 1200
    while not seed.exists():
        if (parent / 'INDEPENDENT.json').exists() or time.monotonic() > deadline:
            raise ValueError('No independently clear static seed to review')
        time.sleep(10)
    source = json.loads(BASE.read_text())
    candidate = json.loads((OUT / 'candidate.anim.json').read_text())
    restored = json.loads(seed.read_text())
    display = copy.deepcopy(candidate)
    display.pop('qa', None)
    display['frames'] = [candidate['frames'][66], restored]
    folder = parent / 'actual'
    folder.mkdir()
    path = folder / 'display.anim.json'
    publish(path, display)
    parity = folder / 'PARITY.json'
    run(['/usr/bin/blender', '-b', '--factory-startup', '-t', '2',
         '--python-exit-code', '1', '-P', 'lab/skin_parity.py', '--',
         str(path), str(parity), '--frames', '0,1', '--levels', '2'],
        folder / 'EXPORT.log')
    run([PYTHON, 'lab/skin_parity_check.py', str(parity)], folder / 'PARITY_CHECK.log')
    code = run([PYTHON, 'lab/contact_window_rendered_audit.py', str(folder),
                '--source', str(BASE), '--animation', str(path), '--parity', str(parity),
                '--side', 'L', '--release-source-ownership',
                '--out', str(folder / 'L_ACTUAL.json')], folder / 'L_ACTUAL.log', (0, 2))
    report = json.loads((folder / 'L_ACTUAL.json').read_text())
    if len(report['records']) != 2:
        raise ValueError('Incomplete actual baseline/seed comparison')
    # The source is expected to fail. Only the new seed must satisfy the
    # original bass duty and full same-hand actual skin gate at this pose.
    clear = report['records'][1]['sampled_action_clear']
    for name, animation in (('oblique', low_camera(display)),
                            ('overhead', camera(display, [-.085, -.075, .025], 1.38, 65))):
        cam = folder / (name + '.anim.json')
        publish(cam, animation)
        render_review(cam, folder / name, [0, 1], '760x460')
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 21)
    image = Image.new('RGB', (1520, 1040), '#101923')
    draw = ImageDraw.Draw(image)
    for row, view in enumerate(('oblique', 'overhead')):
        for col in (0, 1):
            image.paste(Image.open(folder / view / f'f_{col:05d}.png').convert('RGB'),
                        (760 * col, 48 + row * 460))
    draw.text((16, 10), 'LEVEL WRIST: native bass pose / contact-restored static seed', font=font, fill='white')
    draw.text((16, 978), 'Original held bass; actual left-hand clear: ' + str(clear) + '. STATIC ONLY.', font=font, fill='#ffbf92')
    draw.text((16, 1010), 'Not joined to performance. Right-hand, body and motion acceptance remain separate.', font=font, fill='#ffbf92')
    image.save(folder / 'MINI_VIZ.png')
    publish(folder / 'RECEIPT.json', dict(status='reported', actual_audit_exit=code,
        actual_seed_sampled_clear=clear, image_sha256=sha(folder / 'MINI_VIZ.png'),
        input_sha256={str(p.relative_to(ROOT)): sha(p) for p in
                      (BASE, OUT / 'candidate.anim.json', seed, path, parity,
                       folder / 'L_ACTUAL.json', Path(__file__))},
        static_only=True, continuous_time_certified=False, performance_accepted=False))
    if not clear:
        raise ValueError('Actual left-hand seed audit rejected the analytical static pose')
    print('ACTUAL_STATIC_LEVEL_BASS_CLEAR; NOT_PLAYING_ACCEPTANCE', flush=True)


if __name__ == '__main__':
    main()
