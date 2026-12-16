"""Research necessary condition: tangent thumb entry -> coordinate-rest landing.

Incoming coordinates may move; only native pad vertical speed is near zero.
Frozen rotation. Strict interval exclusions only; surviving cells unresolved.
"""
import math

from .interval_stroke_reach import StrokeReachIntervals
from .thumb_sample_jets import thumb_sample_jets
from .interval_pad_acceleration import PadAccelerationIntervals


class TangentLandingIntervals(StrokeReachIntervals):
    def __init__(self, rig, rotation, keyboard, *, dps=50):
        super().__init__(rig,rotation,keyboard,dps=dps)
        self.rotation_matrix=rotation

    def classify_tangent_rest(self, reference, duration, pitch, hitpad,
                              minimum_depth, limits, *, normal_speed_cap=1e-10,
                              max_cells=4095, max_depth=28):
        n=3+len(self.rig.lo)
        if (len(reference)!=n or any(not math.isfinite(float(x)) for x in reference)
                or not math.isfinite(duration) or duration<=0
                or not math.isfinite(normal_speed_cap) or normal_speed_cap<0
                or pitch not in self.keyboard or type(max_cells) is not int or max_cells<1
                or type(max_depth) is not int or not 0<=max_depth<=40):
            raise ValueError('finite native reference, time, speed cap and budgets required')
        if (any(len(getattr(limits,k))!=n for k in ('lower','upper','speed','acceleration'))
                or any(not math.isfinite(float(x)) for k in ('lower','upper','speed','acceleration') for x in getattr(limits,k))
                or any(lo>hi for lo,hi in zip(limits.lower,limits.upper))
                or any(x<=0 for k in ('speed','acceleration') for x in getattr(limits,k))
                or not math.isfinite(limits.root_acceleration) or limits.root_acceleration<=0):
            raise ValueError('finite ordered coordinate bounds and positive rate limits required')
        if len(self.rig.chains[0].dofs)!=4:
            raise ValueError('native four-angle thumb required')
        key=self.keyboard[pitch]
        if (len(hitpad)!=2 or not all(math.isfinite(x) for x in hitpad)
                or not key['y0']<=hitpad[0]<=hitpad[1]<=key['y0']+key['l']
                or not 0<=minimum_depth<=1):
            raise ValueError('closed hitpad within key lever and native depth required')
        if any(not lo<=x<=hi for x,lo,hi in zip(reference,limits.lower,limits.upper)):
            raise ValueError('reference outside coordinate limits')
        s,iv=self.s,self.iv
        # This independent jet implementation gives intervals for the true frozen
        # pad gradient, not numerical finite differences or an affine proxy.
        jets=PadAccelerationIntervals(self.rig,self.rotation_matrix,self.keyboard,dps=self.iv.dps)
        q=[jets.s(x) for x in reference];zero=[jets.s(0)]*n
        initial=jets.pad_jet(q,zero,zero,0)[2].x
        J=[]
        for j in range(3,7):
            direction=zero.copy();direction[j]=jets.s(1)
            J.append(jets.pad_jet(q,direction,zero,0)[2].v)
        # l(t)=-delta_wz-J0*delta_q, |l''|<=M, |l'(0)|<=eps,
        # l'(T)=0. Thus l(T)<=eps*T/2+M*T^2/4. Dropping the negative
        # endpoint-speed square enlarges the bound, valid across switch cases.
        M=s(limits.root_acceleration)
        for j,derivative in enumerate(J,3):
            M+=iv.mpf([0,max(abs(derivative.a),abs(derivative.b))])*s(limits.acceleration[j])
        T=s(duration);linear=s(normal_speed_cap)*T/2+M*T*T/4
        required=initial-s(key['top'])+s(minimum_depth)*s(.010)*(s(key['y0'])+s(key['l'])-s(hitpad[1]))/s(key['l'])-s(1e-9)
        # Arbitrary incoming velocity, zero terminal coordinate velocity: the
        # time-reversed rest/free scalar envelope is necessary for each joint.
        initial_box=[s(x) for x in reference]
        for j in range(3,7):
            radius=self.displacement(limits.speed[j],limits.acceleration[j],duration,False)
            initial_box[j]=iv.mpf([max(s(limits.lower[j]).a,(s(reference[j])-radius).a),
                                   min(s(limits.upper[j]).b,(s(reference[j])+radius).b)])
        sample_initial=thumb_sample_jets(jets,q,zero)
        sample_gradient=[]
        for j in range(3,7):
            direction=zero.copy();direction[j]=s(1)
            sample_gradient.append([point[2].v for point in thumb_sample_jets(jets,q,direction)])
        def remainder_bound(cell):
            delta=[x-c for x,c in zip(cell,q)]
            domain=[iv.mpf([min(x.a,c.a),max(x.b,c.b)]) for x,c in zip(cell,q)]
            directional=thumb_sample_jets(jets,domain,delta)
            # Taylor each positive-weight sample, cancelling first-order terms
            # symbolically. Native pad >= min(sample), so this is one-sided.
            upper=[]
            for i,point in enumerate(directional):
                first=sum(((J[k]-sample_gradient[k][i])*delta[3+k] for k in range(4)),s(0))
                upper.append((initial-sample_initial[i][2].x+first-point[2].a/2).b)
            return iv.mpf([max(upper),max(upper)])
        stack=[('',0,initial_box)];leaves=[];splits=[];evaluated=0
        while stack:
            route,depth,cell=stack.pop()
            if evaluated>=max_cells:
                leaves.append(dict(route=route,status='unresolved',reason='cell_budget'));continue
            evaluated+=1
            # R=f(q0)+J0*(q-q0)-f(q), with wrist stripped exactly. Holding
            # wrist at its initial value cancels it from this nonlinear remainder.
            upper=remainder_bound(cell)
            remainder=upper
            slack=required-linear-remainder
            if slack.a<=0:
                pad=self.thumb_support_hull(cell)
                direct=initial+sum((v*(cell[j]-s(reference[j])) for j,v in enumerate(J,3)),s(0))-pad[2]
                remainder=iv.mpf([direct.a,min(direct.b,upper.b)])
                slack=required-linear-remainder
            if slack.a>0:
                leaves.append(dict(route=route,status='excluded',reason='tangent_rest_stroke',
                                   remainder_upper_exact=self.exact([iv.mpf([remainder.b,remainder.b])])[0],
                                   slack_lower_exact=self.exact([iv.mpf([slack.a,slack.a])])[0]));continue
            widths=[(float((cell[j].b-cell[j].a).b),j) for j in range(3,7)]
            width,j=max(widths)
            if depth>=max_depth or width<=1e-15:
                leaves.append(dict(route=route,status='unresolved',reason='depth_or_width_budget'));continue
            midpoint=(cell[j].a+cell[j].b)/2
            # Use a representable midpoint and an overlap at that exact point.
            cut=s(float(midpoint.a))
            if not cell[j].a<cut.a<cell[j].b:
                leaves.append(dict(route=route,status='unresolved',reason='unsplittable'));continue
            left,right=cell.copy(),cell.copy()
            left[j]=iv.mpf([cell[j].a,cut.b]);right[j]=iv.mpf([cut.a,cell[j].b])
            splits.append(dict(route=route,coordinate=j,midpoint_exact=self.exact([cut])[0]))
            stack.extend([(route+'R',depth+1,right),(route+'L',depth+1,left)])
        unresolved=sum(x['status']=='unresolved' for x in leaves)
        return dict(schema='tangent-rest-landing/v1',
            status='certified_infeasible' if not unresolved else 'unresolved',
            initial_box_exact=self.exact(initial_box),gradient_exact=self.exact(J),
            initial_height_exact=self.exact([initial])[0],
            linear_acceleration_exact=self.exact([M])[0],linear_stroke_exact=self.exact([linear])[0],
            required_stroke_exact=self.exact([required])[0],
            initial_normal_speed_cap=normal_speed_cap,incoming_coordinate_rest_required=False,
            terminal_coordinate_rest_required=True,evaluated_cells=evaluated,
            excluded_leaves=len(leaves)-unresolved,unresolved_leaves=unresolved,
            splits=splits,leaves=leaves,feasible=False)
