"""Inspect one executed pass-A problem, keeping the original objective frozen."""
import json
from pathlib import Path
from lab.piano_random_probe import configure_draft, load_piece, ROOT, piano, np
from blockout.rig.hand import HandRig


def main():
    configure_draft()
    notes, options = load_piece(ROOT/'examples/piano/knights_suite.mid')
    score = piano.compile_score(notes, preserve_source_holds=True)
    plan = piano.prepare_plan(compiled_score=score, fps=24, start=306.5, dur=1.5,
                              physical_warmup=True, **options)
    frame_solve, hand_solve = piano._solve_frame, HandRig.solve
    context = {}
    class Captured(Exception):
        pass

    def inspect(self, ref_rot, ref_pos, targets, weights, prev=None, env=None,
                forearm=None, iters=12, W=None, last=None, fix_root=False):
        result = hand_solve(self, ref_rot, ref_pos, targets, weights, prev=prev,
            env=env, forearm=forearm, iters=iters, W=W, last=last, fix_root=fix_root)
        if context.get('j') != 60 or context.get('fixed') or targets[4][0] < .4:
            return result
        w = {**dict(comfort=4e-5, couple=5e-5, root_pos=.5, root_rot=2e-4, wrist=1e-3, env=1.), **W}
        w = self._contact_weights(w, weights)
        x = np.r_[ref_pos, np.zeros(3), self.q_rest] if prev is None else np.array(prev, float)
        if prev is not None:
            x[:3] = .5*x[:3]+.5*np.array(ref_pos)
            x[3:6] *= .5
        qlo,qhi = self._motion_bounds(x,w)
        lo,hi = np.r_[np.full(6,-np.inf),qlo],np.r_[np.full(6,np.inf),qhi]
        if w.get('root_bounds') is not None:
            lo[:3],hi[:3] = w['root_bounds']
        if w.get('root_rotation_bounds') is not None:
            lo[3:6],hi[3:6] = w['root_rotation_bounds']
        ml,mh = self._translation_bounds(w)
        lo[:3],hi[:3] = np.maximum(lo[:3],ml),np.minimum(hi[:3],mh)
        x = np.clip(x,lo,hi)
        args = ref_rot,ref_pos,targets,weights,env,forearm,w,last
        r,_ = self.residuals(x,*args)
        free = np.flatnonzero(lo<hi)
        J=np.empty((len(r),len(free)))
        for k,i in enumerate(free):
            dx=x.copy();h=1e-5 if dx[i]+1e-5<=hi[i] else -1e-5;dx[i]+=h
            J[:,k]=(self.residuals(dx,*args)[0]-r)/h
        A=J.T@J;g=J.T@r
        step=np.zeros(len(x));step[free]=np.linalg.solve(A+1e-3*np.diag(np.diag(A)+1e-9),-g)
        costs=[]
        for fraction in (1.,.5,.25,.125,.0625,.03125,.015625):
            trial=np.clip(x+fraction*step,lo,hi)
            residual,_=self.residuals(trial,*args)
            costs.append(dict(fraction=fraction,cost=float(residual@residual),root=trial[:3].tolist()))
        xb=result[0];rb,_=self.residuals(xb,*args)
        out=dict(j=60,source_time=307.,hand='R',scope='first right-hand pass-A call at selected frame',
            ref_pos=np.asarray(ref_pos).tolist(),initial=x.tolist(),baseline=xb.tolist(),
            target=np.asarray(targets).tolist(),weights=[np.asarray(v).tolist() for v in weights],
            initial_cost=float(r@r),baseline_cost=float(rb@rb),
            baseline_misses_mm=[None if v is None else 1000*v for v in result[2]],
            root_gradient=g[:3].tolist(),full_step=step.tolist(),cost_along_projected_step=costs,
            lower=lo.tolist(),upper=hi.tolist())
        path=ROOT/'artifacts/realism/contact_trace_307_optimizer.json'
        path.write_text(json.dumps(out,indent=2));print(json.dumps(out),flush=True)
        raise Captured

    def frame(hands,j,*args,**kwargs):
        context.update(j=j,fixed=kwargs.get('roots') is not None)
        return frame_solve(hands,j,*args,**kwargs)
    piano._solve_frame,HandRig.solve=frame,inspect
    try:
        piano.solve_plan(plan)
    except Captured:
        print('FROZEN_OPTIMIZER_CAPTURE_COMPLETE')
    finally:
        piano._solve_frame,HandRig.solve=frame_solve,hand_solve


if __name__ == '__main__':
    main()
