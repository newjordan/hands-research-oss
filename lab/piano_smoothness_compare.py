"""Pairwise, unit-separated smoothing comparison; no grace/pass threshold.

Consumes explicit saved candidates and independently reported motion diagnostics.
Never changes musical clocks, classifiers, or physical thresholds. A smoother
candidate is NOT eligible unless its unchanged continuous safety result certifies.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from lab.piano_motion_grades import metrics
from lab.piano_handoff_trial import put


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def summary(candidate):
    c=json.loads(candidate.read_text());m=metrics(c)
    return dict(candidate=str(candidate),sha256=sha(candidate),horizon=[c['times'][0],c['times'][-1]],
        joint_peak_speed_rad_s=max(m['peaks']['speed'][3:]),
        joint_peak_acceleration_rad_s2=max(m['peaks']['acceleration'][3:]),
        joint_peak_jerk_rad_s3=max(m['peaks']['jerk'][3:]),
        joint_maximum_jerk_jump_rad_s3=max(m['maximum_jerk_jump_by_coordinate'][3:]),
        joint_total_integrated_squared_jerk_rad2_s5=sum(m['integrated_squared_jerk'][3:]),
        wrist_total_integrated_squared_jerk_m2_s5=sum(m['integrated_squared_jerk'][:3]),
        grace_calibrated=False,performance_accepted=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--candidate',type=Path,nargs='+',required=True)
    ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    rows=[summary(p)for p in a.candidate]
    put(a.out,dict(schema='piano-pairwise-smoothness-diagnostics/v1',status='reported',candidates=rows,
        ranking_is_safety_admission=False,perceptual_grace_calibrated=False))
    print('SMOOTHNESS_DIAGNOSTICS',json.dumps(rows))


if __name__=='__main__':main()
