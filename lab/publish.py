"""Update the existing lab charts/table from measured results; never launch experiments.

Historical whole-suite key-depth scores and newer local/actual-skin diagnostics
have different scopes. Keep both visible without treating them as one ranking.
"""
import csv
import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys

LAB = Path(__file__).resolve().parent
ROOT = LAB.parent
WEB = Path('/home/frosty40/h3/results/band_site/web')
ART = ROOT / 'artifacts/realism'
PLOTS = LAB / 'plots'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def latest_rows():
    """Read completed frozen measurements, not new experiment definitions."""
    rows = []
    inputs = []
    for name, treatment, scope in [
        ('composure', 'both', '247–253 s; 38 original onsets'),
        ('continuous_plan', 'coherent', '282.9–286.9 s; 20 original onsets'),
        ('continuous_plan', 'composed', '282.9–286.9 s; 20 original onsets'),
        ('orientation', 'legacy', '282.9–286.9 s; 20 original onsets'),
        ('orientation', 'so3', '282.9–286.9 s; 20 original onsets'),
        ('physical_keys', 'legacy', '318.9–322.9 s; 27 original onsets'),
        ('physical_keys', 'conservative', '318.9–322.9 s; 27 original onsets'),
        ('physical_keys', 'conditional', '318.9–322.9 s; 27 original onsets'),
    ]:
        path = LAB / f'realism_results/{name}_20261011.json'
        report = read(path)
        assert report['status'] == 'complete' and not report['full_performance_accepted']
        record = report['records'][treatment]
        metrics = record.get('metrics', record)
        n, total = metrics['onset_passes'], metrics['original_score_onsets']
        rows.append(dict(id=f'{name}:{treatment}', scope=scope, onset=n / total * 100,
                         onset_count=f'{n}/{total}', hold=metrics.get('hold_coverage', metrics.get('original_score_hold_coverage')) * 100,
                         skin=None, tests=report['unit_tests']['passed'], result='Full performance rejected'))
        inputs.append(path)
    path = LAB / 'realism_results/hand_order_20261011.json'
    report = read(path)
    m = report['minute']['metrics']
    rows.insert(0, dict(id='hand_order:minute', scope='239.9–299.9 s; 283 original onsets',
                        onset=100 * m['onset_passes'] / m['original_score_onsets'],
                        onset_count=f"{m['onset_passes']}/{m['original_score_onsets']}",
                        hold=m['hold_coverage'] * 100, skin=None, tests=report['unit_tests']['passed'],
                        result='Root order passes; full performance rejected'))
    inputs.append(path)
    path = LAB / 'realism_results/skin_initialization_20261012.json'
    report = read(path)
    assert report['status'] == 'complete' and not report['full_performance_accepted']
    for mode in ['uniform', 'complete', 'complete_seeded']:
        r = report['second_phase'][mode]
        pairs = [r['actual']['hands'][side]['maximum_self_pair_bucket'] for side in ['R', 'L']]
        rows.append(dict(id='skin_start:' + mode, scope='One static pose at 316.9 s; NOT motion',
                         onset=None, onset_count='N/A — static', hold=None, skin=pairs,
                         tests=report['unit_tests']['passed'],
                         result=('Local R PASS; L and path rejected' if r['independently_verified_local_right_hand']
                                 else 'Local R rejected; L and path rejected')))
    inputs.append(path)
    formation_path = LAB / 'realism_results/finger_formation_20261012.json'
    if formation_path.exists():
        formation = read(formation_path)
        assert formation['status'] == 'complete' and not formation['full_performance_accepted']
        for mode, record in formation['records'].items():
            m = record['metrics']
            rows.append(dict(id='finger_formation:' + mode, scope='48.9–52.4 s Debussy; 9 original onsets',
                onset=100 * m['onset_passes'] / m['original_score_onsets'],
                onset_count=f"{m['onset_passes']}/{m['original_score_onsets']}",
                hold=100 * m['hold_coverage'], skin=None, tests=formation['unit_tests']['tests'],
                test_scope='current targeted', motion=record['solved_motion'],
                result='Compact trial rejected' if mode == 'compact' else 'Local diagnostic only; actual skin fails'))
        inputs.append(formation_path)
    return rows, list(dict.fromkeys(inputs))


