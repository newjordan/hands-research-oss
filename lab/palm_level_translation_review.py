"""Actual Blender/context review of the locked-level translation seed family.

No static seed is inserted into playback. Source-neighbour bounded seeds still
need a jointly feasible temporal path and external entry/exit checks.
"""
import copy
import json
import sys
import time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.palm_level_translation_trial import OUT, LEVEL, BASE
from lab.palm_inward_review import low_camera, render_review, camera
from lab.coordinated_free_review import run, PYTHON
from lab.native_joint_path_trial import publish, sha
from blockout.rig.playing_posture import audit_playing_posture
from PIL import Image, ImageDraw, ImageFont


def main():
    deadline = time.monotonic()+1800
    result_path = OUT/'RESULT.json'
    while not result_path.exists():
        if time.monotonic()>deadline:
            raise ValueError('Locked-level translation trial did not complete')
        time.sleep(10)
    rows = json.loads(result_path.read_text())['rows']
    sites = [r['site'] for r in rows if r['independent_static_clear']]
    folder = OUT/'actual'
    folder.mkdir(exist_ok=False)
    if not sites:
        publish(folder/'RECEIPT.json', dict(status='inconclusive',
            reason='No independently clear translation seed to review',
            result_sha256=sha(result_path), static_only=True, performance_accepted=False))
        print('NO_CLEAR_TRANSLATION_SEEDS; NO_RENDER_OR_PLAYING_CLAIM', flush=True)
        return
    candidate = json.loads((LEVEL/'candidate.anim.json').read_text())
    display = copy.deepcopy(candidate)
    display.pop('qa', None)
    display['frames'] = []
    mapping = []
    seedpaths = []
    for site in sites:
        seedpath = OUT/f'site{site}.frame.json'
        seedpaths.append(seedpath)
        for treatment, frame in (('source-level', candidate['frames'][site]),
                                  ('translation-static', json.loads(seedpath.read_text()))):
            mapping.append(dict(frame=len(mapping), source_site=site, treatment=treatment))
            display['frames'].append(copy.deepcopy(frame))
    path, parity = folder/'display.anim.json', folder/'PARITY.json'
    publish(path, display)
    publish(folder/'DISPLAY_MAP.json', mapping)
    indices = ','.join(map(str,range(len(mapping))))
    run(['/usr/bin/blender', '-b', '--factory-startup', '-t', '2', '--python-exit-code','1',
        '-P', 'lab/skin_parity.py', '--', str(path), str(parity), '--frames', indices, '--levels','2'],
        folder/'EXPORT.log')
    run([PYTHON, 'lab/skin_parity_check.py', str(parity)], folder/'PARITY_CHECK.log')
    codes = {}
    reports = {}
    for side in ('L','R'):
        codes[side] = run([PYTHON, 'lab/contact_window_rendered_audit.py', str(folder),
            '--source',str(BASE), '--animation',str(path), '--parity',str(parity),
            '--side',side, '--release-source-ownership', '--out',str(folder/(side+'_ACTUAL.json'))],
            folder/(side+'_ACTUAL.log'), (0,2))
        reports[side] = json.loads((folder/(side+'_ACTUAL.json')).read_text())
    run([PYTHON,'lab/surface_contact_context.py',str(folder),'--frames',indices,
        '--parity','PARITY.json','--output','CONTEXT.json'], folder/'CONTEXT.log')
    summary = {}
    for side, report in reports.items():
        summary[side] = {}
        for treatment in ('source-level', 'translation-static'):
            records = [r for r,m in zip(report['records'],mapping) if m['treatment']==treatment]
            summary[side][treatment] = dict(samples=len(records),
                sampled_action_clear=sum(r['sampled_action_clear'] for r in records),
                maximum_penetration_mm=max(r['instrument']['maximum_penetration_mm'] for r in records),
                maximum_self_intersections=max(r['self_intersections'] for r in records))
    # This is deliberately a static contact sheet, NOT a slowed/looped movie.
    viewpaths = []
    for name, a in (('oblique',low_camera(display)),
                    ('overhead',camera(display,[-.085,-.075,.025],1.38,65))):
        view = folder/(name+'.anim.json')
        viewpaths.append(view)
        publish(view,a)
        render_review(view,folder/name,list(range(len(mapping))),'760x460')
    font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',21)
    images = []
    for row,site in enumerate(sites):
        image = Image.new('RGB',(1520,1040),'#101923')
        d = ImageDraw.Draw(image)
        d.text((16,10),f'LEVEL PALM | native {site} | unchanged / bounded translation static seed',font=font,fill='white')
        for v,view in enumerate(('oblique','overhead')):
            for col in (0,1):
                image.paste(Image.open(folder/view/f'f_{2*row+col:05d}.png').convert('RGB'),(760*col,48+460*v))
        d.text((16,980),'Rotation locked, original bass retained. STATIC ONLY; motion and other hand unaccepted.',font=font,fill='#ffbf92')
        ipath = folder/f'SITE{site}.png'
        image.save(ipath)
        images.append(ipath)
    paths = [BASE,LEVEL/'candidate.anim.json',result_path,Path(__file__),path,parity,
        folder/'CONTEXT.json',folder/'DISPLAY_MAP.json',folder/'L_ACTUAL.json',folder/'R_ACTUAL.json',
        *seedpaths,*viewpaths]
    publish(folder/'RECEIPT.json',dict(status='reported',audit_exit_codes=codes,summary=summary,
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},
        image_sha256={str(p.relative_to(ROOT)):sha(p) for p in images},
        posture=audit_playing_posture(display),static_only=True,
        continuous_time_certified=False,performance_accepted=False,
        scope='Actual Blender held duty/geometry on both hands and both/mixed-diagonal surface context, selected static translation seeds only.'))
    print('ACTUAL_LOCKED_LEVEL_TRANSLATION_REPORTED',json.dumps(summary),flush=True)


if __name__=='__main__':
    main()
