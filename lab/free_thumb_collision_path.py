"""Four-DOF collision-aware thumb path, fixed working fingers and source guards.

One bounded joint offset follows an analytic C2 plateau in the long source-free
Chopin gap. Optimizer witnesses are NOT accepted as collision/contact proof.
Independent fresh sites, actual Blender, and original held actions are required.
"""
import copy,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
os.environ['HAND_SCALE']='.7284'
import numpy as np
from scipy.optimize import least_squares
from blockout.rig.skin_pair_constraints import SkinPairConstraints
from blockout.piano_geometry import scene_from_animation,triangle_box_margin
from lab.skin_audit import quad_triangles
from lab.free_thumb_transfer import SOURCE,FOLDER,init,at,protected
from lab.native_joint_path_trial import publish,sha
OUT=FOLDER/'collision_path'


def context(source,site,rig):
    from lab import free_thumb_transfer as t
    return at(source,float(site/source['fps']),0.,t.WORKER[1])[0]


def joint_vector(rig,h):
    return np.asarray([h['angles'][b][d] for ch in rig.chains for b,d,*_ in ch.dofs],float)


def invariants(f,g,rig):
    h,o=g['hands']['L'],f['hands']['L']
    if not (g['hands']['R']==f['hands']['R'] and g['body']==f['body'] and g['keys']==f['keys']
            and h['root']==o['root'] and h['wrist']==o['wrist']
            and np.max(abs(joint_vector(rig,h)[4:]-joint_vector(rig,o)[4:]))<=1e-14):
        raise AssertionError('Non-thumb state changed')
    return True


def s5(x):return x*x*x*(10-15*x+6*x*x)
def gate(site):
    # C2 zero jets at 61/73 and both plateau joins 64/70.
    if site<=61 or site>=73:return 0.
    if site<64:return s5((site-61)/3.)
    if site>70:return s5((73-site)/3.)
    return 1.


def emit(rig,source,site,delta):
    f=context(source,site,rig);out=copy.deepcopy(f);g=gate(site)
    if g==0:return out
    h=f['hands']['L'];duties=protected(source,f,'L');q=joint_vector(rig,h)
    if (h['activation'][0]!=0 or h['assigned_keys'][0] is not None
            or any(d.get('digit') in (None,1) for d in duties)):
        raise ValueError('Source attack/approach/hold/release guard violated')
    q[:4]+=g*np.asarray(delta)
    if np.any(q<rig.lo-1e-10) or np.any(q>rig.hi+1e-10):raise ValueError('Bounded joints required')
    x=np.r_[h['root']['pos'],np.zeros(3),q]
    _,_,points=rig.points(x,np.asarray(h['root']['rot']))
    out['hands']['L'].update(angles=rig.angles(x),fingers=np.asarray(points).tolist(),
        pads=np.asarray(rig.effectors(points,rig._rots)).tolist())
    invariants(f,out,rig);return out


class Problem:
    def __init__(self,source,sites=(64.,67.,70.)):
        init(source)
        # Imported globals are not live references after worker initialization.
        from lab import free_thumb_transfer as t
        rigs,self.skin,self.surface=t.WORKER[1:]
        self.rig=rigs['L']
        self.op,self.faces=self.surface;self.triangles=quad_triangles(self.faces)
        self.source,self.sites=source,list(sites)
        weights=np.asarray(self.op@self.skin.weights)
        thumb_bones=[i for b,i in self.skin.bone_index.items() if b.startswith('finger1-') or b=='metacarpal1']
        self.moving=weights[:,thumb_bones].sum(1)>1e-9
        self.near={};self.pairs={};self.contacts={};self.scenes={};self.cache={}
        for site in self.sites:
            self.near[site]=set();self.contacts[site]=set()
            self.pairs[site]=SkinPairConstraints(self.op,self.faces,1e-5,'complete_interior')
            self.scenes[site]=scene_from_animation(source,context(source,site,self.rig),music_desk=True)
        # Bound every plateau and ramp site; these are convex native joint bounds.
        qs=np.array([joint_vector(self.rig,context(source,i,self.rig)['hands']['L'])[:4]
            for i in np.arange(61,73.00001,.25)])
        gs=np.array([gate(i) for i in np.arange(61,73.00001,.25)])
        active=gs>0
        self.lo=np.maximum(-np.deg2rad(25),np.max((self.rig.lo[:4]-qs[active])/gs[active,None],axis=0))
        self.hi=np.minimum(np.deg2rad(25),np.min((self.rig.hi[:4]-qs[active])/gs[active,None],axis=0))
    def geometry(self,delta):
        if 'delta' in self.cache and np.array_equal(delta,self.cache['delta']):return self.cache['sites']
        rows={}
        for site in self.sites:
            f=emit(self.rig,self.source,site,delta);base=self.skin.from_frame(f['hands']['L'])
            rows[site]=(f,base,np.asarray(self.op@base))
        self.cache=dict(delta=delta.copy(),sites=rows);return rows
    def update(self,delta):
        for site,(_,base,v) in self.geometry(delta).items():
            scene=self.scenes[site];d,_=scene.closest(v)
            self.near[site].update(np.flatnonzero((d<.003)&self.moving).tolist())
            for box,ids in scene.triangle_contacts(v,self.triangles):
                for ti in ids:
                    if self.moving[self.triangles[ti]].any():self.contacts[site].add((int(box),int(ti)))
            self.pairs[site].update(v)
            # Keep fixed/fixed crossings in independent audit, not fake repair DOFs.
            p=self.pairs[site]
            p.pairs={k for k in p.pairs if self.moving[p.triangles[k[0]][[k[1],k[2]]]].any()}
            p.incident.intersection_update(p.pairs);p.build()
        self.vertex_stencils={s:self.op[sorted(v)] for s,v in self.near.items()}
        self.box_stencils={s:{b:self.op[self.triangles[[ti for bb,ti in sorted(ps) if bb==b]].ravel()]
            for b in sorted({bb for bb,ti in ps})} for s,ps in self.contacts.items()}
    def residual(self,delta):
        r=[]
        for site,(_,base,v) in self.geometry(delta).items():
            scene=self.scenes[site];st=self.vertex_stencils[site]
            if st.shape[0]:
                d,_=scene.closest(st@base);r.append(np.minimum(1000.*(d-1e-5),0.))
            r.append(np.minimum(1000.*self.pairs[site].evaluate(base),0.))
            for box,stencil in self.box_stencils[site].items():
                tri=(stencil@base).reshape(-1,3,3);local=(tri-scene.origins[box])@scene.rotations[box]
                r.append(np.minimum(1000.*(triangle_box_margin(local,scene.lower[box],scene.upper[box])-1e-5),0.))
        # Minimal offset is a kinematic preference, not human comfort calibration.
        return np.r_[100.*np.concatenate(r),.03*delta/np.deg2rad(10)]


