"""Section-loop diagnostics; rejects open/branched cuts instead of using a hull."""
import numpy as np


def section_loops(vertices, triangles, origin, normal, axis, tolerance=1e-10, select_origin=False, vertex_region=None):
    normal=np.asarray(normal,float);normal=normal/np.linalg.norm(normal)
    axis=np.asarray(axis,float);axis=axis-normal*(axis@normal);axis/=np.linalg.norm(axis)
    up=np.cross(normal,axis);v=np.asarray(vertices)-origin;d=v@normal
    # A plane through vertices is ambiguous; caller must use a declared offset.
    if np.min(abs(d))<tolerance:raise ValueError('Section plane intersects mesh vertex')
    edges={};segments=[]
    for tri in triangles:
        cut=[]
        for a,b in zip(tri,np.roll(tri,-1)):
            if d[a]*d[b]<0:
                edge=tuple(sorted((int(a),int(b))))
                if edge not in edges:
                    p=v[a]+d[a]/(d[a]-d[b])*(v[b]-v[a])
                    edges[edge]=np.array([p@axis,p@up])
                cut.append(edge)
        if len(cut)==2:segments.append(tuple(cut))
        elif cut:raise ValueError('Ambiguous triangle section')
    adj={}
    for a,b in segments:
        adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
    # The hand has an intentional open forearm cut. A section through that
    # unrelated opening must not veto a closed finger loop elsewhere.
    bad_components=[];accepted=set();unseen=set(adj)
    while unseen:
        seed=next(iter(unseen));component=set();stack=[seed]
        while stack:
            node=stack.pop()
            if node in component:continue
            component.add(node);stack.extend(adj[node])
        unseen.difference_update(component)
        if any(len(adj[node])!=2 for node in component):bad_components.append(len(component))
        else:accepted.update(component)
    remaining=accepted;loops=[];region_fractions=[]
    while remaining:
        start=min(remaining);path=[start];prev=None;here=start
        for _ in range(len(adj)+1):
            nxt=next(x for x in adj[here] if x!=prev)
            if nxt==start:break
            if nxt in path:raise ValueError('Unexpected repeated section edge')
            path.append(nxt);prev,here=here,nxt
        else:raise ValueError('Section traversal failed')
        remaining.difference_update(path);loops.append(np.array([edges[e] for e in path]))
        if vertex_region is not None:
            support=np.unique(np.asarray(path).ravel())
            region_fractions.append(float(np.mean(np.asarray(vertex_region)[support])))
    areas=[float(abs((p[:,0]*np.roll(p[:,1],-1)-p[:,1]*np.roll(p[:,0],-1)).sum()/2)) for p in loops]
    # Only one simple loop is an admitted tissue-section measurement here.
    # Multiple/nested/self-crossing loops are reported, not silently merged.
    def crosses(p):
        def orient(a,b,c):
            u,v=b-a,c-a
            return u[0]*v[1]-u[1]*v[0]
        for i in range(len(p)):
            a,b=p[i],p[(i+1)%len(p)]
            for j in range(i+2,len(p)):
                if (j+1)%len(p)==i:continue
                c,d=p[j],p[(j+1)%len(p)]
                if orient(a,b,c)*orient(a,b,d)<0 and orient(c,d,a)*orient(c,d,b)<0:return True
        return False
    crossed=[crosses(p) for p in loops]
    def contains_origin(p):
        inside=False
        for a,b in zip(p,np.roll(p,-1,axis=0)):
            if (a[1]>0)!=(b[1]>0) and (b[0]-a[0])*(-a[1])/(b[1]-a[1])+a[0]>0:inside=not inside
        return inside
    selected=[i for i,p in enumerate(loops) if contains_origin(p)] if select_origin else list(range(len(loops)))
    if vertex_region is not None:selected=[i for i in selected if region_fractions[i]>.95]
    valid=len(selected)==1 and not crossed[selected[0]]
    return dict(valid=valid,loops=len(loops),open_component_sizes=bad_components,region_fractions=region_fractions,self_crossing_loops=sum(crossed),selected_origin_loops=selected,
        loop_areas_mm2=[x*1e6 for x in areas],area_mm2=areas[selected[0]]*1e6 if valid else None)
