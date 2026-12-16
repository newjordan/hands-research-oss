"""A diagnosis diagram from frozen actual contact evidence, not a performance."""
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from lab.native_joint_path_trial import publish, sha

root = ROOT/'artifacts/realism/surface_contact_20261013'
diagnosis = json.loads((root/'MARGIN_DIAGNOSIS.json').read_text())
output = root/'contact_margin_schematic_v2.png'
if output.exists():
    raise FileExistsError(output)
fig, axes = plt.subplots(1, 2, figsize=(13, 6))
rows = diagnosis['comparison']
values = [r['absolute_depth_error'] for r in rows]
axes[0].bar(['Analytic skin', 'Actual Blender'], values, color=['#5397b6', '#d77555'])
axes[0].axhline(.001, color='black', ls='--', label='Unchanged .001 agreement gate')
axes[0].set_ylim(0., .00118)
axes[0].set_ylabel('Absolute command / skin-derived depth error\n(normalized key travel)')
axes[0].set_title('Borderline action: paired computed depth errors')
axes[0].legend(fontsize=9)
for i, v in enumerate(values):
    axes[0].text(i, v+0.000018, f'{v:.7f}', ha='center')
axes[1].axis('off')
axes[1].text(0., .95, 'SOLVE JOINTLY, NOT BY RELAXING GATES', va='top', fontsize=14,
    fontweight='bold')
axes[1].text(0., .82,
    'Target: finite distal TRIANGLES + both diagonals\n'
    '    ↓\n'
    'Target: contact robustly inside unchanged depth tolerance\n'
    '    +\n'
    'Target: independent between-time instrument/self clearance\n'
    '    +\n'
    'Target: total-path jerk budgets + feasible duty boundaries\n'
    '    +\n'
    'Target: both hands/interhand/body and fixed transfer passage\n\n'
    'No threshold relaxed. This is the next-solve design,\n'
    'NOT a solved or clinically comfortable performance.', va='top', fontsize=12)
fig.suptitle('CONTACT MARGIN DIAGNOSIS — ORIGINAL NORMAL-SCALE RIG', fontsize=17)
fig.text(.5, .025, 'Native42, t=1.750000s, held thumb MIDI60. Computed numerical error, not physical metrology.\n'
    'Unchanged scalar audit. 0.001-error is the remaining margin; no inference of comfort.', ha='center', fontsize=10)
fig.tight_layout(rect=(0., .09, 1., .92))
fig.savefig(output, dpi=140)
plt.close(fig)
publish(root/'SCHEMATIC_v2.json', dict(status='reported', input_sha256=sha(root/'MARGIN_DIAGNOSIS.json'),
    output=output.relative_to(ROOT).as_posix(), sha256=sha(output), code_sha256=sha(Path(__file__)),
    rig_promoted=False))
print('FROZEN_CONTACT_MARGIN_SCHEMATIC_CREATED')