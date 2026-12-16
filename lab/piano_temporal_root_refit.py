"""Isolated temporal root correction from actual simultaneous source duties.

Fit one bounded, second-difference-regularized translation track per hand BEFORE
native final finger/collision refinement. Keep rotations, QP finger prior, source
notes, chronological joint bounds, key travel and collision terms untouched.
This is not a contact or naturalness acceptance oracle. Native final audits can
reject the result even if the linearized frozen-QP pads improve.
"""
import hashlib
from pathlib import Path

import numpy as np
from scipy.optimize import lsq_linear
from scipy.sparse import coo_matrix, eye, vstack

from lab import piano_random_probe as probe
from lab.piano_contact_hierarchy import duty_mask


def fit_translation(errors, valid, bound=.006, smooth=8., anchor=.25):
    """Fit XYZ in metres, with identical scalar matrix and component box bounds.

    The first/last two corrections are exactly zero: local-window boundaries
    cannot acquire an arbitrary offset. An empty duty track yields zero.
    Each simultaneous duty is a separate row; no selection of easiest digit.
    """
    errors, valid = np.asarray(errors, float), np.asarray(valid, bool)
    if errors.ndim != 3 or errors.shape[1:] != (5, 3) or valid.shape != errors.shape[:2]:
        raise ValueError('Expected N x 5 x 3 errors and N x 5 duty mask')
    if not np.isfinite(errors).all() or not np.isfinite([bound, smooth, anchor]).all():
        raise ValueError('Nonfinite temporal fit input')
    if bound <= 0 or smooth < 0 or anchor <= 0:
        raise ValueError('Invalid temporal fit scales')
    n = len(errors)
    result = np.zeros((n, 3))
    if n <= 4 or not valid.any():
        return result, dict(duties=int(valid.sum()), iterations=0, empty=True)
    rows, cols, data, rhs = [], [], [], []
    for j, f in zip(*np.nonzero(valid)):
        rows.append(len(rhs)); cols.append(j); data.append(1.)
        rhs.append(errors[j, f])
    matrix = coo_matrix((data, (rows, cols)), shape=(len(rhs), n)).tocsr()
    second = coo_matrix((np.tile([1., -2., 1.], n-2),
        (np.repeat(np.arange(n-2), 3), (np.arange(n-2)[:, None]+np.arange(3)).ravel())),
        shape=(n-2, n)).tocsr()
    # XYZ are independent under the declared component box. Eliminate boundary
    # coordinates rather than using nearly-equal bounds or a penalty surrogate.
    matrix = vstack([matrix, smooth*second, anchor*eye(n)], format='csr')[:, 2:-2]
    rhs = np.vstack([rhs, np.zeros((n-2+n, 3))])
    fits = [lsq_linear(matrix, rhs[:, axis], bounds=(-bound, bound),
             tol=1e-10, lsmr_tol=1e-12, max_iter=100) for axis in range(3)]
    if any(not f.success or not np.isfinite(f.x).all() for f in fits):
        raise RuntimeError('Temporal root fit did not converge')
    result[2:-2] = np.column_stack([f.x for f in fits])
    if np.max(np.abs(result)) > bound+1e-10:
        raise RuntimeError('Temporal root fit exceeded coordinate bound')
    before = np.linalg.norm(errors[valid], axis=1)
    after = np.linalg.norm((errors-result[:, None, :])[valid], axis=1)
    return result, dict(duties=int(valid.sum()), iterations=[int(f.nit) for f in fits],
        component_bound_mm=1000*bound, max_translation_mm=float(1000*np.max(np.linalg.norm(result, axis=1))),
        frozen_QP_before_rms_mm=float(1000*np.sqrt(np.mean(before**2))),
        frozen_QP_after_rms_mm=float(1000*np.sqrt(np.mean(after**2))),
        frozen_QP_worsened_duties=int(np.sum(after > before+1e-9)),
        scope='Frozen-QP linear prediction only, not final contacts or skin')


class TemporalRootRefit:
    def __enter__(self):
        self.original = probe.piano._pass_b
        self.records = []
        probe.piano._pass_b = self
        return self

    def __call__(self, hands, times, j0, N, start, energy, HEAD, body, T, roots, REF, QP, TORSO, BOOST):
        if QP is None:
            raise ValueError('Temporal root refit requires the original finger refinement track')
        new_roots = {n: [np.array(x, float).copy() for x in roots[n]] for n in hands}
        new_refs = {n: [(np.array(r).copy(), np.array(p).copy()) for r, p in REF[n]] for n in hands}
        new_qp = {n: np.array(x, float).copy() for n, x in QP.items()}
        for side, hand in hands.items():
            rig = probe.piano._rig(side)
            errors, valid = [], []
            for i, j in enumerate(range(j0, N)):
                x = np.r_[roots[side][i], QP[side][i][6:]]
                _, _, points = rig.points(x, REF[side][i][0])
                pads = np.asarray(rig.effectors(points, rig._rots))
                errors.append(np.asarray(T[j][0][side])-pads)
                valid.append(duty_mask(hand, j, float(times[j])))
            delta, record = fit_translation(errors, valid)
            for i, d in enumerate(delta):
                new_roots[side][i][:3] += d
                new_refs[side][i] = (new_refs[side][i][0], new_refs[side][i][1]+d)
                new_qp[side][i, :3] += d
            self.records.append(dict(hand=side, **record))
        return self.original(hands, times, j0, N, start, energy, HEAD, body, T,
            new_roots, new_refs, new_qp, TORSO, BOOST)

    def __exit__(self, *args):
        probe.piano._pass_b = self.original


def main(argv=None):
    with TemporalRootRefit() as refit:
        probe.main(argv, experiment=dict(intervention='temporal-source-duty-root-refit/v1',
            refit_records=refit.records, coordinate_bound_mm=6., second_difference_weight=8.,
            experiment_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            performance_accepted=False, rig_promoted=False))


if __name__ == '__main__':
    main()
