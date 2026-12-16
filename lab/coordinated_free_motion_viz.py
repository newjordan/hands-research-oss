"""Plot measured serialized-path motion; not a naturalness score."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.coordinated_free_trial import OUT
from lab.native_joint_path_trial import publish, sha
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def main():
    audit = json.loads((OUT/'AUDIT.json').read_text())
    fig, axes = plt.subplots(2, 2, figsize=(14, 9), facecolor='#111b26')
    colors = {'source': '#e8ab79', 'thumb': '#bca1ff', 'coordinated': '#66d7b3'}
    for ax in axes.flat:
        ax.set_facecolor('#182632')
        ax.tick_params(colors='white')
        for spine in ax.spines.values():
            spine.set_color('#577080')
        ax.xaxis.label.set_color('white')
        ax.yaxis.label.set_color('white')
        ax.title.set_color('white')
        ax.grid(alpha=.2)
    for k, color in colors.items():
        rows = [r for r in audit['records'] if r['treatment'] == k]
        x = [280+r['site']/24 for r in rows]
        axes[0, 0].plot(x, [r['self_intersections'] for r in rows], color=color, label=k)
        axes[0, 1].plot(x, [r['instrument']['maximum_penetration_mm'] for r in rows], color=color, label=k)
    axes[0, 0].set(title='Both / mixed-diagonal skin crossings', xlabel='Original suite time (s)', ylabel='Crossings')
    axes[0, 1].set(title='Neighbor-key penetration: per-time, not global max', xlabel='Original suite time (s)', ylabel='Penetration (mm)')
    for n, ax in [(1, axes[1, 0]), (3, axes[1, 1])]:
        values = [audit['motion'][k][f'order{n}']['rms'] for k in colors]
        ax.bar(list(colors), values, color=list(colors.values()))
        ax.set(title=f'Same eight joint channels: order {n} RMS', ylabel=f'deg / s^{n}')
    axes[0, 0].legend(facecolor='#182632', labelcolor='white')
    fig.suptitle('COORDINATED FREE DIGITS: ACTUAL SERIALIZED EVALUATOR', color='white', fontsize=19)
    fig.text(.03, .025, '57 matched samples. Lower jerk alone is NOT naturalness; speed and full material motion remain separate gates.\nFixed bass commands cannot satisfy the original hold test at 56/57 times. No playing or continuous-clearance acceptance.', color='#ffd09d', fontsize=11)
    fig.tight_layout(rect=[0, .08, 1, .94])
    image = OUT/'review'/'MEASUREMENTS.png'
    if image.exists():
        raise FileExistsError(image)
    fig.savefig(image, dpi=140, facecolor=fig.get_facecolor())
    plt.close(fig)
    publish(OUT/'review'/'MEASUREMENTS_RECEIPT.json', dict(status='reported', image_sha256=sha(image), audit_sha256=sha(OUT/'AUDIT.json'), performance_accepted=False))
    print('COORDINATED_MEASUREMENT_MINI_VIZ_READY')


if __name__ == '__main__':
    main()
