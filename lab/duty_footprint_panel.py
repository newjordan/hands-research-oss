"""Draw the measured contact-footprint failure and the next solver requirement."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
root=ROOT/'artifacts/realism/duty_spline_20261013'
source=root/'right_total_short_v5/FINITE_FOOTPRINT_FINDING.json'
r=json.loads(source.read_text())['records']
fig,ax=plt.subplots(1,2,figsize=(15,6))
x=np.arange(len(r))
ax[0].bar(x-.16,[v['minimum_vertex_solver_distance_mm'] for v in r],width=.32,label='Solver nearest finite-top vertex distance')
ax[0].bar(x+.16,[v['clipped_triangle_footprint_gap_mm'] for v in r],width=.32,label='Exact clipped triangle NORMAL gap')
ax[0].axhline(0,color='black',linewidth=.7)
ax[0].set_xticks(x,['41','42','42+.431','43']);ax[0].set_xlabel('Native source index / unseen fraction')
ax[0].set_ylabel('mm at UNCHANGED commanded key depth')
ax[0].set_title('Vertex minimum is not physical clipped-skin contact')
ax[0].legend(fontsize=9)
ax[1].axis('off')
ax[1].text(.01,.94,'WHY SOME HELD NOTES STILL FAIL',fontsize=16,weight='bold',va='top')
ax[1].text(.01,.82,'At source 42, the solver nearest-vertex gap is +0.0665 mm.\nThe clipped distal triangle crosses the key footprint at −0.0172 mm.\nSkin-derived depth differs from command by 0.00172 > 0.001.\n\nThe 2 μm normal offset explains only ~0.00020 key travel.\nRemoving it is NOT the missing fix.\n\nNEXT CONSTRAINT\nUse a finite clipped-triangle normal-support condition\nAND the existing independent key-hinge inversion, jointly\nwith retained-note support, release, skin/body clearance.\n\nDo not substitute nearest vertices, loosen depth tolerance,\nresize the hand, or replace the failed Hanon passage.',fontsize=12,va='top',linespacing=1.6)
fig.suptitle('CONTACT-SURFACE DIAGNOSIS — SAME EMITTED SKIN, NO REPAIR CLAIM',fontsize=16)
fig.tight_layout(rect=(0,.02,1,.92))
fig.savefig(root/'finite_footprint_diagnosis.png',dpi=140)
plt.close(fig)
print('FINITE_FOOTPRINT_DIAGNOSIS_PANEL_CREATED')
