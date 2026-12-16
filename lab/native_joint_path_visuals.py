"""Photographic context, matched stills and honest measured failure schematics."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from lab.native_joint_path_trial import publish, sha

OUT = ROOT/'artifacts/realism/native_joint_path_20261013'
REFERENCES = ROOT/'lab/references/hand_style_20261012'


def generate():
    inputs = {}
    def load(path):
        inputs[path.relative_to(ROOT).as_posix()] = sha(path)
        return json.loads(path.read_text())
    native = {s: load(OUT/f'{s}_v1/NATIVE_RESULT.json') for s in ('clementi', 'burgmuller')}
    audits = {s: {t: load(OUT/f'{s}_v1/{t}.audit.json') for t in ('source', 'all_joint')}
              for s in native}
    checked = load(REFERENCES/'checked_figures.json')
    photos = {r['key']: r for r in checked['records']}
    for r in photos.values():
        if sha(ROOT/r['crop']) != r['crop_sha256'] or sha(ROOT/r['source_page']) != r['source_sha256']:
            raise ValueError('Handbook photographic provenance changed')
    fig, ax = plt.subplots(2, 3, figsize=(17, 9), facecolor='#f6f4ef')
    for row, index in enumerate((30, 80)):
        for col, (folder, label) in enumerate((('render_R_source_wide', 'SOURCE'), ('render_R_wide', 'ALL-JOINT REPAIR'))):
            path = OUT/'clementi_v1'/folder/f'f_{index:05d}.png'
            inputs[path.relative_to(ROOT).as_posix()] = sha(path)
            ax[row, col].imshow(Image.open(path))
            ax[row, col].set_title(f'{label} | native frame {index}', fontsize=12, weight='bold')
        key = 'right_hand_Fig1_print2_pdf14' if row == 0 else 'scale_Fig14_15_print18_pdf30'
        record = photos[key]
        path = ROOT/record['crop']
        inputs[path.relative_to(ROOT).as_posix()] = sha(path)
        inputs[record['source_page']] = sha(ROOT/record['source_page'])
        image = Image.open(path)
        if row == 1:
            # Preserve full checked crop above; display only photos and captions
            # with declared derivative boxes, not an unreadable paragraph.
            boxes = [[.12, .025, .85, .43], [.13, .60, .86, 1.]]
            crops = [image.crop(tuple(round(v*n) for v, n in zip(b, [image.width, image.height]*2))) for b in boxes]
            width = max(p.width for p in crops)
            combined = Image.new('RGB', (width, sum(p.height for p in crops)+20), '#f6f4ef')
            y = 0
            for crop in crops:
                combined.paste(crop, ((width-crop.width)//2, y)); y += crop.height+20
            derivative = OUT/'bree_Fig14_15_photos_only_v2.png'
            if derivative.exists():
                raise FileExistsError(derivative)
            combined.save(derivative)
            image = combined
        ax[row, 2].imshow(image)
        ax[row, 2].set_title('Brée 1905 | '+record['label'].split(' • ')[0], fontsize=12, weight='bold')
    for a in ax.flat:
        a.axis('off')
    fig.suptitle('Smaller native joint jerk does not restore piano contact', fontsize=21, weight='bold')
    fig.text(.04, .025, 'Same scene, fixed camera, normal .7284 anatomy, key states and ownership. Static pictures cannot show joint jerk: see the measurement panel.\nBrée, The Groundwork of the Leschetizky Method (G. Schirmer, 1905), pp.2 and18: qualitative posture/transport only.\nBoth treatments fail surface/action checks. Historical photographs are not target joint angles, dimensions, or clinical comfort validation.', fontsize=10)
    fig.tight_layout(rect=(0, .09, 1, .95))
    panel = OUT/'native_joint_reference_panel_v2.png'
    fig.savefig(panel, dpi=140); plt.close(fig)

    fig, axes = plt.subplots(2, 2, figsize=(13, 9), facecolor='#f6f4ef')
    colors = ['#788394', '#a28e74', '#297f98']
    names = ['Source', 'Assigned-finger locked', 'All-joint repair']
    for ax, metric, title in ((axes[0, 0], 'rms_over_channels_and_time', 'All40 native joint jerk RMS (rad/s³)'),
                             (axes[0, 1], 'maximum_absolute', 'Native joint jerk peak (rad/s³)')):
        x = np.arange(2)
        for treatment, color, offset in zip(['source', 'active_locked', 'all_joint'], colors, [-.24, 0., .24]):
            values = [r['source_metrics']['jerk_rad_s3'][metric] if treatment == 'source' else
                      r['treatments'][treatment]['native_metrics']['jerk_rad_s3'][metric] for r in native.values()]
            bars = ax.bar(x+offset, values, .23, color=color, label=names[['source', 'active_locked', 'all_joint'].index(treatment)])
            ax.bar_label(bars, fmt='%.0f', fontsize=9, padding=3)
        ax.set_xticks(x, ['Clementi (development)', 'Burgmüller (unseen draw)'])
        ax.set_title(title); ax.set_ylim(0, ax.get_ylim()[1]*1.16)
    axes[0, 0].legend(fontsize=8)
    for k, color, offset in zip(['source', 'all_joint'], (colors[0], colors[2]), (-.16, .16)):
        vals = [audits[s][k]['summary']['maximum_instrument_penetration_mm'] for s in native]
        bars = axes[1, 0].bar(np.arange(2)+offset, vals, .30, color=color, label=k)
        axes[1, 0].bar_label(bars, fmt='%.3f', padding=3)
    axes[1, 0].set_xticks(np.arange(2), ['Clementi', 'Burgmüller'])
    axes[1, 0].set_title('24 declared hand/site samples: max piano penetration (mm)')
    axes[1, 0].set_ylim(0, 7.4)
    axes[1, 1].axis('off')
    axes[1, 1].text(.02, .94,
        'CONTACT GATE: FAIL — NO RIG PROMOTION\n\n'
        'Clementi: holds 0/13; releases 7/11 → 6/11\n'
        'Burgmüller: holds 0/44; releases 0/1 → 0/1\n'
        'Geometry-clear samples: 0/24, both treatments\n\n'
        'Actual Blender witnesses: 0/4 geometry-clear,\n'
        'holds 0/2, release 1/2 (candidate)\n\n'
        'Native finite differences ≠ C2 certification.\n'
        'Joint jerk ≠ clinical comfort.\n'
        '24 samples ≠ a whole-path collision certificate.', va='top', fontsize=12)
    fig.suptitle('Fixed ±6° budget; matched native clock; no easier song redraw', fontsize=17, weight='bold')
    fig.tight_layout(rect=(0, 0, 1, .94))
    measurements = OUT/'native_joint_measurements_v2.png'
    fig.savefig(measurements, dpi=150); plt.close(fig)

    source = load(ROOT/native['clementi']['protocol']['source'])
    candidate = load(OUT/'clementi_v1/all_joint.anim.json')
    cert = load(OUT/'clementi_v1/ENDPOINT_CERTIFICATE_v2.json')
    q = np.array([f['hands']['R']['angles']['finger3-1']['abd'] for f in source['frames']])
    c = np.array([f['hands']['R']['angles']['finger3-1']['abd'] for f in candidate['frames']])
    t = np.array([f['t'] for f in source['frames']])
    fig, axes = plt.subplots(2, 1, figsize=(12, 8), facecolor='#f6f4ef', gridspec_kw={'height_ratios': [1.2, 1.]})
    axes[0].plot(np.arange(76, 84), np.rad2deg(q[76:]), '-o', color=colors[0], label='Source')
    axes[0].plot(np.arange(76, 84), np.rad2deg(c[76:]), '-o', color=colors[2], label='Candidate')
    axes[0].axvspan(80.8, 83.2, color='#cfb78c', alpha=.3, label='Exact last3 frame pins')
    axes[0].set(xlabel='Native frame (24 fps)', ylabel='Right-middle MCP abduction (degrees)',
        title='Assigned/ledger-held finger: an idle-only offset cannot repair this span')
    axes[0].legend(fontsize=9); axes[0].grid(alpha=.2)
    axes[1].axis('off')
    w = cert['witnesses'][1]
    axes[1].text(.02, .95,
        'ALGEBRAIC ENDPOINT LIMIT (discrete native path only)\n\n'
        'D³q[80:83] = −q₈₀ + 3q₈₁ − 3q₈₂ + q₈₃.  Frames 81–83 are exactly pinned.\n'
        f'With q₈₀ allowed only ±6°, |D³q|/dt³ ≥ {w["lower_bound_native_derivative"]:,.2f} rad/s³.\n'
        'The candidate attains this bound. Keeping frames 81–83 also fixes peak acceleration at 576 rad/s².\n\n'
        'NEXT SOLVE: a longer physical duty window + skin/key contact constraints during optimization.\n'
        'Preserve original note timing and ownership, unless separately revised with an explicit score audit.\n'
        'Use handbook photos for rounded support/anticipatory transport, not arbitrary enlarged hand reach.',
        va='top', fontsize=12)
    fig.suptitle('Why larger smoothing weights cannot fix the preserved exit', fontsize=18, weight='bold')
    fig.tight_layout(rect=(0, 0, 1, .94))
    schematic = OUT/'native_joint_endpoint_schematic_v2.png'
    fig.savefig(schematic, dpi=150); plt.close(fig)
    manifest = dict(schema='native-joint-visual-provenance/v1', status='reported',
        source_inputs=inputs, outputs={p.relative_to(ROOT).as_posix(): sha(p) for p in
            (panel, measurements, schematic, derivative)}, code_sha256=sha(Path(__file__)),
        handbook_display_derivative=dict(source_crop=photos['scale_Fig14_15_print18_pdf30']['crop'],
            normalized_photo_caption_boxes=boxes, no_pixel_geometry_warp=True),
        photos_qualitative_only=True, camera_matched=True, comfort_validated=False,
        performance_accepted=False, rig_promoted=False)
    publish(OUT/'VISUALS_v2.json', manifest)
    return manifest


if __name__ == '__main__':
    generate()
