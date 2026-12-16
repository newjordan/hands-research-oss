"""Immutable v3 rendering adapter, never overwrites first level-wrist result."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab import palm_inward_review as review
review.OUT=ROOT/'artifacts/realism/palm_inward_repair_20261014_v3'
if __name__=='__main__':
    import argparse,time
    p=argparse.ArgumentParser();p.add_argument('--phase',choices=['movie','actual'],required=True);args=p.parse_args()
    end=time.monotonic()+1800
    while not (review.OUT/'RESULT.json').exists():
        if time.monotonic()>end:raise SystemExit('No consistent planned-roll result')
        time.sleep(10)
    getattr(review,args.phase)()
