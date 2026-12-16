"""Measure saved free-terminal endpoint viability, with separate Decimal replay."""
import argparse
from decimal import Decimal, localcontext
from fractions import Fraction
import json
from pathlib import Path

from blockout.rig.endpoint_braking import rest_endpoint_future
from lab.piano_normal_contact_trial import put, sha


def run(bundle, out):
    if out.exists():raise FileExistsError(out)
    data=json.loads((bundle/'INPUT.json').read_text())
    candidates=json.loads((bundle/'PROPOSALS.json').read_text())
    proposal=next(x for x in candidates if x['name']=='actual_rest_free')
    # Duty is unchanged from the existing source protocol/score, no new time cap.
    from lab.piano_pose_slack_trial import graph_from_protocol
    from lab.piano_contact_pose_trial import PROTOCOL
    graph=graph_from_protocol(json.loads(PROTOCOL.read_text()))
    duty=graph.by_id[15]
    future=Fraction(duty.end)-Fraction(duty.start)
    rows=[]
    for j in range(3,7):
        q0=Fraction(data['reference'][j]);q1=Fraction(proposal['target_coordinates'][j])
        A=Fraction(data['limits']['acceleration'][j]);T=Fraction(proposal['duration'])
        lower=Fraction(data['limits']['lower'][j]);upper=Fraction(data['limits']['upper'][j])
        grade=rest_endpoint_future(q0,q1,lower,upper,A,T,future)
        # Separate 80-digit Decimal calculation of the stronger double-integrator
        # bound from the integrated terminal-velocity tent. No helper invocation.
        with localcontext() as ctx:
            ctx.prec=80
            def dec(x):return Decimal(x.numerator)/Decimal(x.denominator)
            D=abs(q1-q0);b=dec(A)*dec(T)-(2*dec(A)*(dec(A)*dec(T)**2-2*dec(D))).sqrt()
            h=min(dec(future),max(Decimal(0),b/dec(A)))
            remaining=q1-lower if q1<q0 else upper-q1
            margin=dec(remaining)-b*h+dec(A)*h*h/2
            def unraw(d):return Fraction(d['numerator'],d['denominator'])
            if b<dec(unraw(grade['terminal_directional_velocity_lower']))-Decimal('1e-70'):
                raise ValueError('strong velocity bound weaker than rational bound')
            if grade['status']=='certified_infeasible' and not margin<0:
                raise ValueError('independent future exclusion mismatch')
        rows.append(dict(coordinate=j,grade=grade,
            exact_margin_rad=float(unraw(grade['future_position_margin'])),
            decimal_terminal_velocity_lower_rad_s=str(b),
            decimal_future_margin_rad=str(margin)))
    hashes=json.loads((bundle/'SOURCES.json').read_text())
    if any(sha(Path(n))!=h for n,h in hashes.items()):raise ValueError('original source changed')
    refs={str(p):sha(p) for p in bundle.glob('*.json')}
    refs.update({str(p):sha(p) for p in [Path(__file__),Path('blockout/rig/endpoint_braking.py')]})
    out.mkdir(parents=True)
    result=dict(schema='saved-endpoint-braking-research/v1',rows=rows,
        source_binding_checks=len(hashes),source_mismatches=0,
        independently_excluded_coordinates=[r['coordinate'] for r in rows if r['grade']['status']=='certified_infeasible'],
        future_duration_s=float(future),all_rest_free_endpoints_excluded=False,
        static_entry_velocity_is_hypothesis=True,physical_contact_trajectory_proven=False,
        performance_accepted=False,bindings=refs)
    put(out/'RESULT.json',result)
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--bundle',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    run(args.bundle,args.out)
