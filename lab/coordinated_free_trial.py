"""Coordinated free thumb+middle, actual C2 joint evaluation, fixed working bass.

Matched ablation: thumb-only/C2 vs thumb+middle/C2; source saved replay control.
No key, duty, wrist, arm, scale or physical clock is relaxed. This deliberately
isolates free-digit clearance, not repair of pre-existing failed bass actuation.
"""
import argparse, copy, json, os, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
import numpy as np
from scipy.optimize import least_squares
from blockout.rig.coordinated_free_path import CoordinatedFreePath, joint_vector, correction_gate
from blockout.rig.skin_pair_constraints import SkinPairConstraints
from blockout.piano_geometry import scene_from_animation, triangle_box_margin
from lab.skin_audit import quad_triangles
from lab.free_thumb_transfer import SOURCE, protected, init
from lab.native_joint_path_audit import evaluate_vertices, summarize
from lab.native_joint_path_trial import publish, sha
OUT=ROOT/'artifacts/realism/coordinated_free_20261014'

class Problem:
    def __init__(self, source, digits):
        init(source)
        from lab import free_thumb_transfer as t
        self.rigs,self.skin,self.surface=t.WORKER[1:]
        self.rig=self.rigs['L'];self.source=source
        self.path=CoordinatedFreePath(source,self.rigs,digits=digits)
        self.op,self.faces=self.surface;self.triangles=quad_triangles(self.faces)
        self.sites=np.arange(62.,72.0001,1.).tolist()
        weights=np.asarray(self.op@self.skin.weights)
        bones=[i for b,i in self.skin.bone_index.items() if any(b.startswith(f'finger{d}-') or b==f'metacarpal{d}' for d in digits)]
        self.moving=weights[:,bones].sum(1)>1e-9
        self.near={s:set() for s in self.sites};self.contacts={s:set() for s in self.sites}
        self.pairs={s:SkinPairConstraints(self.op,self.faces,1e-5,'complete_interior') for s in self.sites}
        self.scenes={s:scene_from_animation(source,self.path.source_frame(s),music_desk=True) for s in self.sites}
        for s in np.arange(61,73.00001,.125):
            duties=protected(source,self.path.source_frame(float(s)),'L')
            if any(d['digit'] is None or d['digit'] in digits for d in duties):
                raise ValueError('Original source obligation prohibits selected free motion')
        # Sampled bounds are proposal limits only; independent audit checks anatomy.
        sites=np.arange(61,73.00001,.125);g=np.array([correction_gate(s) for s in sites]);active=g>0
        q=np.array([self.path.spline(s) for s in sites])[active];g=g[active,None]
        self.lo=np.maximum(-np.deg2rad(25),np.max((self.rig.lo[self.path.indices]-q)/g,axis=0))
        self.hi=np.minimum(np.deg2rad(25),np.min((self.rig.hi[self.path.indices]-q)/g,axis=0))
        self.cache={}
    def geometry(self,z):
        if 'z' in self.cache and np.array_equal(z,self.cache['z']):return self.cache['sites']
        rows={}
        for s in self.sites:
            f=self.path.at(s,z);base=self.skin.from_frame(f['hands']['L']);rows[s]=(f,base,np.asarray(self.op@base))
        self.cache=dict(z=z.copy(),sites=rows);return rows
    def update(self,z):
        for s,(_,base,v) in self.geometry(z).items():
            scene=self.scenes[s];d,_=scene.closest(v)
            self.near[s].update(np.flatnonzero((d<.003)&self.moving).tolist())
            for b,ids in scene.triangle_contacts(v,self.triangles):
                for ti in ids:
                    if self.moving[self.triangles[ti]].any():self.contacts[s].add((int(b),int(ti)))
            p=self.pairs[s];p.update(v)
            p.pairs={k for k in p.pairs if self.moving[p.triangles[k[0]][[k[1],k[2]]]].any()}
            p.incident.intersection_update(p.pairs);p.build()
        self.vertex_stencils={s:self.op[sorted(v)] for s,v in self.near.items()}
        self.box_stencils={s:{b:self.op[self.triangles[[ti for bb,ti in sorted(ps) if bb==b]].ravel()] for b in sorted({bb for bb,ti in ps})} for s,ps in self.contacts.items()}
    def residual(self,z):
        r=[]
        for s,(_,base,v) in self.geometry(z).items():
            scene=self.scenes[s];st=self.vertex_stencils[s]
            if st.shape[0]:
                d,_=scene.closest(st@base);r.append(np.minimum(1000*(d-1e-5),0.))
            r.append(np.minimum(1000*self.pairs[s].evaluate(base),0.))
            for box,stencil in self.box_stencils[s].items():
                tri=(stencil@base).reshape(-1,3,3);local=(tri-scene.origins[box])@scene.rotations[box]
                r.append(np.minimum(1000*(triangle_box_margin(local,scene.lower[box],scene.upper[box])-1e-5),0.))
        return np.r_[100*np.concatenate(r),.03*z/np.deg2rad(10)]


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--digits',choices=['thumb','coordinated'],default='coordinated');args=parser.parse_args()
    digits=(1,) if args.digits=='thumb' else (1,3)
    folder=OUT/args.digits;folder.mkdir(parents=True,exist_ok=True)
    source=json.loads(SOURCE.read_text());p=Problem(source,digits)
    pins={str(x.relative_to(ROOT)):sha(x) for x in (SOURCE,Path(__file__),ROOT/'blockout/rig/coordinated_free_path.py',ROOT/'blockout/rig/skin_pair_constraints.py')}
    publish(folder/'PROTOCOL.json',dict(status='reported',source=str(SOURCE.relative_to(ROOT)),input_sha256=pins,
        source_sites=[60,74],splice_sites=[61,73],solve_sites=p.sites,independent_audit_sites='60..74 step .25',
        digits=list(digits),max_offset_degrees=25,passes=3,max_nfev=70,
        interpolant='quintic source-interpolating spline with incoming/outgoing linear-source velocity and zero acceleration; quintic gated offset',
        invariants='all RH/body/root/wrist/key/ledger/clock unchanged; all nonselected digit angles unchanged',
        scope='Selected FREE digits only; fixed working little finger. Joint C2, not full-skin C2/force/comfort/continuous-clearance acceptance',performance_accepted=False))
    z=np.zeros(len(p.path.indices));history=[]
    for k in range(3):
        started=time.monotonic();p.update(z)
        opt=least_squares(p.residual,z,bounds=(p.lo,p.hi),max_nfev=70,x_scale=.1,ftol=1e-9,xtol=1e-9,gtol=1e-9);z=opt.x
        rows=[]
        for s,(f,b,v) in p.geometry(z).items():rows.append(dict(site=s,**evaluate_vertices(source,f,'L',v,p.skin,p.surface)))
        h=dict(pass_index=k,seconds=time.monotonic()-started,nfev=opt.nfev,offset_degrees=np.rad2deg(z).tolist(),summary=summarize(rows),records=rows)
        history.append(h);publish(folder/f'PASS_{k}.json',h);print(json.dumps({x:h[x] for x in ('pass_index','seconds','nfev','offset_degrees','summary')}),flush=True)
    publish(folder/'PATH.json',dict(status='reported',source_sha256=sha(SOURCE),**p.path.descriptor(z)))
    a=copy.deepcopy(source);a.pop('qa',None);a['frames']=[p.path.at(float(i),z) for i in range(len(a['frames']))]
    a['review_scope']=dict(status='reported',evaluator='PATH.json required for off-grid C2; do not claim linear saved replay C2',performance_accepted=False)
    publish(folder/'native.anim.json',a)
    if any(sha(ROOT/x)!=h for x,h in pins.items()):raise ValueError('Frozen input changed')
    print('COORDINATED_FREE_PATH_PROPOSED; INDEPENDENT_AUDIT_REQUIRED',flush=True)
if __name__=='__main__':main()
