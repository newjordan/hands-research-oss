"""Independent native/emitter diagnostics for the rest-start exclusion experiment.

No interval FK or reach classifier is called. Sampling is diagnostic only.
The Decimal radius check validates the serialized coordinate-envelope receipt;
continuous exclusion still depends on the separately reviewed interval program.
"""
import argparse
from collections import Counter
from decimal import Decimal, localcontext
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

import numpy as np

from blockout import piano
from blockout.contact import key_depth
from lab.piano_pose_slack_trial import graph_from_protocol
from lab.piano_thumb_path_evidence import power_coeff, value, derivative


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--candidate', required=True, type=Path)
    args = ap.parse_args(); b = args.candidate
    load = lambda p: json.loads(p.read_text())
    out = b/'INDEPENDENT.json'
    if out.exists():
        raise ValueError('refuse replacement: '+str(out))
    hashes = load(b/'SOURCES.json')
    for name, digest in hashes.items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest() == digest, name
        assert hashlib.sha256((b/'sources'/digest).read_bytes()).hexdigest() == digest, name
    root = Path('artifacts/realism')
    saved = root/'piano_thumb_entry_20261015_iteration24_v4/CANDIDATE.json'
    protocol = root/'piano_potential_matrix_20261015_burgmuller_grid/PROTOCOL.json'
    c = load(saved); g = graph_from_protocol(load(protocol))
    q0 = np.array(c['coordinates'][-1]); target = np.array(load(b/'ENDPOINT_SEARCH.json')['survivors'][0]['q'])
    assert not np.any(c['velocities'][-1])
    assert not np.any(c['accelerations'][-1])
    ids = list(range(3+g.rig.sl[1],3+g.rig.sl[2]))
    locked = [j for j in range(len(q0)) if j not in ids]
    assert target[locked].tobytes() == q0[locked].tobytes()
    rng = np.random.default_rng(26015)
    checked = 0; failures = Counter(); diagnostic = []
    def emit(q, act):
        nonlocal checked
        x = np.r_[q[:3], np.zeros(3), q[3:]]
        rr,rp,points = g.rig.points(x,g.rotation)
        pads = g.rig.effectors(points,g.rig._rots)
        active = [a is not None for a in act]
        solved = {g.side:(x,rr,rp,points,active,pads,q[:3],[0.]*5)}
        depths,_ = piano._solved_key_depth({g.side:dict(act=[act])},0,solved,g.keyboard)
        for f,a in enumerate(act):
            if a is not None:
                native = key_depth(a[0],pads[f],g.keyboard,piano.KEY_TRAVEL)
                expected = native if native > .01 else 0.
                assert abs(depths.get(a[0],0.)-expected)<1e-14
        checked += 1
        return depths,pads
    def envelope(item):
        # Independent high-precision evaluation, not binary64 subtraction of times.
        with localcontext() as ctx:
            ctx.prec = 80
            D = Decimal.from_float
            h = D(item['end'])-D(item['start'])
            for j in ids:
                V,A = D(float(g.limits.speed[j])),D(float(g.limits.acceleration[j]))
                radius = A*h*h/2 if h <= V/A else V*h-V*V/(2*A)
                lo = max(D(float(g.limits.lower[j])),D(float(q0[j]))-radius)
                hi = min(D(float(g.limits.upper[j])),D(float(q0[j]))+radius)
                assert D(item['initial_box'][j][0]) <= lo <= hi <= D(item['initial_box'][j][1])
    act = [(69,g.keyboard[69]['x'],g.keyboard[69]['top']),
           (71,g.keyboard[71]['x'],g.keyboard[71]['top']),None,None,None]
    with patch.object(piano,'_rig',return_value=g.rig),patch.object(piano,'STRICT_KEY_CONTACT',True),patch.object(piano,'PLAYING_POSTURE',True):
        cases = [load(b/'REACH.json')]+load(b/'LEAD_SWEEP.json')
        for case_index,item in enumerate(cases):
            envelope(item)
            if item['status'] != 'certified_infeasible':
                diagnostic.append(dict(start=item['start'],end=item['end'],status='unresolved_not_sampled_as_proof'))
                continue
            box = np.array(item['initial_box']); lo,hi = box[:,0],box[:,1]
            n = 4096 if case_index == 0 else 512
            fractions = rng.uniform(0,1,(n,len(ids)))
            corners = np.array([[float((k>>j)&1) for j in range(len(ids))] for k in range(1<<len(ids))])
            fractions = np.vstack([fractions,corners])
            contacts = 0; maxdepth = 0.; maxz = -float('inf'); minz = float('inf'); miny = float('inf')
            for u in fractions:
                q = q0.copy(); q[ids] = lo[ids]+(hi[ids]-lo[ids])*u
                depths,pads = emit(q,act)
                p = pads[1]; key = g.keyboard[71]
                ylo,yhi = g.piano.hitpad(71,1,False)
                L = np.clip((key['y0']+key['l']-p[1])/key['l'],0.,1.)
                # Intentionally only necessary y and upper-height conditions,
                # independent of the interval classifier's support hull.
                contact_possible = ylo <= p[1] <= yhi and p[2] <= key['top']-.8*.010*L+1e-9
                contacts += bool(contact_possible)
                maxdepth = max(maxdepth,depths.get(71,0.)); minz=min(minz,float(p[2]));maxz=max(maxz,float(p[2]));miny=min(miny,float(p[1]))
            if contacts:
                failures['sample_inside_excluded_contact'] += contacts
            diagnostic.append(dict(start=item['start'],end=item['end'],poses=len(fractions),
                contact_necessary_condition_survivors=contacts,maximum_index_emitted_depth=maxdepth,
                minimum_index_pad_y=miny,minimum_index_pad_z=minz,maximum_index_pad_z=maxz))
        reasons = g.geometry_reasons(g.by_id[16].start,target,((15,0),(16,1)),((15,0),(16,1)))
        assert not reasons, reasons
        depths,pads = emit(target,act)
        assert set(depths)=={69,71} and min(depths.values())>=g.spec.minimum_hold_depth,depths
        target_depths = dict(depths)
        h = g.by_id[16].start-c['times'][-1]
        zero = np.zeros(len(q0)); power=power_coeff(q0,zero,zero,target,zero,zero,h)
        dp=derivative(power)/h; ddp=derivative(dp)/h
        speed=float(max(abs(value(dp,.5))))
        accel=float(max(abs(value(ddp,(3-np.sqrt(3))/6))))
        assert speed>g.spec.joint_speed and accel>g.spec.joint_acceleration
        assert load(b/'RUSHED_SPLICE_KINEMATICS.json')['status']=='witnessed_violation'
        assert load(b/'BUDGET.json')['status']=='unresolved'
        assert load(b/'ENDPOINT_CERTIFICATE.json')['status']=='certified'
    result = dict(status='reported',native_emitter_pose_evaluations=checked,
        failures=dict(failures),diagnostics=diagnostic,static_target_emitted_depths=target_depths,
        rushed_quintic_peak_speed=speed,rushed_quintic_peak_acceleration=accel,
        source_hashes_checked=len(hashes),decimal_endpoint_box_check=True,
        final_saved_jets_verified_zero=True,locked_target_coordinates_bit_identical=True,
        source_manifest_sha256=hashlib.sha256((b/'SOURCES.json').read_bytes()).hexdigest(),
        independent_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        saved_candidate_sha256=hashlib.sha256(saved.read_bytes()).hexdigest(),
        dense_replay_is_certificate=False,full_handoff_certified=False,performance_accepted=False)
    assert not failures,failures
    with out.open('x') as f:
        json.dump(result,f,indent=2,allow_nan=False); f.write('\n')
    print('INDEPENDENT',json.dumps(result),flush=True)


if __name__ == '__main__':
    main()
