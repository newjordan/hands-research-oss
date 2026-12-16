"""Fail-closed evidence review, not a motion solver or independent recertification.

Local continuous subgrades, minute baseline failures and movie export quality
are deliberately separate. No scalar average can hide a failed safety gate.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ART = Path('artifacts/realism')
MINUTE = ART / 'piano_rough_60s_20261015_strict'
SUMMARY = ART / 'piano_centered_summary_20261016_iteration43_v1.json'
REQUIRED_MARGINS = {'wrist_speed', 'wrist_acceleration'} | {
    f'bed:bone{b}:u{u}' for b in range(3) for u in ('0.2', '0.5', '0.8', '1')}
FULL_GATES = ('joint_kinematics', 'exact_joins_and_splices',
              'moving_key_contact_and_permission', 'whole_hand_geometry',
              'source_note_holds', 'force_and_sound', 'grace_and_jerk')


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def finite_number(value):
    return type(value) in (int, float) and math.isfinite(value)


def check_partition(cells):
    """Check exact binary64 endpoints, not a rounded sum of cell widths."""
    require(bool(cells), 'Empty cover')
    cursor = Fraction(0)
    for cell in cells:
        a, b = cell['start'], cell['end']
        require(finite_number(a) and finite_number(b), 'Nonfinite endpoint')
        a, b = Fraction(a), Fraction(b)
        require(a == cursor and a < b <= 1, 'Gap, overlap or inverted cell')
        require(cell['status'] == 'certified', 'Noncertified cell')
        margins = cell['lower_margins']
        require(set(margins) == REQUIRED_MARGINS, 'Missing or extra margins')
        require(all(finite_number(x) and x >= 0 for x in margins.values()),
                'Invalid certified lower margin')
        cursor = b
    require(cursor == 1, 'Incomplete cover')
    return str(cursor)


def compare_bindings(bindings, root=ROOT):
    result = {'checked': 0, 'matching': 0, 'drift': [], 'missing': []}
    for name, digest in bindings.items():
        p = Path(name)
        p = p if p.is_absolute() else root / p
        result['checked'] += 1
        if not p.is_file():
            result['missing'].append(name)
        elif sha(p) != digest:
            result['drift'].append(name)
        else:
            result['matching'] += 1
    return result


def baseline_grade(audit):
    """Do not mix onset-only, overlapping-hold and controller-firm scopes."""
    notes, holds, sep = audit['notes'], audit['overlapping_score_holds'], audit['separation']
    pairs = ((notes['onset_physical_contact'], notes['count']),
             (notes['hold_contact_frames'], notes['hold_note_frames']),
             (holds['contact_frames'], holds['score_hold_frames']))
    for hit, total in pairs:
        require(type(hit) is int and type(total) is int and 0 <= hit <= total and total > 0,
                'Invalid contact count')
    misses = notes['count'] - notes['onset_physical_contact']
    missing_holds = holds['score_hold_frames'] - holds['contact_frames']
    self_overlap = sep['self_hand_frames']['overlap_over_3mm']
    inter_overlap = sep['interhand_frames']['overlap_over_3mm']
    bad = misses or missing_holds or self_overlap or inter_overlap
    return dict(status='witnessed_violation' if bad else 'unresolved',
                physical_onsets=[notes['onset_physical_contact'], notes['count']],
                onset_misses=misses,
                onset_started_note_holds=[notes['hold_contact_frames'], notes['hold_note_frames']],
                all_overlapping_source_holds=[holds['contact_frames'], holds['score_hold_frames']],
                missing_source_hold_note_frames=missing_holds,
                incompatible_same_finger_hold_frames=holds['frames_with_incompatible_same_finger_holds'],
                self_overlap_hand_frames=self_overlap, interhand_overlap_frames=inter_overlap,
                scope='saved sampled pad/capsule audit, not exact mesh or continuous proof',
                performance_accepted=False)


def full_grade(gates):
    """Research conjunction only: missing/unknown is not certified; veto wins."""
    for value in gates.values():
        require(value in ('certified', 'unresolved', 'witnessed_violation'), 'Invalid gate')
    values = [gates.get(name, 'unresolved') for name in FULL_GATES]
    if 'witnessed_violation' in values:
        return 'witnessed_violation'
    return 'certified' if all(v == 'certified' for v in values) else 'unresolved'


def inspect_video(path):
    """Distinct media gate; it cannot promote physical performance."""
    raw = subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames',
        '-show_streams', '-show_format', '-of', 'json', str(path)])
    probe = json.loads(raw)
    video = [s for s in probe['streams'] if s['codec_type'] == 'video']
    audio = [s for s in probe['streams'] if s['codec_type'] == 'audio']
    require(len(video) == len(audio) == 1, 'Expected one video and one audio stream')
    v, a = video[0], audio[0]
    require((v['codec_name'], v['width'], v['height'], v['avg_frame_rate'],
             int(v['nb_read_frames'])) == ('h264', 1280, 720, '24/1', 1440), 'Bad video format')
    require(all(abs(float(x) - 60) <= .001 for x in
                (v['duration'], a['duration'], probe['format']['duration'])), 'Not one minute')
    decoded = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-f', 'null', '-'],
                             capture_output=True, text=True)
    require(decoded.returncode == 0 and not decoded.stderr, 'Full decode failed')
    source = ROOT / MINUTE / 'PIANO_ROUGH_60S_TIMESTAMPED.mp4'
    def audio_hash(p):
        return subprocess.check_output(['ffmpeg', '-v', 'error', '-i', str(p),
            '-map', '0:a:0', '-c', 'copy', '-f', 'hash', '-hash', 'sha256', '-']).decode().strip()
    before, after = audio_hash(source), audio_hash(path)
    require(before == after, 'Original audio packets changed')
    return dict(status='export_verified_only', path=str(path.resolve()), sha256=sha(path),
                duration_seconds=60, fps=24, frames=1440, resolution=[1280, 720],
                full_decode_errors=0, copied_audio_packet_hash=after,
                audio='original performed soundtrack, not generated by simulated contacts',
                current_local_motion_integrated=False, performance_accepted=False)


def audit_evidence():
    loaded = {}
    def load(name):
        p = ROOT / name
        loaded[str(name)] = sha(p)
        return json.loads(p.read_text())
    summary = load(SUMMARY)
    result_checks = compare_bindings(summary['artifacts'])
    require(not result_checks['drift'] and not result_checks['missing'], 'Result binding drift')
    cover = load(ART / 'piano_centered_cover_20261016_iteration43_v2.json')
    replay = load(ART / 'piano_centered_cover_audit_20261016_iteration43_v2.json')
    for data in (cover, replay):
        check = compare_bindings(data['bindings'])
        require(not check['drift'] and not check['missing'], 'Active binding drift')
    require(cover['declared_spans'] == cover['graded_spans'] == len(cover['rows']) == 4,
            'Span count mismatch')
    cursor, leaf_count = Fraction(0), 0
    for row, sr, ar in zip(cover['rows'], summary['dense_rows'], replay['partition_audits'], strict=True):
        require(row['span'] == sr['span'] == ar['span'], 'Span correspondence mismatch')
        require(row['status'] == 'certified', 'Uncertified span')
        require(Fraction(row['start']) == cursor, 'Span gap or overlap')
        cursor = Fraction(row['end'])
        require(Fraction(row['start']) < cursor, 'Inverted span')
        check_partition(row['cells'])
        require(ar['partition_exact'] == '1' and ar['fractions'] == {'certified': '1'},
                'Independent partition audit mismatch')
        require(len(row['cells']) == sr['certified_leaves'] == ar['certified_cells'],
                'Leaf count mismatch')
        leaf_count += len(row['cells'])
    require(leaf_count == summary['certified_leaves'] == 215, 'Unexpected leaf total')
    require(sum(r['evaluated_cells'] for r in cover['rows']) == summary['evaluated_regions'] == 426,
            'Evaluated region mismatch')
    require(replay['points_replayed'] == 60 and replay['margin_containment_checks'] == 840
            and replay['mismatches'] == 0, 'Independent spot audit mismatch')
    joints = load(ART / 'piano_envelope_joint_independent_20261016_iteration42_v1.json')
    candidate = ART / 'piano_dense_envelope_20261016_iteration42_v1/PROPOSAL_0.json'
    good = [r for r in joints['rows'] if r['proposal'] == str(candidate)]
    require(len(good) == 1, 'Missing joint source row')
    good = good[0]
    require(good['proposal_sha256'] == sha(ROOT / candidate), 'Joint source drift')
    require(good['joint_grades'] == dict(position='certified', speed='certified', acceleration='certified')
            and good['joint_subgrades'] == 96, 'Joint grade mismatch')
    inp = load(candidate.parent / 'INPUT.json')
    require([r['start'] for r in cover['rows']] + [float(cursor)] == inp['knots'], 'Knot mismatch')
    old_inventory = load(ART / 'piano_evidence_gate_20261016_iteration30_v1/EVIDENCE_REVIEW_FINAL.json')
    inventory_pins = {}
    for row in old_inventory['rows']:
        require(row['path'] not in inventory_pins or inventory_pins[row['path']] == row['sha256'],
                'Conflicting repeated inventory hash')
        inventory_pins[row['path']] = row['sha256']
    inventory = compare_bindings(inventory_pins)
    inventory['claim_rows'] = len(old_inventory['rows'])
    inventory['repeated_path_rows'] = inventory['claim_rows'] - inventory['checked']
    require(inventory['claim_rows'] == 86 and not inventory['drift'] and not inventory['missing'],
            'Historical inventory drift')
    receipt = load(MINUTE / 'RECEIPT.json')
    contact = load(MINUTE / 'CONTACT_AUDIT.json')
    stamps = load(MINUTE / 'PIANO_ROUGH_60S_TIMESTAMPED.TIMESTAMPS.json')
    site = load(MINUTE / 'SITE_PUBLISH.json')
    for name, digest in [('performance.anim.json', contact['animation_sha256']),
                         ('notes.json', contact['notes_sha256']),
                         ('camera.anim.json', receipt['camera_sha256']),
                         ('PIANO_ROUGH_60S.mp4', receipt['video_sha256']),
                         ('PIANO_ROUGH_60S_TIMESTAMPED.mp4', stamps['output_sha256'])]:
        require(sha(ROOT / MINUTE / name) == digest, 'Minute artifact drift: ' + name)
    require(site['physical_onsets'] == [contact['notes']['onset_physical_contact'], contact['notes']['count']]
            and site['original_hold_contacts'] == [contact['overlapping_score_holds']['contact_frames'],
                                                contact['overlapping_score_holds']['score_hold_frames']],
            'Published metric scope mismatch')
    require(all(j.get('performance_accepted') is False for j in
                (summary, cover, replay, joints, receipt, contact, stamps, site)),
            'Unsupported acceptance claim')
    baseline = baseline_grade(contact)
    duration = float(cursor)
    return dict(schema='piano-review-evidence-gate/v1', status='reported',
                evidence_integrity='checked_saved_results_not_recomputed_geometry',
                primary_sha256=loaded, historical_inventory=inventory,
                active_cover_bindings=compare_bindings(cover['bindings']),
                active_replay_bindings=compare_bindings(replay['bindings']),
                result_bindings=result_checks,
                historical_protocol_drift=summary['historical_protocol_input_drift'],
                minute_historical_source_bindings=compare_bindings(receipt['input_sha256']),
                local=dict(status='certified_subgrades_only', duration_seconds=duration,
                           knots=inp['knots'], approach_seconds=inp['T'],
                           source_note_duration_seconds=inp['H'],
                           covered_held_interval_seconds=duration - inp['T'],
                           remaining_source_hold_interval_seconds=inp['H'] - (duration - inp['T']),
                           joint_subgrades=good['joint_subgrades'],
                           exact_rational_joint_cells=good['exact_rational_cells'],
                           evaluated_regions=426, certified_leaves=215,
                           independent_spot_points=60, independent_margin_checks=840,
                           independent_full_continuous_recertification=False,
                           smallest_bed_residual_m=min(r['bed_residual_margin_lower_m']
                                                      for r in summary['dense_rows'])),
                baseline=baseline, minute_to_local_duration_ratio=60 / duration,
                latest_candidate_full_grade=full_grade({}),
                missing_full_gates=list(FULL_GATES),
                joint_scope='96 thumb-only subgrades; other digits not certified',
                export_implies_performance_acceptance=False, production_changed=False,
                performance_accepted=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--video', type=Path)
    args = parser.parse_args()
    require(not args.out.exists(), 'Refusing to replace saved evidence')
    result = audit_evidence()
    if args.video:
        result['review_movie'] = inspect_video(args.video)
    result['verifier_sha256'] = sha(Path(__file__))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open('x') as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write('\n')
    print('EVIDENCE_REVIEW_PASS: saved evidence reconciled; full performance NOT accepted')
    print(json.dumps({k: result[k] for k in ('local', 'baseline', 'latest_candidate_full_grade')}, indent=2))


if __name__ == '__main__':
    main()
