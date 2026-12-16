"""Measured matched-priority and complete-hand release findings; not a pass."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lab.contact_feasibility_trial import save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--name',default='priority_and_release_findings')
    args=parser.parse_args();root=args.directory.resolve()
    if not args.name.replace('_','').isalnum():raise ValueError('Simple immutable plot name required')
    paths=[root/name for name in ('priority_matched_motion.json',
        'source_holds_left_release_corrected.json','priority_left_release_corrected.json',
        'source_holds_right_release_corrected.json','priority_right_release_corrected.json',
        'endpoint_v2/report.json','endpoint_v2/rendered_audit.json')]
    pair,left_before,left_after,right_before,right_after,endpoint,actual=[json.loads(p.read_text()) for p in paths]
    if not pair['matched_priority'] or pair['changed_producer_inputs']!=['blockout/piano.py']:
        raise ValueError('Only a matched full-score priority pair may be plotted')
    def duty(report,index,pitch,role):
        row=next(r for r in report['records'] if r['frame']==index)
        return next(d for d in row['obligations'] if d['pitch']==pitch and d['role']==role)
    before,after=pair['treatments'];labels=['Previous priority','Held-key-first']
    colors=['#d97706','#2563eb']
    fig,axes=plt.subplots(2,2,figsize=(12.2,7.5),layout='constrained')
    for treatment,color in zip(pair['treatments'],colors):
        held=[r for r in treatment['local_witness'] if r['role']=='held']
        axes[0,0].plot([r['absolute_time'] for r in held],[r['command_depth'] for r in held],'.-',color=color,
            label=treatment['treatment'].replace('source_holds_','').replace('_',' '))
        axes[0,0].scatter([r['absolute_time'] for r in held if not r['assigned']],
            [r['command_depth'] for r in held if not r['assigned']],marker='x',s=80,color='red',label='wrong current key' if color==colors[0] else None)
    axes[0,0].scatter([70.04166666666667,70.08333333333333],
        [duty(right_after,i,64,'held')['independent_skin_depth'] for i in (43,44)],
        marker='s',color='#059669',label='new actual distal skin')
    axes[0,0].axhline(.9,color='black',ls='--',label='unchanged held duty .9')
    axes[0,0].set(title='E4: ownership fixed; skin depth still insufficient',xlabel='Absolute original MIDI time (s)',ylabel='Normalized key travel',ylim=(-.04,1.05))
    axes[0,0].legend(fontsize=8)
    released=[duty(r,47,37,'release') for r in (left_before,left_after)]
    axes[0,1].plot([0,1],[d['independent_skin_depth'] for d in released],'.-',color='#2563eb',markersize=12)
    axes[0,1].set_xticks([0,1],labels)
    axes[0,1].scatter([0,1],[d['incoming_depth'] for d in released],color='red',marker='x',s=70,label='stored depth = 0')
    axes[0,1].axhline(.1,color='black',ls='--',label='unchanged release duty .1')
    axes[0,1].set(title='Ended left C#2: complete-hand skin still depresses it',ylabel='Normalized key travel at +83.3 ms',ylim=(-.04,1.))
    for i,d in enumerate(released):
        axes[0,1].text(i,d['independent_skin_depth']+.025,f'{d["independent_skin_depth"]:.3f}',ha='center')
    axes[0,1].legend(fontsize=8)
    axes[1,0].plot([0,1],[t['totals']['held']['assigned'] for t in (before,after)],'.-',color='#2563eb',markersize=12)
    axes[1,0].set_xticks([0,1],labels)
    for i,t in enumerate((before,after)):
        axes[1,0].text(i,t['totals']['held']['assigned']+2,f'{t["totals"]["held"]["assigned"]}/400',ha='center')
    axes[1,0].set(title='Same source, same full-score ledger, normal hand size',ylabel='Correct held digit assignments (of 400)',ylim=(0,430))
    j0,j1=[t['motion']['R']['wrist_jerk_m_s3']['maximum'] for t in (before,after)]
    axes[1,0].text(.5,55,f'Right wrist maximum jerk worsens {j0:.1f} → {j1:.1f} m/s³\nAssignment is not playing or comfort acceptance.',ha='center',fontsize=9,
        bbox=dict(facecolor='white',alpha=.92,edgecolor='none'))
    native,interior=endpoint['native'],endpoint['interior']
    axes[1,1].plot([0,1],[native['clear']/native['samples'],interior['clear']/interior['samples']],'.-',color='#d97706',markersize=12)
    axes[1,1].set_xticks([0,1],['Endpoint samples','Interior samples'])
    for i,r in enumerate((native,interior)):
        axes[1,1].text(i,r['clear']/r['samples']+.03,f'{r["clear"]}/{r["samples"]}',ha='center')
    axes[1,1].set(title='Endpoint-only optimization does not repair the path',ylabel='Action-clear sample fraction',ylim=(0,1.16))
    axes[1,1].text(.5,.13,f'Actual Blender confirms all 9 selected failing interiors.\nMaximum penetration {actual["maximum_penetration_mm"]:.3f} mm.',ha='center',fontsize=9,
        bbox=dict(facecolor='white',alpha=.92,edgecolor='none'))
    fig.suptitle('Scientific rig diagnostics | matched new mechanisms | NO PERFORMANCE PROMOTED',fontsize=13)
    image=root/f'{args.name}.png'
    if image.exists():raise FileExistsError(image)
    fig.savefig(image,dpi=135);plt.close(fig)
    save(root/f'{args.name}_receipt.json',dict(status='reported',input_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},
        code_sha256=sha(Path(__file__)),output=str(image.relative_to(ROOT)),output_sha256=sha(image),
        performance_accepted=False,rig_promoted=False))
    print(image)


if __name__=='__main__':
    main()
