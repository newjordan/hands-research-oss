"""Measured front-edge actuation section, not an anatomical reference plate."""
import copy
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.piano_geometry import scene_from_animation
from lab.contact_feasibility_trial import sha, save


def main():
    art = ROOT/'artifacts/realism/skin_action_20261013'
    source = art/'left_f13_v1/diagnostic.anim.json'
    action = art/'left_f13_v1/frame13.json'
    fixed = art/'left_f13_v2_triangles/rendered_action_audit.json'
    animation = json.loads(source.read_text())
    frame = animation['frames'][13]
    skin = Skin('L', scale=.7284)
    op, faces = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
    vertices = op @ skin.from_frame(frame['hands']['L'])
    triangle = np.array([3669, 13884, 24169])
    vertex_depth = json.loads(action.read_text())['restoration']['key_action']['actions'][0]['depth']
    corrected = json.loads(fixed.read_text())['records'][0]['original_duties'][0]['achieved_depth']
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    inputs = {str(p.relative_to(ROOT)):sha(p) for p in (source, action, fixed)}
    for ax, depth, title in zip(axes, (vertex_depth, corrected),
                              ('Vertex-only root: rejected', 'Clipped-triangle root: independently checked')):
        state = copy.deepcopy(frame)
        state['keys']['55'] = depth
        scene = scene_from_animation(animation, state, music_desk=True)
        box = next(i for i, spec in enumerate(scene.specs) if spec.pitch == 55)
        points = (vertices[triangle]-scene.origins[box]) @ scene.rotations[box]
        height = scene.upper[box, 2]
        boundary = scene.lower[box, 1]
        yz = np.column_stack(((points[:, 1]-boundary)*1000., (points[:, 2]-height)*1000.))
        yz = np.vstack((yz, yz[0]))
        ax.fill_between([0, .9], [-1, -1], [0, 0], color='#ddd8c8')
        ax.plot([0, .9], [0, 0], color='black', lw=2, label='Actual key top')
        ax.plot(yz[:, 0], yz[:, 1], 'o-', color='#b91c1c', label='Material skin triangle')
        ax.axvline(0, color='gray', ls='--')
        ax.set_xlim(-.5, .8)
        ax.set_ylim(-.9, .35)
        ax.set_title(title+'\nDepth %.6f'%depth)
        ax.set_xlabel('Inside key front (mm; negative = outside)')
        ax.set_ylabel('Normal gap above moving key top (mm)')
        ax.legend(fontsize=8)
    fig.suptitle('Same normal-size left-thumb pose: front-edge triangle contact changes required travel')
    fig.text(.02, .02, 'Measured section, not anatomy or force. Both diagonals/full instrument mesh audited separately.', fontsize=9)
    fig.tight_layout(rect=(0, .05, 1, .95))
    out = art/'front_edge_skin_action.png'
    if out.exists():
        raise FileExistsError(out)
    fig.savefig(out, dpi=150)
    save(art/'schematic_receipt.json', dict(status='reported', inputs=inputs,
         code_sha256=sha(Path(__file__)), output=str(out.relative_to(ROOT)),
         output_sha256=sha(out), triangle=triangle.tolist(), engineering_not_anatomical=True))
    print(out)


if __name__ == '__main__':
    main()
