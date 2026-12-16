"""Second palm repair: planned offsets and solved wrist share no-outward track."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab import palm_inward_repair as trial
trial.OUT=ROOT/'artifacts/realism/palm_inward_repair_20261014_v3'
if __name__=='__main__':trial.main()
