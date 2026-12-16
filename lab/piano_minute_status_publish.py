"""Publish a new rough minute only after independent audit and export receipts.

This updates the operator-requested status page, never promotes a rig. The old
movie remains archived; no contact numbers are carried from it into this one.
"""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT.parent / 'results/band_site/web'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    folder = args.directory.resolve()
    load = lambda name: json.loads((folder / name).read_text())
    ready = load('RECEIPT.json')
    timestamps = load('PIANO_ROUGH_60S_TIMESTAMPED.TIMESTAMPS.json')
    audit = load('CONTACT_AUDIT.json')
    solve = load('SOLVE.json')
    movie = folder / 'PIANO_ROUGH_60S_TIMESTAMPED.mp4'
    assert ready['status'] == 'rough_render_export_verified'
    assert timestamps['status'] == 'timestamp_export_verified'
    assert ready['full_decode_errors'] == timestamps['full_decode_errors'] == 0
    assert ready['duration_seconds'] == 60 and ready['fps'] == 24 and ready['frames'] == 1440
    assert ready['video_sha256'] == timestamps['input_sha256'] == sha(folder / 'PIANO_ROUGH_60S.mp4')
    assert timestamps['output_sha256'] == sha(movie)
    assert audit['animation_sha256'] == solve['animation_sha256'] == sha(folder / 'performance.anim.json')
    assert audit['notes_sha256'] == sha(folder / 'notes.json')
    assert ready['playback_speed'] == 1 and ready['loops'] == ready['archive_video_frames'] == 0
    assert ready['source_audio_start'] == timestamps['source_start_seconds'] == 260.
    assert ready['native_hand_scale'] == .7284 and ready['hand_model_id'] == 'short-fingers-v1'
    assert all(not report['performance_accepted'] for report in (ready, timestamps, audit, solve))
    for name, digest in ready['input_sha256'].items():
        assert sha(ROOT / name) == digest, name
    media_name = 'piano_rough_60s_20261015_strict_timestamped.mp4'
    media = SITE / 'media'
    shutil.copyfile(movie, media / media_name)
    assert sha(media / media_name) == timestamps['output_sha256']
    artifacts = {'CONTACT_AUDIT.json': 'piano_rough_60s_20261015_strict_contacts.json',
                 'SOLVE.json': 'piano_rough_60s_20261015_strict_solve.json',
                 'RECEIPT.json': 'piano_rough_60s_20261015_strict_receipt.json',
                 'PIANO_ROUGH_60S_TIMESTAMPED.TIMESTAMPS.json':
                     'piano_rough_60s_20261015_strict_timestamps.json'}
    for src, dst in artifacts.items():
        shutil.copyfile(folder / src, media / dst)
    notes, holds = audit['notes'], audit['overlapping_score_holds']
    hit, count = notes['onset_physical_contact'], notes['count']
    valid, total = holds['contact_frames'], holds['score_hold_frames']
    onset_text = f'{hit}/{count} ({100*hit/count:.1f}%)' if count else '0/0 (no scored onsets)'
    hold_text = f'{valid}/{total} ({100*valid/total:.1f}%)' if total else '0/0 (no scored holds)'
    path = SITE / 'manifest.json'
    previous = path.read_bytes()
    history = SITE / 'manifest_history' / f'before_strict_minute_{hashlib.sha256(previous).hexdigest()[:16]}.json'
    if not history.exists():
        history.write_bytes(previous)
    manifest = json.loads(previous)
    section = next(s for s in manifest['sections'] if s['id'] == 'piano-status-rough-60s')
    section['intro'] = ("Fresh source-faithful 60-second rough, not accepted playing. "
        f"Physical onsets: {onset_text}; all original overlapping hold contact: {hold_text}. "
        "Misses, clipping, finger posture and continuity are still unresolved. "
        "The phase-timing experiment is not included in this movie.")
    video = next(it for it in section['items'] if it['kind'] == 'video')
    video.update(src='media/' + media_name,
        title="Knight's Suite — fresh strict-source 60 s rough, score 260–320 s, original audio",
        note=(f'One continuous .7284 native short-hand solve with physical warmup, 24 fps, 1,440 visible frames. '
              f'<b class="bad">Not accepted playing.</b> Independent pad-geometry audit: '
              f'<b>{onset_text} physical onsets</b> and <b>{hold_text} original hold contact</b>. '
              f'Native penetration count {solve["native_qa"]["penetrating_over_1mm"]} finger-frames, '
              f'worst {solve["native_qa"]["max_penetration_mm"]} mm. Source timing, audio and anatomy were not resized or edited. '
              'No loop, slow motion or static-pose splice. CLIP/SCORE clocks and zero-based frames are burned in. '
              '<a href="media/piano_rough_60s_20261015_strict_contacts.json">New animation contact audit</a> · '
              '<a href="media/piano_rough_60s_20261015_strict_receipt.json">Verified export receipt</a>. '
              'Export verified does not mean physical performance or naturalness accepted. '
              '<a href="media/piano_rough_60s_20261014_v1_timestamped.mp4">Prior baseline archive</a> '
              '(106/234 onsets, 1355/5435 scored-onset hold frames; not this movie\'s statistics).'))
    manifest['updated'] = '15 Oct — fresh strict-source rough minute exported; independent contact audit; phase idea measured but not promoted'
    path.write_text(json.dumps(manifest, indent=2) + '\n')
    subprocess.run([sys.executable, str(ROOT.parent / 'mv_tools/band_site.py'), str(SITE)], check=True)
    result = dict(status='rough_status_published', movie_sha256=sha(movie),
        media='media/' + media_name, audit_sha256=sha(folder / 'CONTACT_AUDIT.json'),
        physical_onsets=[hit, count], original_hold_contacts=[valid, total],
        export_verified=True, visual_approval=False, performance_accepted=False,
        rig_promoted=False)
    (folder / 'SITE_PUBLISH.json').write_text(json.dumps(result, indent=2) + '\n')
    print('ROUGH_STATUS_PUBLISHED_NOT_ACCEPTED', json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
