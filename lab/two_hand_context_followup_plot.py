"""Measured off-collocation / failed transfer plot; no performance pass coloring."""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'artifacts/realism/two_hand_context_20261013'

def main():
    s=json.loads((ART/'SUMMARY.json').read_text())
    p=json.loads((ART/'abduction_path_measurements.json').read_text())
    fig,axes=plt.subplots(2,2,figsize=(14,9),layout='constrained')
    t=[r['t']for r in p['records']]
    axes[0,0].plot(t,[r['control']['self_intersections']for r in p['records']],'x',label='Matched complete-context control')
    axes[0,0].plot(t,[r['candidate']['self_intersections']for r in p['records']],'o',label='C2 additive +2 degree offset')
    axes[0,0].set(title='LEFT Clementi: 18 off-collocation sites',xlabel='Real original window time (s)',ylabel='Mixed-diagonal crossing pairs')
    axes[0,0].legend(fontsize=8)
    x=np.arange(3)
    control=s['czerny33_control']['records'];candidate=s['czerny33_frozen_2deg']['records']
    axes[0,1].bar(x-.18,[r['self_intersections']for r in control],.36,label='Untouched Czerny native control')
    axes[0,1].bar(x+.18,[r['self_intersections']for r in candidate],.36,label='Frozen +2 degree transfer')
    axes[0,1].set_xticks(x,['f30','f42','f54']);axes[0,1].set(title='New song: fixed offset DOES NOT generalize',ylabel='Unexpected crossing pairs')
    axes[0,1].legend(fontsize=8)
    d=s['native_24Hz_middle_abduction_differences'];labels=['Source','Corrected','Additive offset']
    axes[1,0].bar(labels,[d[k]['joint_jerk_rad_s3']for k in ['source','corrected','additive_offset']],color=['#5577a1','#be785b','#5e8f83'])
    axes[1,0].set(title='C2 correction is NOT a smooth total path',ylabel='Native 24Hz max third difference (rad/s³)')
    axes[1,1].axis('off');text=(
        'CLEARANCE AND KEY ACTUATION ARE SEPARATE\n\n'
        'Clementi: 3 native + 18 interior LEFT sites clear.\n'
        'Actual Blender confirms 3 natives + 3 midpoints.\n'
        'Wrist, held-digit geometry, original key states exact.\n\n'
        'But held thumb C48 depth remains 0.000, not >= .900.\n'
        'Right native middle-digit / palm folds remain.\n'
        'Czerny Op.840/3, seeded index33: 0/3 combined.\n'
        'Its f42 self crossings worsen 876 → 892.\n\n'
        'Boundary ramps/full-window/interhand NOT certified.\n'
        'No medical comfort, forces or production promotion.')
    axes[1,1].text(0,1,text,va='top',fontsize=11,linespacing=1.4)
    fig.suptitle('Scientific improvement: a specific collision mechanism repaired, not a universal playing style',fontsize=14)
    out=ART/'offcollocation_and_transfer_measurements.png'
    fig.savefig(out,dpi=150);plt.close(fig);print(out)

if __name__=='__main__':main()
