"""Floating-point polynomial-extrema audit of serialized selected-joint bounds.

Checks derivative roots, not just time samples. Numeric polynomial roots are an
engineering audit, not interval-arithmetic certification or skin CCD.
"""
import json, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from scipy.interpolate import PPoly
from numpy.polynomial import Polynomial as Poly
from blockout.rig.coordinated_free_path import CoordinatedFreePath
from lab.free_thumb_transfer import SOURCE, init
from lab.coordinated_free_trial import OUT
from lab.native_joint_path_trial import publish, sha


def main():
    source=json.loads(SOURCE.read_text());init(source)
    from lab import free_thumb_transfer as t
    rows=[]
    for kind in ('thumb','coordinated'):
        d=json.loads((OUT/kind/'PATH.json').read_text());p=CoordinatedFreePath(source,t.WORKER[1],digits=tuple(d['digits']));offset=np.array(d['offset_rad'])
        if p.spline.c.tolist()!=d['spline_coefficients']:raise ValueError('Descriptor mismatch')
        breaks=sorted({float(v) for v in p.spline.t if 61<=v<=73}|{61.,64.,70.,73.})
        for col,index in enumerate(p.indices):
            pp=PPoly.from_spline((p.spline.t,p.spline.c[:,col],p.spline.k))
            extrema=[]
            for a,b in zip(breaks,breaks[1:]):
                span=int(np.searchsorted(pp.x,a,side='right')-1)
                local=Poly(pp.c[:,span][::-1])(Poly([a-pp.x[span],1.]))
                if b<=64:
                    x=Poly([(a-61)/3,1/3]);gate=10*x**3-15*x**4+6*x**5
                elif a>=70:
                    x=Poly([(73-a)/3,-1/3]);gate=10*x**3-15*x**4+6*x**5
                else:gate=Poly([1.])
                joint=local+offset[col]*gate
                roots=joint.deriv().roots()
                candidates=[0.,b-a]+[float(r.real) for r in roots if abs(r.imag)<1e-9 and 0<r.real<b-a]
                extrema.extend((a+u,float(joint(u))) for u in candidates)
            lo=min(extrema,key=lambda q:q[1]);hi=max(extrema,key=lambda q:q[1]);r=p.rig
            rows.append(dict(treatment=kind,joint_index=int(index),minimum_rad=lo[1],minimum_site=lo[0],maximum_rad=hi[1],maximum_site=hi[0],anatomical_lower_rad=float(r.lo[index]),anatomical_upper_rad=float(r.hi[index]),within_native_bounds=bool(lo[1]>=r.lo[index]-1e-9 and hi[1]<=r.hi[index]+1e-9)))
    result=dict(status='reported',records=rows,all_selected_joints_within_bounds=all(r['within_native_bounds'] for r in rows),input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (SOURCE,OUT/'thumb/PATH.json',OUT/'coordinated/PATH.json',Path(__file__))},scope='Floating-point degree5 polynomial derivative roots across spline/gate spans, not formal interval certification or whole-hand trajectory/geometry proof.',performance_accepted=False)
    publish(OUT/'POLYNOMIAL_BOUNDS.json',result)
    print('POLYNOMIAL_EXTREMA_BOUND_AUDIT',result['all_selected_joints_within_bounds'])


if __name__=='__main__':main()
