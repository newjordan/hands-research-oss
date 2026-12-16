"""Launch independent actual-mesh review after the analytical local gate exists."""
from pathlib import Path
import os
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.contact_spline_trial import FOLDER_OUT
from lab.coordinated_free_review import PYTHON


def main():
    deadline = time.monotonic() + 7200
    while not (FOLDER_OUT / 'MATCHED_MOTION.json').exists():
        if any(FOLDER_OUT.glob('constrained*.REJECTED.json')):
            raise SystemExit('No accepted optimizer candidate; review not run')
        if time.monotonic() > deadline:
            raise SystemExit('Timed out waiting for independently measured local gate')
        time.sleep(10)
    subprocess.run([PYTHON, 'lab/contact_spline_localgate.py'], cwd=ROOT, check=True)
    subprocess.run([PYTHON, 'lab/contact_spline_review.py'], cwd=ROOT, check=True)
    subprocess.run([PYTHON, 'lab/contact_spline_realtime.py'], cwd=ROOT, check=True)


if __name__ == '__main__':
    main()
