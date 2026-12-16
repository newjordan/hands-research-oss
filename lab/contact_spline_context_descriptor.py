"""Emit the opt-in smooth-context evaluator descriptor after original samples.

No default animation controller consumes this descriptor. It defines original
source frame interval and cubic context algorithm, not accepted geometry.
"""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.contact_spline_context_trial import OUT
from lab.contact_spline_trial import SOURCE,FOLDER_OUT
from lab.native_joint_path_trial import publish,sha


def main():
    descriptor=dict(schema='source-context-spline/v1',status='reported',
        source=SOURCE.relative_to(ROOT).as_posix(),source_sha256=sha(SOURCE),
        source_frames=list(range(60,75)),interpolation='CubicSpline not-a-knot; relative SO3 rotvec chart; exact two-bone elbow',
        joint_path=(FOLDER_OUT/'constrained0.PATH.json').relative_to(ROOT).as_posix(),
        joint_path_sha256=sha(FOLDER_OUT/'constrained0.PATH.json'),
        hand_scale=.7284,source_native_context_exact=True,off_grid_context_changed=True,
        external_joins_C2=False,continuous_clearance_certified=False,
        performance_accepted=False,default_changed=False)
    publish(OUT/'PATH.json',descriptor)


if __name__=='__main__':main()
