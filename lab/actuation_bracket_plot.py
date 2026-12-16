"""Plot saved measured per-diagonal action error; no acceptance gate changes."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from lab.native_joint_path_trial import publish,sha
from lab.actuation_bracket_review import FOLDER

def main():
    src=FOLDER/'WARM_BRACKET_DIAGNOSTIC.json';a=json.loads(src.read_text())
    fig,axes=plt.subplots(2,1,figsize=(12,7),sharex=True)
    colors={60:'#2a9d8f',62:'#f4a261'}
    for ax,diag in zip(axes,(0,1)):
        for pitch in sorted({r['pitch'] for r in a['records']}):
            rows=[r for r in a['records'] if r['pitch']==pitch]
            x=np.array([r['time'] for r in rows]);v=np.array([r['variants'][diag]['normalized_error'] for r in rows])
            ax.plot(x,v,'o',label=f'Key {pitch}; diagonal {diag+1}',color=colors.get(pitch))
        ax.axhline(.001,color='crimson',ls='--',label='Unchanged acceptance tolerance .001')
        ax.axhline(.0004,color='gray',ls=':',label='Inner bracket radius .0004 (optimizer aid)')
        ax.set_ylabel('Absolute normalized travel error');ax.set_yscale('symlog',linthresh=.0001);ax.grid(alpha=.2);ax.set_ylim(0,max(.002,a['maximum_depth_error_both']*1.15));ax.legend(fontsize=8,loc='upper left',bbox_to_anchor=(1.01,1.0))
    axes[-1].set_xlabel('Unchanged source time (seconds)')
    fig.suptitle('Held-key travel: 21-site per-diagonal contact diagnostic',fontsize=14)
    fig.text(.04,.01,f'Warm-start measurement: {a["bracket_satisfied"]}/{a["held_duties"]} satisfy inner endpoint margin; {a["unchanged_depth_gate_satisfied_both"]}/{a["held_duties"]} satisfy existing travel gate on both diagonals.\n21 selected RH sites. No false bracket positives in these samples; no continuous-time, comfort, or full-performance certificate.',fontsize=10)
    fig.tight_layout(rect=[0,.085,.97,.96]);out=FOLDER/'WARM_DIAGNOSTIC_v2.png'
    if out.exists():raise FileExistsError(out)
    fig.savefig(out,dpi=140);plt.close(fig)
    publish(FOLDER/'WARM_PLOT_RECEIPT_v2.json',dict(status='reported',source=src.relative_to(ROOT).as_posix(),source_sha256=sha(src),output=out.relative_to(ROOT).as_posix(),sha256=sha(out),code_sha256=sha(Path(__file__)),rig_promoted=False))
    print('MEASURED_WARM_DIAGNOSTIC_PLOT',out)

if __name__=='__main__':main()
