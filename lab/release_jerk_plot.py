"""Retained evidence plot for the fixed-size hold/release experiment; no smoothing."""
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lab.contact_feasibility_trial import save,sha


def main():
    base=ROOT/'artifacts/realism/release_jerk_20261013'
    directories=['right_held_only_control_strict','right_release_strict']
    fig,axes=plt.subplots(2,2,figsize=(12,7),constrained_layout=True)
    inputs={}
    for directory,color,label in zip(directories,['#dc2626','#0284c7'],['Matched held-only control','Explicit release duty']):
        path=base/directory/'rendered_action_audit.json'
        inputs[str(path.relative_to(ROOT))]=sha(path)
        report=json.loads(path.read_text())
        rows=report['records']
        times=[(r['frame']/24-1.75)*1000 for r in rows]
        depths=[next(d['independent_skin_depth'] for d in r['original_duties'] if d['pitch']==60) for r in rows]
        axes[0,0].plot(times,depths,'o-',color=color,label=label)
        release=[r for r in rows if r['original_releases']]
        axes[0,1].plot([(r['frame']/24-1.75)*1000 for r in release],
            [r['original_releases'][0]['independent_skin_depth'] for r in release],'o-',color=color,label=label)
    axes[0,0].axhline(.9,color='black',ls='--',label='Held gate .90')
    axes[0,0].set(ylim=(.85,1),title='Original C4 thumb retained (actual Blender distal skin)',ylabel='Derived key depth',xlabel='ms relative to index source end')
    axes[0,1].axhline(.1,color='black',ls='--',label='Release ceiling .10')
    axes[0,1].set(ylim=(-.03,1),title='Original D4 index release checkpoints',ylabel='Derived key depth',xlabel='ms after original note end')
    for ax in axes[0]:ax.legend(fontsize=8);ax.grid(alpha=.2)
    path=base/'right_release_strict/transition_audit.json';inputs[str(path.relative_to(ROOT))]=sha(path)
    transitions=json.loads(path.read_text())
    interior=[r for r in transitions['records'] if not r['boundary_diagnostic']]
    axes[1,0].scatter([r['t'] for r in interior],[r['instrument']['maximum_penetration_mm'] for r in interior],
        c=['#0284c7' if r['sampled_action_clear'] else '#dc2626' for r in interior])
    axes[1,0].set(title='Quarter-step interpolation falsifies native-pose success',xlabel='Unchanged absolute exercise time (s)',ylabel='Instrument penetration (mm)')
    axes[1,0].grid(alpha=.2)
    labels=['Source left','Strict left holds','Source right','Release right']
    motion_paths=[base/'left_hold_control_strict/motion_summary.json',base/'right_release_strict/motion_summary.json']
    motion=[]
    for path in motion_paths:
        inputs[str(path.relative_to(ROOT))]=sha(path)
        motion.append(json.loads(path.read_text()))
    values=[motion[0]['baseline']['wrist_jerk_m_s3']['maximum'],motion[0]['candidate']['wrist_jerk_m_s3']['maximum'],
            motion[1]['baseline']['wrist_jerk_m_s3']['maximum'],motion[1]['candidate']['wrist_jerk_m_s3']['maximum']]
    axes[1,1].bar(labels,values,color=['#94a3b8','#d97706','#94a3b8','#0284c7'])
    for i,value in enumerate(values):axes[1,1].text(i,value+5,f'{value:.1f}',ha='center',fontsize=8)
    axes[1,1].set(title='Maximum native wrist jerk — not comfort calibration',ylabel='m/s³')
    axes[1,1].tick_params(axis='x',labelsize=8)
    fig.suptitle('NORMAL ANATOMY .7284 — SAMPLED GAINS, FAILED PATH — RIG NOT PROMOTED',fontsize=13)
    output=base/'release_and_path_diagnostic.png'
    if output.exists():raise FileExistsError(output)
    fig.savefig(output,dpi=120)
    save(base/'plot_receipt.json',dict(status='reported',inputs=inputs,code_sha256=sha(Path(__file__)),
        output=str(output.relative_to(ROOT)),output_sha256=sha(output),data_interpolated=False,
        limits='Plot joins are visual guides only. Contact/path checks are sampled; no force or comfort proof.'))
    print(output)


if __name__=='__main__':main()
