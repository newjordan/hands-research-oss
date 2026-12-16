`blockout/rig/furelise_cal.json` and `blockout/rig/comfort.json` are fitted from the FürElise dataset
(R. Wang, P. Xu, H. Shi, E. Schumann, C. K. Liu, "FürElise: Capturing and Physically Synthesizing Hand Motions of Piano
Performance", SIGGRAPH Asia 2024; https://for-elise.github.io/, https://huggingface.co/datasets/rcwang/for_elise),
licensed CC BY-NC 4.0: non-commercial use, with attribution. The dataset itself is not included; `blockout/furelise/`
reads it from a local copy. `RIG_NO_FURELISE=1` disables the fitted **motion** priors
(using the MediaPipe-based `comfort_mediapipe.json`), but it no longer enlarges
the hand. The normal-size default `.7284` still uses the repository's recorded
FürElise hand-length calibration, independently of that motion-prior switch.
An independently sourced anthropometric replacement is needed before claiming
a fully FürElise-free normal-size configuration. Explicit `HAND_SCALE=1` keeps
the raw, oversized MPFB geometry for diagnostics; it is not a size correction.
