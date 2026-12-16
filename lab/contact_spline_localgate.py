"""Read-only, fail-closed check of the measured local contact-spline gain.

A successful local check is not acceptance of the full piano performance.
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.contact_spline_trial import FOLDER_OUT


def main():
    report = json.loads((FOLDER_OUT / 'MATCHED_MOTION.json').read_text())
    required = ('local_gain_without_regression', 'continuous_coefficient_bounds_clear',
                'endpoint_positions_exact')
    if not all(report[k] for k in required):
        raise SystemExit('LOCAL_GAIN_REJECTED: motion/contact constraints not all met')
    if report['performance_accepted'] or report['default_changed']:
        raise SystemExit('SCOPE_ERROR: local test must not promote the full performance')
    print('LOCAL_MEASURED_GAIN_CLEAR; FULL_PERFORMANCE_UNACCEPTED')


if __name__ == '__main__':
    main()
