"""Archive the original natural-enclosure certificate after equal-budget comparison.

No centered enclosure invocation is needed; preserve it as an unpromoted experiment.
"""
import argparse
import json
from pathlib import Path

from lab.piano_handoff_trial import archive,put


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    root=Path('artifacts/realism')
    paired=root/'piano_pad_enclosure_20261015_iteration28_comparison_v1'
    experiment=root/'piano_moving_arrival_20261015_iteration28_onset_reach_centered_v1'
    x=json.loads((paired/'NATURAL.json').read_text())
    centered=json.loads((experiment/'LEAD_0.001.json').read_text())
    assert x==centered,'same-budget results must match in full, not just status'
    assert x['status']=='certified_infeasible' and x['excluded_leaves']==8391 and x['unresolved_leaves']==0
    a.out.mkdir(parents=True,exist_ok=False)
    put(a.out/'LEAD_0.001.json',x)
    put(a.out/'TARGET.json',json.loads((experiment/'TARGET.json').read_text()))
    put(a.out/'SUMMARY.json',dict(status='reported',classifier_status=x['status'],
        evaluated_cells=x['evaluated_cells'],excluded_leaves=x['excluded_leaves'],
        unresolved_leaves=x['unresolved_leaves'],pad_enclosure='original_natural',
        centered_experiment_promoted=False,same_budget_result_identical=True,
        endpoint_conditional=True,threshold_acoustically_calibrated=False,
        physical_note_on_certified=False,performance_accepted=False))
    archive(a.out,[paired/'SOURCES.json',paired/'NATURAL.json',paired/'SUMMARY.json',
        experiment/'TARGET.json',Path(__file__)])
    print('ORIGINAL_PAD_ENDPOINT_CERTIFICATE_ARCHIVED',x['status'],x['excluded_leaves'])


if __name__=='__main__':main()
