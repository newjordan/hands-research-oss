"""Explain the legacy interior-window conflict count versus full source holds.

An auxiliary scope comparison, not a continuous proof or performance gate.
Reuses the legacy function verbatim to retain its original rounding policy.
"""
import argparse
from fractions import Fraction as F
import hashlib
from itertools import combinations
import json
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.piano_probe_audit import incoming_holds


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    base = ROOT/'artifacts/realism/piano_rough_60s_20261015_strict'
    inputs = [base/'performance.anim.json',base/'notes.json',base/'CONTACT_AUDIT.json',
              Path(__file__).resolve(),ROOT/'lab/piano_probe_audit.py']
    pins = {str(p.relative_to(ROOT)):sha(p) for p in inputs}
    animation=json.loads(inputs[0].read_text())
    notes=[SimpleNamespace(start=a,end=b,pitch=p) for a,b,p,_,_ in json.loads(inputs[1].read_text())]
    saved=json.loads(inputs[2].read_text())['overlapping_score_holds']
    legacy=incoming_holds(animation,notes)
    if legacy != saved:
        raise ValueError('legacy scope no longer reproduces frozen audit')
    holds=[]
    for r in animation['key_action_ledger']['records']:
        n=r['source'];digit=r['scheduled_actions'][0]['finger']
        holds.append((F(n['start']),F(n['end']),r['hand'],digit,n['pitch']))
    full,interior,removed=[],[],[]
    for i,frame in enumerate(animation['frames']):
        t=F(animation['start']+frame['t'])
        active=[h for h in holds if h[0] <= t < h[1]]
        # Exactly the legacy binary64 endpoint construction, including <= end.
        inside=[h for h in active if
            F(float(h[0])+min(.080,max(float(h[1])-float(h[0]),0.)*.25)) <= t <=
            F(float(h[1])-min(.040,max(float(h[1])-float(h[0]),0.)*.10))]
        def conflicting(hh):
            return any(a[2:4]==b[2:4] and a[4]!=b[4] for a,b in combinations(hh,2))
        if conflicting(active):full.append(i)
        if conflicting(inside):interior.append(i)
        if conflicting(active) and not conflicting(inside):removed.append(i)
    if len(interior)!=saved['frames_with_incompatible_same_finger_holds']:
        raise ValueError('assignment-by-ID cannot reproduce trimmed legacy conflict count')
    for key,digest in pins.items():
        if sha(ROOT/key)!=digest:raise ValueError('input drift')
    output=dict(schema='source-hold-scope-comparison/v1',status='reported',input_sha256=pins,
        legacy_saved_and_replayed_equal=True,legacy_full_function_replayed=True,
        full_source_conflict_frames=len(full),legacy_interior_conflict_frames=len(interior),
        excluded_boundary_conflict_frames=len(removed),excluded_boundary_frame_indices=removed,
        difference_explanation='legacy excludes first min(80ms,25%) and last min(40ms,10%) of each source hold',
        scope='24fps sample comparison ONLY; continuous proof is the separate exact replay',
        performance_accepted=False,rig_promoted=False)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x') as f:
        json.dump(output,f,indent=2);f.write('\n')
    print(json.dumps({k:v for k,v in output.items() if k not in ('input_sha256','excluded_boundary_frame_indices')},indent=2))
    print('LEGACY_SCOPE_REPRODUCED; SOURCE_BOUNDARIES_RETAINED_IN_NEW_GRADE')


if __name__=='__main__':main()
