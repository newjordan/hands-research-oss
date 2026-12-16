"""Renderer-bound source snapshots for the fixed-boundary obstruction; no visual fix claimed."""
import copy
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha


def main():
    out=ROOT/'artifacts/realism/duty_spline_20261013'
    groups=[('right_total_long_v5','right_boundaries',[40,55]),
            ('hanon12_total_v5','hanon_boundaries',[30,35])]
    for name,label,indices in groups:
        protocol=json.loads((out/name/'PROTOCOL.json').read_text())
        source=ROOT/protocol['source'];animation=json.loads(source.read_text())
        require=sha(source)==protocol['source_sha256']
        if not require:raise ValueError('Frozen source changed')
        frames=copy.deepcopy([animation['frames'][i] for i in indices])
        animation['frames']=frames
        animation['boundary_obstruction_display']=dict(original_indices=indices,
            source=protocol['source'],source_sha256=sha(source),
            label='Original SOURCE endpoint poses, not a repaired motion; rendering only; no join or performance claim')
        publish(out/f'{label}.anim.json',animation)
    print('DISPLAY_SOURCE_ENDPOINTS_FROZEN')


if __name__=='__main__':main()
