"""Isolated causal ablations of same-frame seeds and the angular QP prior.

Uses the pre-existing, source-faithful paired probe and audit. Does not modify
anatomy, target strengths, source duties, solver budgets or collision gates.
Every invocation is a new process; old seed behavior is compiled locally only.
"""
import argparse
import hashlib
import inspect
from pathlib import Path

from lab import piano_random_probe as probe


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--variant', required=True, choices=('old-seed', 'seed-fix', 'weak-prior'))
    args, forwarded = ap.parse_known_args()
    p = probe.piano
    old_prior = p.FINGER_PRIOR
    if args.variant == 'old-seed':
        # Reconstruct exactly the pre-fix condition without rewriting disk sources.
        source = inspect.getsource(p._solve_frame)
        new = 'if qprior is not None and warm is None and name not in solved:'
        old = 'if qprior is not None and warm is None:'
        if source.count(new) != 1:
            raise RuntimeError('Seed ablation no longer matches current implementation')
        exec(compile(source.replace(new, old), str(Path(p.__file__).resolve()), 'exec'), p.__dict__)
    elif args.variant == 'weak-prior':
        p.FINGER_PRIOR = p.FINGER_SMOOTH
    effective = dict(variant=args.variant, finger_prior=p.FINGER_PRIOR,
                     finger_smooth=p.FINGER_SMOOTH, original_finger_prior=old_prior)
    probe.main(forwarded, experiment=dict(intervention='finger-prior-ablation/v1',
        ablation=effective,
        experiment_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        performance_accepted=False, rig_promoted=False))


if __name__ == '__main__':
    main()
