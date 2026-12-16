"""Plot independently measured local joint and material-motion metrics."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.contact_spline_trial import FOLDER_OUT

def main():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    report=json.loads((FOLDER_OUT/'MATCHED_MOTION.json').read_text())
    labels=['Joint speed','Skin speed','Skin acceleration','Skin jerk']
    rows=report['matched_grid_motion']
    values=[]
    for kind in ('accepted_linear','optimized_total'):
        r=rows[kind]
        values.append([r['joints_grid_deg']['speed'],r['material_grid_mm']['all']['speed'],
                       r['material_grid_mm']['all']['acceleration'],r['material_grid_mm']['all']['jerk']])
    fig,axes=plt.subplots(1,4,figsize=(13,4.5))
    for i,axis in enumerate(axes):
        axis.bar(['Linear','Spline'],[row[i] for row in values],color=['#788d9b','#478c78'])
        axis.set_title(labels[i]);axis.grid(axis='y',alpha=.2)
    axes[0].set_ylabel('deg/s');axes[1].set_ylabel('mm/s')
    axes[2].set_ylabel('mm/s²');axes[3].set_ylabel('mm/s³')
    fig.suptitle('Matched original clock, anatomy and wrist | local bass only')
    fig.text(.02,.01,'Sampled material diagnostics. External source joins and full performance remain unaccepted.',fontsize=9)
    fig.tight_layout(rect=(0,.05,1,.94))
    target=FOLDER_OUT/'MOTION_METRICS.png'
    if target.exists():raise FileExistsError(target)
    fig.savefig(target,dpi=160);plt.close(fig)

if __name__=='__main__':main()
