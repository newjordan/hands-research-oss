"""Explicit engineering schematic; not measured human motion or force evidence."""
import json
from pathlib import Path
import sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from blockout.rig.c2_path import C2HandPath
from blockout.rig.hand import HandRig
from blockout.rig.skin_contact import pose_vector


def main():
    out = ROOT/'artifacts/realism/c2_contact_20261013'
    initial = json.loads((ROOT/'artifacts/realism/release_jerk_20261013/right_release_strict/diagnostic.anim.json').read_text())
    native = initial['frames'][40:46]
    knots = native+[json.loads((out/'right_c2_projected_v2'/f'rebased_pair{i}.frame.json').read_text()) for i in (41,42,43)]
    knots.sort(key=lambda f:f['t'])
    rig = HandRig('R'); path = C2HandPath(rig,native,knots)
    t = np.linspace(native[0]['t'],native[-1]['t'],601)
    y = np.array([path.curve.at(x) for x in t])
    v = np.array([path.curve.at(x,1) for x in t])
    tn = np.array([f['t'] for f in native])
    roots = np.array([f['hands']['R']['root']['pos'] for f in native])
    linear = np.stack([np.interp(t,tn,roots[:,j]) for j in range(3)],axis=1)
    linear_v = np.diff(roots,axis=0)/np.diff(tn)[:,None]
    fig,axes = plt.subplots(2,2,figsize=(13,8),layout='constrained')
    axes[0,0].plot(linear[:,0]*1000,linear[:,1]*1000,'--',label='Linear predictor')
    axes[0,0].plot(y[:,0]*1000,y[:,1]*1000,label='Total-path bounded C2')
    axes[0,0].scatter(roots[:,0]*1000,roots[:,1]*1000,c='k',s=25,label='Unchanged native wrist')
    axes[0,0].set(title='Engineering wrist path, overhead schematic',xlabel='x (mm)',ylabel='y (mm)');axes[0,0].legend(fontsize=9)
    axes[0,1].plot(t,v[:,0],label='C2 x-velocity (analytic)')
    for i,value in enumerate(linear_v[:,0]):
        axes[0,1].plot(tn[i:i+2],[value,value],'--',c='#ad4b3d',label='Linear segment x-velocity' if i==0 else None)
    axes[0,1].set(title='Shared tangents remove selected-hand velocity jumps',xlabel='Real source-relative time (s)',ylabel='m/s');axes[0,1].legend(fontsize=9)
    report=json.loads((out/'right_c2_projected_v2/report.json').read_text())
    for pitch,color in [(60,'#2a8174'),(62,'#4c69a6')]:
        for role,marker in [('held','o'),('release','x')]:
            points=[(r['t'],o['depth']) for r in report['records'] for o in r['obligations'] if o['pitch']==pitch and o['role']==role]
            if points:axes[1,0].scatter(*np.asarray(points).T,c=color,marker=marker,s=22,label=f'{pitch} {role}')
    axes[1,0].axhline(.9,c='k',ls=':',label='Held minimum .90');axes[1,0].axhline(.1,c='k',ls='--',label='Release maximum .10')
    axes[1,0].set(title='Original duty checks / skin-derived hinge depth',xlabel='Real source-relative time (s)',ylabel='Key depth fraction',ylim=(-.05,1.05));axes[1,0].legend(fontsize=8,ncol=2)
    axes[1,1].axis('off')
    text=('REFERENCE -> HYPOTHESIS -> FALSIFIABLE CHECK\n\n'
          'Bree Figs 14-15: even horizontal transport, no jerk.\n'
          'Photos are posed reference, NOT measured trajectories.\n\n'
          'Shared knot velocity + acceleration -> selected hand C2.\n'
          'Bezier hull -> joint bounds + arm regularity, NOT clearance.\n\n'
          'Right: holds 54/54; releases 17/17; clearance 25/41.\n'
          'Left: two original holds fail; actual skin still clips.\n\n'
          'Fixed repeated poses can still produce stop/restart motion.\n'
          'No force, EMG, medical comfort, or full-rig certification.')
    axes[1,1].text(0,1,text,va='top',fontsize=11,linespacing=1.5)
    fig.suptitle('ENGINEERING SCHEMATIC — diagnostic curves, not captured human performance',fontsize=14)
    fig.savefig(out/'c2_transport_schematic_v2.png',dpi=150);plt.close(fig)
    print('SCHEMATIC_EMITTED_FROM_FINAL_MEASURED_PATH')


if __name__=='__main__':main()
