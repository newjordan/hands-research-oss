"""Opposite-hypothesis probe: is the one-degree contact trust locally infeasible?

A linearized full-path constraint problem is ONLY a diagnostic, not an exported
playing candidate or nonlinear feasibility proof. Writes a separate immutable
report; leaves the nonlinear candidate and all input reports untouched.
"""
import json, os, sys, time
from pathlib import Path
for name in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[name]='1'
os.environ['HAND_SCALE']='.7284'
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from scipy.interpolate import BSpline
from scipy.optimize import linprog
from blockout.rig.contact_spline import ContactJointSpline
from blockout.rig.coordinated_free_path import joint_vector
from blockout.rig.hand import HandRig
from lab.contact_spline_trial import FOLDER_OUT, SOURCE, seeds, sites, MaterialSlacks
from lab.native_joint_path_trial import publish,sha


def main():
    tick=time.monotonic()
    source=json.loads(SOURCE.read_text());rig=HandRig('L');restored=seeds(source)
    inputpath=FOLDER_OUT/'unconstrained.PATH.json'
    path=ContactJointSpline.from_descriptor(json.loads(inputpath.read_text()))
    audit=json.loads((FOLDER_OUT/'unconstrained.AUDIT.json').read_text())
    times=np.array([source['frames'][i]['t'] for i in sites()])
    values=np.array([joint_vector(rig,restored[i]['hands']['L']) for i in sites()])
    ct=np.array([r['t'] for r in audit['records']])
    oracle=MaterialSlacks(source,rig,restored);oracle.configure(path,ct,audit['records'])
    q=path.at(ct);f=np.array([oracle(float(t),v) for t,v in zip(ct,q)])
    jac=np.empty((len(ct),f.shape[1],q.shape[1]));eps=1e-6
    for i,(t,v) in enumerate(zip(ct,q)):
        for j in range(len(v)):
            perturbed=v.copy();perturbed[j]+=eps
            jac[i,:,j]=(oracle(float(t),perturbed)-f[i])/eps
    n,d=path.coefficients.shape
    basis=BSpline(path.knots,np.eye(n),3,extrapolate=False)
    A=basis(ct)[:,1:-1];B=basis(times)[:,1:-1]
    G=np.einsum('ij,ikd->ikjd',A,jac).reshape(len(ct)*f.shape[1],(n-2)*d)
    M=np.kron(B,np.eye(d));position=path.at(times)-values
    bound=np.deg2rad(1.)
    # A common nonnegative millimetre relaxation gives a direct feasibility
    # diagnostic and avoids interpreting a solver stall as anatomical impossibility.
    matrices=np.r_[-G,M,-M]
    rhs=np.r_[f.ravel(),(bound-position).ravel(),(bound+position).ravel()]
    slack_column=np.r_[-np.ones(f.size),np.zeros(2*M.shape[0])]
    lhs=np.c_[matrices,slack_column]
    objective=np.r_[np.zeros((n-2)*d),1.]
    coeff=path.coefficients[1:-1]
    bounds=list(zip((rig.lo-coeff).ravel(),(rig.hi-coeff).ravel()))+[(0,None)]
    result=linprog(objective,A_ub=lhs,b_ub=rhs,bounds=bounds,method='highs')
    report=dict(schema='contact-spline-linearized-feasibility/v1',status='reported',
        source_sha256=sha(SOURCE),path_sha256=sha(inputpath),sites=len(ct),
        solver_success=bool(result.success),solver_message=result.message,
        initial_minimum_slack_mm=float(f.min()),native_trust_degrees=1.,
        smallest_linearized_common_relaxation_mm=float(result.x[-1]) if result.success else None,
        local_linearized_infeasibility_evidence=bool(result.success and result.x[-1]>1e-6),
        nonlinear_feasibility_certified=False,performance_accepted=False,
        scope='Opposite-hypothesis diagnostic only; a zero relaxation does not prove nonlinear feasibility',
        seconds=time.monotonic()-tick)
    publish(FOLDER_OUT/'LINEARIZED_FEASIBILITY.json',report)
    print(json.dumps(report,indent=2),flush=True)


if __name__=='__main__':main()
