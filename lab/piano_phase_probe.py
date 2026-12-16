"""Isolated downstroke-phase experiment, never a default rig promotion.

The baseline raises contact gain throughout an airborne approach. This candidate
retains the source events, trajectories, release and hold gain but reserves firm
contact gain for the declared strike window. Geometry and acceptance gates stay
unchanged. Run through the ordinary random-song probe for matched comparisons.
"""
import hashlib
import math
from pathlib import Path

from blockout.contact import activation, smooth01
from lab import piano_random_probe as probe


def strike_window_activation(time, event):
    return phase_activation(activation)(time, event)


def phase_activation(baseline):
    def candidate(time, event):
        on, _off, _pitch, _velocity, _black, touch, _lift = event
        if time >= on:
            return baseline(time, event)
        strike = float(probe.piano.strike_time(float(touch)))
        if not math.isfinite(strike) or strike <= 0:
            raise ValueError('Strike duration must be finite and positive')
        if time <= on - strike:
            return 0.
        return smooth01((time - (on - strike)) / strike)
    return candidate


def main(argv=None):
    # The regular probe owns event loading, seeded windows, source timing,
    # physical warmup, QA and refusal to overwrite previous evidence.
    original = probe.piano.contact_activation
    probe.piano.contact_activation = phase_activation(original)
    try:
        probe.main(argv, experiment=dict(intervention='downstroke-only-contact-gain/v1',
            experiment_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            performance_accepted=False, rig_promoted=False))
    finally:
        probe.piano.contact_activation = original


if __name__ == '__main__':
    main()