def main():
    OUT.mkdir(parents=True,exist_ok=True);source=json.loads(SOURCE.read_text());p=Problem(source)
    publish(OUT/'PROTOCOL.json',dict(status='reported',source_sha256=sha(SOURCE),sites=p.sites,
        degree_offset_bound=25,source_free_interval=[61,73],ramp_sites=3,
        optimizer='three witness-refresh least-squares passes, max_nfev60 each; four shared thumb offsets',
        hypothesis='Avoid local thumb/metacarpal crossings without rest-pose assumption or active-digit/wrist movement',
        scope='C2 perturbation only, no C2 claim for defective source trajectory; fixed working fingers may remain invalid',
        input_sha256={str(x.relative_to(ROOT)):sha(x) for x in (Path(__file__),ROOT/'blockout/rig/free_digit.py',
            ROOT/'blockout/rig/skin_pair_constraints.py',ROOT/'blockout/skin.py',ROOT/'lab/free_thumb_transfer.py')},
        rig_promoted=False,performance_accepted=False))
    delta=np.zeros(4);history=[]
    for pass_index in range(3):
        t=time.monotonic();p.update(delta)
        opt=least_squares(p.residual,delta,bounds=(p.lo,p.hi),max_nfev=60,x_scale=.1,
            ftol=1e-9,xtol=1e-9,gtol=1e-9);delta=opt.x
        rows=[]
        from lab.native_joint_path_audit import evaluate_vertices
        for site,(f,b,v) in p.geometry(delta).items():
            rows.append(dict(site=site,**evaluate_vertices(source,f,'L',v,p.skin,p.surface)))
        h=dict(pass_index=pass_index,elapsed_seconds=time.monotonic()-t,nfev=opt.nfev,
            offset_degrees=np.rad2deg(delta).tolist(),records=rows,optimizer_cost=float(opt.cost))
        history.append(h);publish(OUT/f'PASS_{pass_index}.json',h)
        print(json.dumps(dict(pass_index=pass_index,offset_degrees=h['offset_degrees'],seconds=h['elapsed_seconds'],
            self=[r['self_intersections'] for r in rows],pen=[r['instrument']['maximum_penetration_mm'] for r in rows])),flush=True)
    publish(OUT/'OFFSET.json',dict(status='reported',offset_rad=delta.tolist(),offset_degrees=np.rad2deg(delta).tolist(),
        history=history,rig_promoted=False,performance_accepted=False))
    animation=copy.deepcopy(source)
    for i in range(len(animation['frames'])):animation['frames'][i]=emit(p.rig,source,float(i),delta)
    animation.pop('qa',None);animation['review_scope']='Experimental collision-aware free thumb path; active fingers and original source identical. Not accepted playing.'
    publish(OUT/'candidate.anim.json',animation)
    print('COLLISION_AWARE_FREE_THUMB_PROPOSED; NO_PLAYING_ACCEPTANCE',flush=True)

if __name__=='__main__':main()
