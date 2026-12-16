"""Plot frozen short-window evidence; not a performance acceptance."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'artifacts/realism/duty_spline_20261013'
folder=out/'right_total_short_v5'
data=json.loads((folder/'surface_audit_v3.json').read_text())
keys=['unconstrained_c2','contact_c2']
labels=['Unconstrained total C2','Contact-constrained total C2']
colors=['#d48463','#4a88a3']
fig,axes=plt.subplots(2,2,figsize=(13,9))
for ax,field,title,unit in [(axes[0,0],'sampled_playing_clear','Fully valid playing samples','of 21'),(axes[0,1],'maximum_penetration_mm','Worst instrument penetration','mm')]:
 values=[data['summary'][k][field] for k in keys]
 ax.bar(labels,values,color=colors)
 ax.set_title(title);ax.set_ylabel(unit)
 for i,v in enumerate(values):ax.text(i,v,f'{v:.3f}' if 'mm' in unit else str(v),ha='center',va='bottom')
for ax,field,title in [(axes[1,0],'joint_jerk_rms_rad_s3','Exact selected-hand RMS joint jerk'),(axes[1,1],'wrist_rotation_chart_jerk_rms_rad_s3','Exact wrist-chart RMS jerk')]:
 values=[data['derivatives'][k][field] for k in keys]
 ax.bar(labels,values,color=colors);ax.set_title(title);ax.set_ylabel('rad/s^3')
 for i,v in enumerate(values):ax.text(i,v,f'{v:.1f}',ha='center',va='bottom')
fig.suptitle('MORE CONTACT/CLEARANCE, NOT YET COMFORTABLE PLAYING',fontsize=17)
fig.text(.5,.025,'Same normal-scale hand, original source duties and key commands. 6 native + 15 unseen between-frame samples.\n12/21 candidate samples fail. Both treatments: 0 sampled self-intersections. No whole-path promotion.',ha='center',fontsize=11)
fig.tight_layout(rect=(0,.10,1,.95))
fig.savefig(out/'duty_spline_measurements.png',dpi=140)
plt.close(fig)
print('FROZEN_MEASUREMENT_PANEL_CREATED')
