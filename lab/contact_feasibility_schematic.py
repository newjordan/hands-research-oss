"""Measured schematics, not a hand-anatomy reconstruction or performance proof."""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
ROOT = Path(__file__).resolve().parents[1]
ART = ROOT/'artifacts/realism/hard_contact_20261013'
plt.rcParams['font.family'] = 'DejaVu Sans'
fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
ax = axes[0]
# Frame13 left-hand key55 optimizer witness, exact scene-local measurement.
ax.add_patch(Rectangle((-70, 0), 140, 130, facecolor='#eef0ee', edgecolor='black'))
ax.add_patch(Circle((0, 50), 40, facecolor='#90c3ec', alpha=.25, edgecolor='#3577b4'))
ax.axvline(2, color='#b65050', linestyle='--', label='Required 2 um inner footprint margin')
ax.plot(-26.841059, 20.342750, 'rx', markersize=11, label='Rejected V1 near-top witness')
ax.plot(0, 50, 'ko', label='Edge / +50 um target plane')
ax.annotate('26.841 um OUTSIDE\nkey front edge', (-26.841059, 20.342750), xytext=(-62, 88),
            arrowprops={'arrowstyle':'->'}, fontsize=10)
ax.set(xlim=(-70, 70), ylim=(-10, 135), xlabel='Distance inside front edge (um)',
       ylabel='Normal gap above key top (um)', title='Why near-top distance was insufficient')
ax.legend(loc='lower right', fontsize=7)
ax = axes[1]
audit = json.loads((ART/'rolling_seed_connected_v1/rendered_mesh_audit.json').read_text())
old = json.loads((ART/'rolling_seed_connected_v1/source_rendered_mesh_audit.json').read_text())
frames = [r['frame'] for r in audit['records']]
ax.plot(frames, [r['instrument']['maximum_penetration_mm'] for r in old['records']],
        'o-', color='#bd4d3b', label='Previous failing rolling trial')
ax.plot(frames, [r['instrument']['maximum_penetration_mm'] for r in audit['records']],
        'o-', color='#248457', label='Hard contact + complete skin constraints (V1)')
ax.set(xlabel='Original frame (24 fps)', ylabel='Maximum rendered-vertex penetration (mm)',
       title='Same 10-frame transition; imposed key states')
ax.grid(alpha=.25); ax.legend(fontsize=8)
fig.suptitle('Normal scale 0.7284 | actual contact band unchanged | no comfort / full-performance claim', fontsize=10)
fig.tight_layout()
output = ART/'contact_constraint_schematic.png'
if output.exists(): raise FileExistsError(output)
fig.savefig(output, dpi=140)
print(output)