def update_plots(history, current, test_count):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    PLOTS.mkdir(exist_ok=True)
    output_names = ['keysync_runs.png', 'keysync_sections.png', 'misses.png',
                    'tradeoff_wrist.png', 'tradeoff_jitter.png', 'tradeoff_tremor.png']
    for name in output_names:
        path = WEB / 'media/lab' / name
        if path.exists():
            saved = ART / 'chart_history' / (path.stem + '_' + sha(path)[:16] + path.suffix)
            saved.parent.mkdir(exist_ok=True)
            if not saved.exists():
                shutil.copy2(path, saved)
    formation = [r for r in current if 'motion' in r]
    fig, axes = plt.subplots(4 if formation else 3, 1, figsize=(14, 17 if formation else 13), constrained_layout=True)
    fig.suptitle(f'Existing piano-hand lab — {test_count}; complete performance still rejected', fontsize=14)
    labels = [r['id'] for r in history]
    x = np.arange(len(history))
    axes[0].plot(x, [float(r['keysync']) for r in history], '-o', color='#367ca8', ms=5)
    axes[0].set(xticks=x, xticklabels=labels, ylim=(0, 105), ylabel='Key-depth sync (%)',
                title='Historical WHOLE-SUITE scores — not actual skin contact or naturalness acceptance')
    axes[0].tick_params(axis='x', labelrotation=45)
    local = [r for r in current if r['onset'] is not None]
    x = np.arange(len(local))
    axes[1].plot(x, [r['onset'] for r in local], 'o-', color='#a35d26', label='Original onset checks (%)')
    axes[1].plot(x, [r['hold'] for r in local], 's--', color='#298369', label='Original-gate proxy coverage (%)')
    axes[1].set(xticks=x, xticklabels=[r['id'] + '\n' + r['onset_count'] for r in local],
                ylim=(0, 105), ylabel='Local diagnostic (%)',
                title='LATEST saved passages — different intervals; NOT comparable to whole-suite scores')
    axes[1].tick_params(axis='x', labelrotation=25, labelsize=8)
    axes[1].legend(fontsize=9)
    static = [r for r in current if r['skin'] is not None]
    x = np.arange(len(static))
    axes[2].plot(x, [r['skin'][0] for r in static], 'o-', label='Right hand')
    axes[2].plot(x, [r['skin'][1] for r in static], 's--', label='Left hand (unchanged)')
    axes[2].set(xticks=x, xticklabels=[r['id'].split(':')[1] for r in static],
                ylabel='Max triangle-pair bucket',
                title='LATEST static start at 316.9 s — staged R passes locally; L and connected path fail')
    axes[2].legend()
    if formation:
        x = np.arange(len(formation))
        for side, marker in [('R', 'o'), ('L', 's')]:
            axes[3].plot(x, [r['motion'][side]['middle_wrist_local_vertical_path_mm'] for r in formation],
                marker + '-', label=side + ' middle finger')
        axes[3].set(xticks=x, xticklabels=[r['id'].split(':')[1] for r in formation],
            ylabel='Sampled local vertical travel (mm)',
            title='LATEST Debussy finger formation: solved motion, not only targets — compact loses an attack')
        axes[3].legend()
    for ax in axes:
        ax.grid(alpha=.2)
    fig.savefig(PLOTS / 'keysync_runs.png', dpi=120)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(12, 5), constrained_layout=True)
    for key, label in [('debussy', 'Debussy'), ('rach', 'Rachmaninoff'), ('chopin', 'Chopin')]:
        ax.plot(np.arange(len(history)), [float(r[key]) for r in history], '-o', ms=4, label=label)
    ax.set(xticks=np.arange(len(history)), xticklabels=labels, ylim=(0, 105), ylabel='Key-depth sync (%)',
           title='Historical whole-suite sections only — latest local studies are in the main chart')
    ax.tick_params(axis='x', labelrotation=45)
    ax.legend()
    ax.grid(alpha=.2)
    fig.savefig(PLOTS / 'keysync_sections.png', dpi=120)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(12, 5), constrained_layout=True)
    bottom = np.zeros(len(history))
    for key in ['unfingered', 'sideways', 'short', 'shallow']:
        values = np.array([float(r[key]) for r in history])
        ax.bar(np.arange(len(history)), values, bottom=bottom, label=key)
        bottom += values
    ax.set(xticks=np.arange(len(history)), xticklabels=labels, ylabel='Historical missed-note count',
           title='Original whole-suite miss taxonomy — not the newer actual-skin gate')
    ax.tick_params(axis='x', labelrotation=45)
    ax.legend()
    fig.savefig(PLOTS / 'misses.png', dpi=120)
    plt.close(fig)
    for field, filename, xlabel in [('wrist_dev_p95', 'tradeoff_wrist.png', 'Wrist deviation p95 (degrees)'),
                                   ('jitter_mm', 'tradeoff_jitter.png', 'Wrist shake (mm)'),
                                   ('tremor_per_joint_s', 'tradeoff_tremor.png', 'Finger tremor (per joint/s)')]:
        fig, ax = plt.subplots(figsize=(9, 6), constrained_layout=True)
        for r in history:
            xx, yy = float(r[field]), float(r['keysync'])
            ax.plot(xx, yy, 'o', color='#367ca8')
            ax.annotate(r['id'], (xx, yy), xytext=(4, 3), textcoords='offset points', fontsize=8)
        ax.set(xlabel=xlabel, ylabel='Historical whole-suite key sync (%)',
               title='Existing whole-suite tradeoff — no fresh whole-suite solve; local trials remain separate')
        ax.grid(alpha=.2)
        fig.savefig(PLOTS / filename, dpi=120)
        plt.close(fig)
    return output_names


