"""Vectorized native thumb sections and instrument margins for research search.

Matches Chain.samples and the single permitted-key soft environment, including
weighted mechanical bed and the conditional own-key give. Finite sites only:
these are generation constraints, never continuous admission certificates.
"""
import numpy as np


def thumb_sections(rig, rotation, q, wrist):
    q, wrist = np.asarray(q, float), np.asarray(wrist, float)
    if q.ndim != 2 or q.shape[1] != 4 or wrist.shape != (len(q), 3):
        raise ValueError('matching finite thumb positions and wrist required')
    if not np.isfinite(q).all() or not np.isfinite(wrist).all():
        raise ValueError('finite positions required')
    ch = rig.chains[0]
    R0, H0 = rig.bases(rotation, np.zeros(3))[0]
    W = np.broadcast_to(R0, (len(q), 3, 3)).copy()
    H = np.broadcast_to(H0, (len(q), 3)).copy() + wrist
    k, centres, lows, widths, labels = 0, [], [], [], []
    for i, bone in enumerate(ch.bones):
        H += W @ ch.off[i]
        R = np.broadcast_to(ch.rel[i], W.shape).copy()
        nd = sum(d[0] == bone for d in ch.dofs)
        for j in range(nd):
            x, y, z = ch.dofs[k+j][2]
            K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0.]])
            theta = q[:, k+j, None, None]
            R = R @ (np.eye(3) + np.sin(theta)*K + (1-np.cos(theta))*(K@K))
        k += nd
        W = W @ R
        for u in (.2, .5, .8, 1.):
            w, zp, zm = ch._sect_at(i, min(u, .95))
            c = H + W[:, :, 1]*ch.L[i]*u + W[:, :, 2]*(zp-zm)/2
            low = c[:, 2] - np.sqrt((w*W[:, 2, 0])**2 + (((zp+zm)/2)*W[:, 2, 2])**2)
            centres.append(c); lows.append(low); widths.append(w); labels.append((i, u))
    return np.stack(centres, axis=1), np.stack(lows, axis=1), np.array(widths), labels


def single_key_surface(p, x, y, depth, pitch):
    """Native surface_soft_v with one white key's depth varying by point."""
    if pitch not in p._WHITES:
        raise ValueError('single white-key proposal scope only')
    index = p._WHITES.index(pitch)
    xl = (x+p._MID_C)/p.WHITE_W
    i0 = np.clip(np.floor(xl), 0, len(p._WHITES)-1).astype(int)
    f = xl-i0
    lever = np.maximum(p.WHITE_L-np.clip(y, 0., p.WHITE_L), 0.)/p.WHITE_L
    z0 = -((i0 == index)*depth)*p.KEY_TRAVEL*lever
    zn = -((np.minimum(i0+1, len(p._WHITES)-1) == index)*depth)*p.KEY_TRAVEL*lever
    zp = -((np.maximum(i0-1, 0) == index)*depth)*p.KEY_TRAVEL*lever
    z = z0+(zn-z0)*p._sigv((f-1)*p.WHITE_W/p.SOFT_EDGE)+(zp-z0)*p._sigv(-f*p.WHITE_W/p.SOFT_EDGE)
    k = np.searchsorted(p._BLACK_X, x)
    yb = p._sigv((y-(p.WHITE_L-p.BLACK_L))/p.SOFT_EDGE)
    for kk in (k-1, k):
        ok = (kk >= 0) & (kk < len(p._BLACK_X))
        kc = np.clip(kk, 0, len(p._BLACK_X)-1)
        weight = np.where(ok, p._sigv((p.BLACK_W/2-np.abs(p._BLACK_X[kc]-x))/p.SOFT_EDGE)*yb, 0.)
        z += weight*np.maximum(0., p.BLACK_H-z)
    z = p.RAIL_Z+(z-p.RAIL_Z)*p._sigv(y/p.SOFT_EDGE)
    return z+(p.FALLBOARD_Z-z)*p._sigv((y-p.FALLBOARD_Y)/p.SOFT_EDGE)


def thumb_instrument_margins(g, q, wrist, pad, *, permitted=True):
    """Signed margins in residual metres; >=0 equals each native residual gate.

    Mechanical margin is deliberately expressed before max(.,0), divided by
    sqrt(weight); multiplication restores the native residual-metres units.
    Permission may be a boolean per site. Pad ownership is checked independently.
    """
    p = g.piano; pitch = g.by_id[15].pitch; key = g.keyboard[pitch]
    C, low, width, labels = thumb_sections(g.rig, g.rotation, q, wrist)
    flat = C.reshape(-1, 3); radius = np.broadcast_to(.8*width, low.shape).ravel()
    floor = p.surface_under_soft_v(flat[:, 0], flat[:, 1], radius,
                                  np.ones(len(p._WHITES)), np.ones(len(p._BLACKS))).reshape(low.shape)
    tolerance = g.spec.environment_tolerance
    bed = (low+p.KEYBED_COMPLIANCE+tolerance/np.sqrt(p.KEYBED_STOP_W)-floor)*np.sqrt(p.KEYBED_STOP_W)
    owner = ((abs(pad[:, 0]-key['x']) <= key['w']/2-key['gap']+1e-5)
             & (pad[:, 1] >= key['y0']-1e-5) & (pad[:, 1] <= key['y0']+key['l']+1e-5))
    for other in g.keyboard.values():
        if other['black']:
            owner &= ~((pad[:, 1] >= other['y0']) & (pad[:, 1] <= other['y0']+other['l']) & (abs(pad[:, 0]-other['x']) < other['w']/2))
    owner &= np.broadcast_to(np.asarray(permitted, bool), owner.shape)
    travel = .010*np.clip((key['y0']+key['l']-pad[:, 1])/key['l'], 0., 1.)
    depth = np.where(owner, np.clip((key['top']-pad[:, 2])/np.maximum(1e-9, travel), 0., 1.), 0.)
    X = C[:, :, 0, None]+radius.reshape(low.shape)[:, :, None]*p._DISC[None, None, :, 0]
    Y = C[:, :, 1, None]+radius.reshape(low.shape)[:, :, None]*p._DISC[None, None, :, 1]
    top = single_key_surface(p, X, Y, depth[:, None, None], pitch).max(axis=2)
    give = owner[:, None] & (np.array([i >= 1 for i, _ in labels])[None, :])
    give &= ((abs(C[:, :, 0]-key['x'])+.8*width <= key['w']/2-key['gap'])
             & (C[:, :, 1] >= key['y0']) & (C[:, :, 1] < key['y0']+key['l']))
    for pitch2 in (pitch-1, pitch+1):
        other = g.keyboard.get(pitch2)
        if other and other['black']:
            give &= ~((C[:, :, 1] >= other['y0']) & (C[:, :, 1] < p.WHITE_L)
                      & (abs(C[:, :, 0]-other['x']) < other['w']/2+.8*width))
    upper = np.where(low > .02, tolerance, tolerance+low+give*p.THUMB_PRESS_GIVE-top)
    return bed, upper
