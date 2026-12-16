"""Paired native static feasibility plot; no motion/playing promotion."""
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

LEVEL=ROOT/'artifacts/realism/palm_inward_repair_20261014_v2'
OUT=ROOT/'artifacts/realism/palm_level_translation_20261014_v1'
SITES=(64,65,67,68,70)


def main():
    folder=OUT/'measurements'
    folder.mkdir(exist_ok=False)
    fixed=[LEVEL/f'level_bass_seeds_v1/site{i}.RESTORATION.json' for i in SITES]
    moving=[OUT/f'site{i}.RESTORATION.json' for i in SITES]
    paths=[*fixed,*moving,Path(__file__),LEVEL/'candidate.anim.json',OUT/'RESULT.json']
    versions={name:[json.loads(p.read_text())['restoration'] for p in ps]
              for name,ps in [('fixed-root',fixed),('translation; roll locked',moving)]}
    fig,axes=plt.subplots(2,2,figsize=(12,8),facecolor='#111b26')
    colors={'fixed-root':'#e8ab79','translation; roll locked':'#66d7b3'}
    x=np.arange(len(SITES))
    for ax in axes.flat:
        ax.set_facecolor('#182632');ax.tick_params(colors='white')
        ax.xaxis.label.set_color('white');ax.yaxis.label.set_color('white')
        ax.title.set_color('white');ax.grid(alpha=.15,axis='y')
        for spine in ax.spines.values():spine.set_color('#577080')
    for j,(name,records) in enumerate(versions.items()):
        xi=x+(j-.5)*.32
        axes[0,0].bar(xi,[int(r['accepted']) for r in records],.3,color=colors[name],label=name)
        axes[0,1].bar(xi,[r['mesh_self']['unexpected_surface_intersections'] for r in records],.3,color=colors[name])
        axes[1,0].bar(xi,[np.linalg.norm(r['wrist_displacement_mm']) for r in records],.3,color=colors[name])
        axes[1,1].bar(xi,[r['maximum_joint_speed_rad_s'] for r in records],.3,color=colors[name])
    for ax in axes.flat:
        ax.set_xticks(x,[str(i) for i in SITES]);ax.set_xlabel('Original source-native site (24fps)')
    axes[0,0].set(title='Static held-action + geometry eligibility',ylim=(0,1.3),yticks=[0,1])
    axes[0,0].legend(facecolor='#182632',labelcolor='white',fontsize=9)
    axes[0,1].set(title='Remaining full / mixed-diagonal self crossings',ylabel='Crossing triangle pairs')
    axes[1,0].set(title='Root displacement, including rejected iterates',ylabel='mm')
    axes[1,1].set(title='Joint rate to original neighbors',ylabel='rad/s')
    axes[1,1].axhline(12,color='#ffbf92',linestyle='--',linewidth=1)
    fig.suptitle('LEVEL PALM: SMALL TRANSLATION, NOT OUTWARD ROLL',color='white',fontsize=17)
    fig.text(.03,.025,'Matched seeds and budgets. Translation repairs 2/5 formerly rejected static poses.\nNo trajectory exported: whole-performance contact, motion and joins remain unaccepted.',color='#ffd09d',fontsize=10)
    fig.tight_layout(rect=[0,.085,1,.95])
    image=folder/'STATIC_ABLATION.png';fig.savefig(image,dpi=125,facecolor=fig.get_facecolor());plt.close(fig)
    publish(folder/'RECEIPT.json',dict(status='reported',image_sha256=sha(image),
        input_sha256={str(p.relative_to(ROOT)):sha(p) for p in paths},
        rejected_iterates_are_diagnostics=True,static_only=True,performance_accepted=False))
    print('LEVEL_PALM_STATIC_MEASUREMENTS_REPORTED',flush=True)


if __name__=='__main__':main()
