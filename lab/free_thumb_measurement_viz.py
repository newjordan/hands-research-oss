"""Plot paired measurements of the emitted replay, including failed gates."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lab.free_thumb_transfer import FOLDER
from lab.native_joint_path_trial import publish,sha

def main():
    folder=FOLDER/'collision_path';source=folder/'AUDIT.json';a=json.loads(source.read_text())
    rows={k:sorted([r for r in a['records'] if r['treatment']==k],key=lambda r:r['site']) for k in ('source','candidate')}
    plt.style.use('dark_background');fig,axs=plt.subplots(3,1,figsize=(12.8,9.6),sharex=True,gridspec_kw={'height_ratios':[1.4,1.4,.7]})
    fig.patch.set_facecolor('#111b26')
    for ax in axs:ax.set_facecolor('#111b26');ax.grid(alpha=.15)
    for k,color in [('source','#f7ba80'),('candidate','#68ccec')]:
        t=[280+r['site']/24 for r in rows[k]]
        axs[0].plot(t,[r['self_intersections'] for r in rows[k]],'-o',ms=3,lw=1.4,color=color,label=k)
        axs[1].plot(t,[r['instrument']['maximum_penetration_mm'] for r in rows[k]],'-o',ms=3,lw=1.4,color=color,label=k)
        axs[2].step(t,[int(r['geometry_clear']) for r in rows[k]],where='mid',color=color,label=k)
    axs[0].set_ylabel('Complete skin crossings');axs[0].legend(loc='upper left')
    axs[1].set_ylabel('Key penetration (mm)')
    axs[2].set_ylabel('Geometry clear');axs[2].set_yticks([0,1]);axs[2].set_xlabel('Original physical suite time (seconds)')
    for ax in axs:
        for s in [61,73]:ax.axvline(280+s/24,color='white',ls=':',lw=1)
    ss=a['summary'];new=sum(p['penetration_change_mm']>.001 for p in a['paired'])
    fig.suptitle('CHOPIN: CLIPPING GAIN ≠ NATURAL PLAYING',fontsize=22,y=.976)
    fig.text(.08,.91,f"57 same-clock replay sites | crossings {ss['source']['total_self_intersections']} → {ss['candidate']['total_self_intersections']} | geometry clear 0 → 8",fontsize=13)
    jerk=a['motion']['candidate']['deg/s3']['rms']/a['motion']['source']['deg/s3']['rms']
    fig.text(.08,.075,f"REJECTED: {new} key-penetration regressions; original bass holds 0/57 both; RMS replay numerical jerk +{100*(jerk-1):.1f}%.",fontsize=12,color='#ffbc8c')
    fig.text(.08,.045,'No tolerance relaxed. A sampled quintic pulse is not a C2 piecewise-linear replay. No human-naturalness inference.',fontsize=11,color='#c0d0df')
    fig.subplots_adjust(top=.87,bottom=.15,hspace=.14)
    out=FOLDER/'comparison_viz/DENSE_MEASUREMENT.png'
    if out.exists():raise FileExistsError(out)
    fig.savefig(out,dpi=140,facecolor=fig.get_facecolor());plt.close(fig)
    publish(FOLDER/'comparison_viz/DENSE_RECEIPT.json',dict(status='reported',source_sha256=sha(source),image_sha256=sha(out),code_sha256=sha(Path(__file__)),performance_accepted=False))
    print('DENSE_MEASUREMENT_MINI_VIZ_READY')
if __name__=='__main__':main()
