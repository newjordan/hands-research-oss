"""Measured diagnostics: distinguish serialization artifacts from actual clipping."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lab.contact_feasibility_trial import save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    args=parser.parse_args();root=args.directory.resolve()
    paths=[ROOT/'artifacts/realism/release_jerk_20261013/right_release_strict/transition_audit.json',
           root/'interior_v2/baseline_audit.json',root/'source_holds_compilation.json',
           root/'challenge24_ownership_trace_v2.json']
    source,derived,compilation,trace=[json.loads(p.read_text()) for p in paths]
    original=[r for r in source['records'] if not r['boundary_diagnostic']]
    skin=[r for r in derived['records'] if r['fraction']!=0]
    if len(original)!=len(skin) or any(abs(a['t']-b['t'])>1e-10 for a,b in zip(original,skin)):
        raise ValueError('Identical time samples required, not nearest-frame pairing')
    fig,axes=plt.subplots(2,2,figsize=(12,7.6),layout='constrained')
    t=np.array([r['t'] for r in skin])
    axes[0,0].plot(t,[r['instrument']['maximum_penetration_mm'] for r in original],'.-',label='linear exported key depths')
    axes[0,0].plot(t,[r['instrument']['maximum_penetration_mm'] for r in skin],'.-',label='skin-derived synchronous hinge')
    axes[0,0].set(title='Same anatomical hand path: neither audit passes',xlabel='Original time (s)',ylabel='Instrument penetration (mm)')
    axes[0,0].legend(fontsize=8)
    axes[0,1].plot(t,[next(a['depth'] for a in r['actions'] if a['pitch']==60) for r in skin],'.-',label='held thumb C4 (60)')
    axes[0,1].plot(t,[next(a['depth'] for a in r['actions'] if a['pitch']==62) for r in skin],'.-',label='index D4 (62)')
    axes[0,1].axhline(.9,color='green',ls='--',label='unchanged hold gate .9')
    axes[0,1].axhline(.1,color='gray',ls='--',label='ended gate .1')
    axes[0,1].axvline(1.75,color='black',ls=':',label='index original note end')
    axes[0,1].axvline(1.79,color='gray',ls=':',label='release deadline begins +40ms')
    axes[0,1].set(title='Independent distal-skin action',xlabel='Original time (s)',ylabel='Normalized hinge travel',ylim=(-.03,1.08))
    axes[0,1].legend(fontsize=7,ncol=2)
    labels=['Ordinary compile','Opt-in source holds']
    counts=[compilation[k]['source_gates_retained'] for k in ('control','source_holds')]
    axes[1,0].bar(labels,counts,color=['#d97706','#2563eb'])
    axes[1,0].set(title='Whole-score scheduling, NOT playing acceptance',ylabel='Complete original gates retained',ylim=(0,1800))
    for i,value in enumerate(counts):axes[1,0].text(i,value+30,f'{value}/1677',ha='center')
    axes[1,0].text(.5,150,'Strict scheduling retains 2 overlapping-digit requests\ninstead of hiding them by early release.',ha='center',fontsize=9)
    row=next(r for r in trace['records'] if r['hand']=='R' and r['source']['pitch']==64)
    begin,end=row['source']['start'],row['source']['end'];early=row['scheduled_end']
    axes[1,1].plot([begin,end],[2,2],linewidth=8,label='E4 original [69.750,70.125)')
    axes[1,1].plot([begin,early],[1,1],linewidth=8,label='E4 ordinary ends70.040')
    axes[1,1].plot([end,end+.375],[0,0],linewidth=8,label='D4 next note starts70.125')
    axes[1,1].axvspan(early,end,color='red',alpha=.15)
    axes[1,1].set(title='Frozen Brahms24: 85ms deleted before geometry',xlabel='Absolute source MIDI time (s)',yticks=[],ylim=(-.5,2.5))
    axes[1,1].legend(fontsize=8)
    fig.suptitle('Normal-size piano rig | new measured mechanisms | ALL performances unaccepted',fontsize=13)
    image=root/'contact_window_diagnostic.png'
    if image.exists():raise FileExistsError(image)
    fig.savefig(image,dpi=130);plt.close(fig)
    save(root/'plot_receipt.json',dict(status='reported',input_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},
        code_sha256=sha(Path(__file__)),output=str(image.relative_to(ROOT)),output_sha256=sha(image),
        performance_accepted=False,rig_promoted=False))
    print(image)


if __name__=='__main__':
    main()
