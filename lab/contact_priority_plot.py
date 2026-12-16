"""Plot the unseen-composition failure using saved full-precision coordinates."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from blockout.contact import key_depth


def main():
    directory = ROOT / 'artifacts/realism/contact_priority_20261013/mozart_challenge6'
    sources = {n: directory / f'{n}.anim.json' for n in ('planned', 'unlocked', 'locked')}
    data = {n: json.loads(p.read_text()) for n,p in sources.items()}
    keys = {k['pitch']: k for k in data['planned']['keyboard']}
    pitch, side, digit = 52, 'L', 2
    frames = np.arange(59, 74)
    times = 41. + frames / 24.
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
    colors = dict(planned='#2978bd', unlocked='#678a36', locked='#c33f42')
    for mode, animation in data.items():
        pad = np.asarray([animation['frames'][i]['hands'][side]['pads'][digit] for i in frames])
        depth = [key_depth(pitch, p, keys, .010) for p in pad]
        axes[0].plot(times, pad[:, 1]*1000, 'o-', ms=3, color=colors[mode], label=mode)
        axes[1].plot(times, depth, 'o-', ms=3, color=colors[mode], label=mode)
        axes[2].plot((pad[:, 0]-keys[pitch]['x'])*1000, pad[:, 1]*1000,
                     'o-', ms=3, color=colors[mode], label=mode)
        for i in (61, 62):
            j = int(np.flatnonzero(frames == i)[0])
            if mode in ('planned', 'locked'):
                axes[2].annotate(f'{mode} f{i}', ((pad[j,0]-keys[pitch]['x'])*1000,pad[j,1]*1000),
                                 xytext=(5,5), textcoords='offset points', fontsize=8)
    axes[0].axhline(0, color='black', ls='--', lw=1, label='white-key front')
    axes[0].set(title='Saved middle-finger pad position', xlabel='Source MIDI time (s)', ylabel='y from white-key front (mm)')
    axes[1].axhline(.5, color='black', ls='--', lw=1)
    axes[1].set(title='Finite-footprint controller key depth', xlabel='Source MIDI time (s)', ylabel='Depth fraction', ylim=(-.05,1.05))
    half = (keys[pitch]['w']/2-keys[pitch]['gap'])*1000
    axes[2].plot([-half,half], [0,0], color='black', lw=2)
    axes[2].axvline(-half, color='grey', ls='--'); axes[2].axvline(half, color='grey', ls='--')
    axes[2].set(title='Plan view: pad path vs finite E52 front', xlabel='x relative to key centre (mm)', ylabel='y (mm)')
    for ax in axes:
        ax.grid(alpha=.2); ax.legend(fontsize=8)
        if ax != axes[2]: ax.axvspan(43.5,44.0,color='grey',alpha=.06)
    fig.suptitle('Seeded Mozart challenge: local contact locking retains an already off-key primary pose — REJECTED')
    fig.text(.5,.01,'Normal-size .7284; identical wrists/music. Pads are controller effectors, NOT photographed or actual skin. Shading: original held E52.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.035,1,.95))
    output = directory/'held_E52_failure.png'
    fig.savefig(output,dpi=140); plt.close(fig)
    record = dict(status='reported', source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources.values()},
                  image=str(output.relative_to(ROOT)), image_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
                  sampled_frames=frames.tolist(), pitch=pitch, hand=side, digit=digit, performance_accepted=False)
    receipt = ROOT/'lab/references/contact_priority_20261013/plot_receipt.json'
    with receipt.open('x') as stream:
        json.dump(record,stream,indent=2); stream.write('\n')
    print(json.dumps(record,indent=2))


if __name__ == '__main__':
    main()