def main():
    history_path = LAB / 'results.csv'
    with history_path.open() as fp:
        history = list(csv.DictReader(fp))
    current, report_paths = latest_rows()
    latest = read(LAB / 'realism_results/skin_initialization_20261012.json')
    receipt = latest['unit_tests']
    test_log = Path(receipt['log'])
    assert sha(test_log) == receipt['log_sha256']
    assert f"Ran {receipt['passed']} tests" in test_log.read_text() and test_log.read_text().rstrip().endswith('OK')
    inputs = {str(p): sha(p) for p in [history_path, test_log, *report_paths, Path(__file__)]}
    targeted = None
    formation_path = LAB / 'realism_results/finger_formation_20261012.json'
    if formation_path.exists():
        targeted = read(formation_path)['unit_tests']
        assert sha(targeted['log']) == targeted['log_sha256']
        assert all(sha(ROOT / p) == expected for p, expected in targeted['code_sha256'].items())
        inputs[targeted['log']] = targeted['log_sha256']
    test_caption = f"{receipt['passed']} prior full gate" + (f"; {targeted['tests']} current targeted pass" if targeted else ' tests pass')
    outputs = update_plots(history, current, test_caption)
    table = [['id / saved condition', 'leg', 'change', 'key sync / onset %', 'Debussy', 'Rach', 'Chopin',
              'unfingered / sideways / short / shallow', 'wrist dev med/p95', 'shake mm', 'tremor',
              'measurement scope', 'original gate coverage', 'actual self-pair bucket R / L', 'gate / tests at checkpoint']]
    for r in history:
        table.append([r['id'], r['leg'], r['change'], r['keysync'], r['debussy'], r['rach'], r['chopin'],
                      f"{r['unfingered']} / {r['sideways']} / {r['short']} / {r['shallow']}",
                      f"{r['wrist_dev_median']} / {r['wrist_dev_p95']}", r['jitter_mm'], r['tremor_per_joint_s'],
                      'Historical whole-suite key-depth diagnostic', 'Not measured here', 'Not measured here', 'Not a realism acceptance'])
    for r in current:
        table.append([r['id'], 'Existing completed study', r['result'],
                      (f"{r['onset']:.2f}% ({r['onset_count']})" if r['onset'] is not None else 'N/A — static'),
                      '—', '—', '—', '—', '—', '—', '—', r['scope'],
                      f"{r['hold']:.2f}%" if r['hold'] is not None else 'N/A — static',
                      ' / '.join(map(str, r['skin'])) if r['skin'] is not None else 'Separate frozen mesh reports',
                      f"{r['result']}; {r['tests']} {r.get('test_scope', 'checkpoint')} tests"])
    manifest_path = WEB / 'manifest.json'
    manifest = read(manifest_path)
    section = next(s for s in manifest['sections'] if s['id'] == 'lab')
    existing_table = next(i for i in section['items'] if i['kind'] == 'table')
    existing_table['title'] = 'Results — whole-suite history and latest scoped checks (same lab)'
    existing_table['rows'] = table
    section['intro'] = (
        f'Existing lab updated, not new experiments: {len(history)} historical whole-suite runs and '
        f'{len(current)} already-completed local conditions. Current source ledger has 2,046 voices. '
        'Historical scores use key depth near onset, not actual skin support; latest short passages and static '
        'repairs are explicitly scoped and cannot be ranked as whole-suite scores. '
        f"Prior full gate: {receipt['passed']} tests passed in {receipt['seconds']:.3f}s. "
        + (f"Current finger-formation change: {targeted['tests']} targeted tests pass. " if targeted else '') +
        'One staged right-hand start passes locally; the left hand, connected path and full piano/drummer performance remain rejected. '
        'The publisher runs no solver experiments; rows use completed frozen measurements.')
    charts = {i['src']: i for i in section['items'] if i.get('kind') == 'image'}
    main_chart = charts['media/lab/keysync_runs.png']
    main_chart['title'] = 'Key sync by experiment — updated history, latest local music and actual-skin checks'
    main_chart['note'] = ('Separate scopes: historical whole-suite sync; latest original onset/gate diagnostics; '
                          'static actual-skin repair; solved Debussy finger travel. Different denominators are not a single improvement curve. '
                          'The staged right-hand pass is not a both-hand or continuous-performance pass.')
    section['updated_at'] = datetime.datetime.now().astimezone().isoformat()
    destination = WEB / 'media/lab'
    destination.mkdir(parents=True, exist_ok=True)
    for name in outputs:
        shutil.copy2(PLOTS / name, destination / name)
    shutil.copy2(targeted['log'] if targeted else test_log, WEB / 'media/rig_realism_latest_tests.log')
    for status in manifest['status']:
        if status.startswith('<b>Rig research:</b>'):
            break
    else:
        raise RuntimeError('Existing rig research status is absent')
    manifest['updated'] = '2026-10-12 latest low-res Blender review cut and existing lab charts updated; full realism remains unfinished'
    manifest_path.write_text(json.dumps(manifest, indent=1) + '\n')
    assert all(sha(p) == expected for p, expected in inputs.items())
    assert len(table) == 1 + len(history) + len(current)
    assert len({r[0] for r in table[1:]}) == len(table) - 1
    from PIL import Image
    for name in outputs:
        with Image.open(destination / name) as im:
            im.verify()
    subprocess.run([sys.executable, '/home/frosty40/h3/mv_tools/band_site.py', str(WEB)], check=True)
    html = (WEB / 'index.html').read_text()
    assert 'skin_start:complete_seeded' in html and 'physical_keys:conditional' in html
    assert sha(history_path) == inputs[str(history_path)]
    result = dict(status='verified', historical_rows=len(history), latest_completed_condition_rows=len(current),
                  new_experiments=0, prior_full_tests=receipt, latest_tests=targeted or receipt, input_sha256=inputs,
                  updated_existing_chart_files=outputs, original_results_csv_unchanged=True,
                  complete_performance_accepted=False)
    (ART / 'latest_lab_publication.json').write_text(json.dumps(result, indent=2) + '\n')
    print(f"EXISTING_CHART_UPDATE_PASS: {len(history)} historical + {len(current)} completed conditions; "
          f"{test_caption}; 0 publisher experiments; six existing charts refreshed")


if __name__ == '__main__':
    main()
