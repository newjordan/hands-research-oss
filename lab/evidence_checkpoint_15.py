"""Reconcile existing piano evidence; never solve, render, retime or promote.

The checkpoint checks recorded primary counts and explicit frozen SHA256s. A
passing reconciliation is NOT a piano-performance acceptance command. Mutable
source drift is separated from missing/changed primary measurement artifacts.
Earlier reports and results are never rewritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts/realism/evidence_checkpoint_15_20261013/final_v4"
RESULTS = "lab/realism_results/"
ART = "artifacts/realism/"
REF = "lab/references/"
SEALS = [
    "finger_formation_20261012.json", "solved_carry_20261012.json",
    "normal_hand_20261013.sealed.json", "control_exercises_20261013.sealed.json",
    "contact_priority_20261013.sealed.json", "triangle_contact_20261013.json",
    "rendered_pad_20261013.sealed.json", "root_contact_20261013.connected_sealed.json",
    "root_contact_20261013.extension_sealed.json", "rolling_contact_20261013.complete_sealed.json",
    "hard_contact_20261013.final_sealed.json", "skin_action_20261013.sealed.json",
    "release_jerk_20261013.sealed.json",
]
SOURCES = [RESULTS + name for name in SEALS] + [
    RESULTS + "normal_hand_20261013.motion.json",
    RESULTS + "control_exercises_20261013.first.json",
    ART + "release_jerk_20261013/right_release_strict/transition_audit.json",
    ART + "contact_window_20261013/endpoint_v2/report.json",
    ART + "contact_window_20261013/interior_v2/report.json",
    ART + "contact_window_20261013/priority_matched_motion.json",
    ART + "contact_projection_20261013/path_linear_v1/report.json",
    ART + "contact_projection_20261013/path_quadratic_v2/report.json",
    ART + "contact_projection_20261013/midpoints_v1/report.json",
    ART + "contact_projection_20261013/midpoints_locked_v1/report.json",
    *[ART + f"c2_contact_20261013/{mode}/report.json" for mode in (
        "right_linear_v1", "right_c2_native_v2", "right_c2_projected_v2",
        "left_linear_v1", "left_c2_native_v2")],
    REF + "c2_contact_20261013/final_iteration13_summary.json",
    REF + "c2_contact_20261013/final_iteration13_evidence.json",
    ART + "two_hand_context_20261013/SUMMARY.json",
    ART + "two_hand_context_20261013/measurements.json",
    ART + "two_hand_context_20261013/abduction_path_measurements.json",
    ART + "c2_contact_20261013/challenge30_final_source.anim.json",
    ART + "two_hand_context_20261013/abduction_c2offset.anim.json",
    REF + "hand_style_20261012/checked_figures.json",
    REF + "c2_contact_20261013/new_repertoire_provenance.json",
    REF + "two_hand_context_20261013/challenge33.json",
]
REPORTS = [REF + name + "/RESULT.md" for name in (
    "normal_hand_20261013", "control_exercises_20261013", "contact_priority_20261013",
    "rendered_pad_20261013", "rolling_contact_20261013", "hard_contact_20261013",
    "skin_action_20261013", "release_jerk_20261013", "contact_window_20261013",
    "contact_projection_20261013", "c2_contact_20261013", "two_hand_context_20261013",
)]
REPORTS += [REF + "hand_style_20261012/REFERENCE_CORRECTIONS.md",
            REF + "normal_hand_20261013/SOURCE_VERSION_ADDENDUM.md"]
HEX = re.compile(r"[0-9a-f]{64}\Z")


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def publish_once(path: Path, content: str) -> None:
    """Stage + atomic no-clobber hard-link publication; identical retries reuse."""
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = content.encode("utf-8")
    fd, temp = tempfile.mkstemp(prefix=".checkpoint-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temp, path)
        except FileExistsError:
            if path.read_bytes() != encoded:
                raise RuntimeError(f"Refusing to replace checkpoint evidence: {path}")
    finally:
        Path(temp).unlink(missing_ok=True)


def explicit_pins(value, location="$"):
    """Only explicit path->digest maps or path/digest pairs, never guessed paths."""
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, str) and HEX.fullmatch(item) and "/" in key:
                yield key, item, location + "." + key
        for field in ("path", "source", "report", "animation", "notes", "manifest",
                      "crop", "source_page", "comparison_image", "production_parity"):
            path = value.get(field)
            digest = value.get(field + "_sha256")
            if field in ("path", "source") and digest is None:
                digest = value.get("sha256")
            if isinstance(path, str) and isinstance(digest, str) and HEX.fullmatch(digest):
                yield path, digest, location + "." + field
        for key, item in value.items():
            yield from explicit_pins(item, location + "." + key)
    elif isinstance(value, list):
        for index, item in enumerate(value):
            yield from explicit_pins(item, f"{location}[{index}]")


def native_joint_differences(animation):
    """All exported angular DOFs, not just the edited middle abduction.

    These are matched native-clock finite differences, NOT measured human
    dynamics or a continuous-time derivative certificate. Use the actual clock,
    require a fixed dense emitted angle schema and disclose peak attribution.
    """
    frames = animation["frames"]
    if len(frames) < 4:
        raise ValueError("At least four native poses required for jerk")
    fps = float(animation["fps"])
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("Invalid native clock")
    dt = 1.0 / fps
    if not all(math.isfinite(float(frame["t"])) for frame in frames):
        raise ValueError("Nonfinite native timestamps")
    if any(not math.isclose(b["t"] - a["t"], dt, abs_tol=1e-12, rel_tol=0)
           for a, b in zip(frames, frames[1:])):
        raise ValueError("Native finite differences require a uniform clock")
    channels = {}
    for side in ("L", "R"):
        schema = {(bone, axis) for bone, angles in frames[0]["hands"][side]["angles"].items()
                  for axis in angles}
        for frame in frames:
            current = {(bone, axis) for bone, angles in frame["hands"][side]["angles"].items()
                       for axis in angles}
            if current != schema:
                raise ValueError("Exported angular schema changed within native path")
        for bone, axis in sorted(schema):
            values = [float(f["hands"][side]["angles"][bone][axis]) for f in frames]
            if not all(math.isfinite(v) for v in values):
                raise ValueError("Nonfinite angular channel")
            channels[f"{side}/{bone}/{axis}"] = values
    if not channels:
        raise ValueError("No angular channels in native path")
    result = {"scope": "All exported joint channels, native differences, no wrist rotation",
              "frames": len(frames), "dt_seconds": dt, "angular_channels": len(channels)}
    for order, name in ((1, "velocity_rad_s"), (2, "acceleration_rad_s2"), (3, "jerk_rad_s3")):
        flattened, peak = [], (0.0, None, None)
        for channel, original in channels.items():
            values = original
            for _ in range(order):
                values = [(b - a) / dt for a, b in zip(values, values[1:])]
            for index, value in enumerate(values):
                flattened.append(value)
                if abs(value) > peak[0]:
                    peak = (abs(value), channel, [index, index + order])
        result[name] = {"maximum_absolute": peak[0],
                        "rms_over_channels_and_time": math.sqrt(math.fsum(v*v for v in flattened) / len(flattened)),
                        "peak_channel": peak[1], "peak_native_frame_range": peak[2]}
    return result


def reconcile():
    data = {name: json.loads((ROOT / name).read_text(encoding="utf-8")) for name in SOURCES}
    metrics, checks = {}, []

    def require(label, actual, expected):
        checks.append({"claim": label, "actual": actual, "expected": expected,
                       "matches_primary": actual == expected})

    # Never combine proxy holds, geometric support and skin-derived actuation.
    metrics["carry_history"] = {}
    for name in ("finger_formation_20261012.json", "solved_carry_20261012.json"):
        metrics["carry_history"][name] = {
            mode: [r["metrics"]["supported_hold_samples"], r["metrics"]["original_score_hold_samples"]]
            for mode, r in data[RESULTS + name]["records"].items()}
    normal = data[RESULTS + "normal_hand_20261013.motion.json"]
    metrics["normal_size"] = {
        mode: {"holds": [r["metrics"]["supported_hold_samples"],
                         r["metrics"]["original_score_hold_samples"]],
               "onsets": [r["metrics"]["onset_passes"], r["metrics"]["original_score_onsets"]],
               "geometry": r["measured_geometry"]["L"]}
        for mode, r in normal["records"].items()}
    require("normal-size planned/achieved carry holds", [metrics["normal_size"][m]["holds"]
            for m in ("planned", "fixed_carry")], [[123, 189], [122, 189]])
    require("normal hand scale", metrics["normal_size"]["planned"]["geometry"]["scale"], .7284)
    control = data[RESULTS + "control_exercises_20261013.first.json"]["summary"]
    metrics["control_exercise"] = control
    require("first control: held/moving proxy passes",
            [control["held_pad_proxy_depressed"], control["held_observations"],
             control["moving_pad_proxy_depressed"], control["moving_observations"]], [0, 71, 25, 25])
    tri = data[RESULTS + "triangle_contact_20261013.json"]
    observations = [o for r in tri["records"] for o in r["observations"]]
    metrics["triangle_contact"] = {
        "observations": len(observations),
        "vertex_supported": sum(o["vertex"]["supported"] for o in observations),
        "both_diagonals_supported": sum(o["both_diagonals_supported"] for o in observations),
        "interior_rescues": sum(o["either_diagonal_supported"] and not o["vertex"]["supported"]
                                for o in observations)}
    require("triangle-interior contact audit", list(metrics["triangle_contact"].values()), [86, 14, 14, 0])
    rows = data[RESULTS + "rendered_pad_20261013.sealed.json"]["rows"]
    metrics["rendered_pad"] = {}
    for mode in ("source", "proxy", "rendered"):
        selected = [r for r in rows if r["mode"] == mode]
        totals = {k: sum(r[k] for r in selected) for k in
                  ("assigned", "supported", "held", "supported_held", "hand_poses", "static_clear_hands")}
        totals["worst_penetration_mm"] = max(r["max_instrument_penetration_mm"] for r in selected)
        metrics["rendered_pad"][mode] = totals
    require("rendered-pad matched assigned supports", [metrics["rendered_pad"][m]["supported"]
            for m in ("source", "rendered")], [9, 16])
    metrics["contact_priority"] = data[RESULTS + "contact_priority_20261013.sealed.json"]["support_summary"]
    metrics["root_contact"] = {r["mode"]: r["replay_counts"] for r in
        data[RESULTS + "root_contact_20261013.connected_sealed.json"]["records"]}
    metrics["skin_action"] = data[RESULTS + "skin_action_20261013.sealed.json"]["findings"]
    rolling = data[RESULTS + "rolling_contact_20261013.complete_sealed.json"]
    metrics["rolling_support"] = {m: rolling[m]["replay_counts"] for m in ("paired_frozen20", "connected")}
    require("matched rolling thumb/moving support", metrics["rolling_support"], {
        "paired_frozen20": {"held": [43, 71], "moving": [25, 25]},
        "connected": {"held": [63, 71], "moving": [21, 25]}})
    hard = data[RESULTS + "hard_contact_20261013.final_sealed.json"]
    metrics["hard_contact"] = [{k: r[k] for k in
        ("run", "frames", "accepted_frames", "counts", "all_requested_frames_attempted",
         "rendered_clear_frames", "worst_rendered_penetration_mm")} for r in hard["records"]]
    right = next(r for r in hard["records"] if r["run"] == "right_exact_footprint_connected_v4")
    require("hard-contact right native geometric window", right["rendered_clear_frames"], list(range(33, 43)))
    release = data[RESULTS + "release_jerk_20261013.sealed.json"]
    metrics["release_native"] = release["findings"]
    require("right release native strict gates", release["findings"]["right_release_strict"],
            {"native_samples": 6, "native_action_clear": 6})
    trans = data[ART + "release_jerk_20261013/right_release_strict/transition_audit.json"]
    metrics["release_transition"] = {k: trans[k] for k in
        ("internal", "boundary", "baseline_boundary_rates", "diagnostic_boundary_rates")}
    require("release interior/boundary clear counts", [trans["internal"]["clear"], trans["boundary"]["clear"]], [6, 0])
    metrics["contact_window"] = {}
    for mode in ("endpoint_v2", "interior_v2"):
        report = data[ART + f"contact_window_20261013/{mode}/report.json"]
        metrics["contact_window"][mode] = {k: report[k] for k in ("baseline", "native", "interior")}
        metrics["contact_window"][mode]["all_clear"] = report["native"]["clear"] + report["interior"]["clear"]
    require("completed window aggregate clear counts", [metrics["contact_window"][m]["all_clear"]
            for m in ("endpoint_v2", "interior_v2")], [12, 17])
    priority = data[ART + "contact_window_20261013/priority_matched_motion.json"]
    metrics["ownership_priority"] = {r["treatment"]: r["totals"] for r in priority["treatments"]}
    linear = data[ART + "contact_projection_20261013/path_linear_v1/report.json"]
    quadratic = data[ART + "contact_projection_20261013/path_quadratic_v2/report.json"]
    metrics["projection"] = {"linear_dense": linear["summary"], "quadratic_native_quarter": quadratic["summary"]}
    metrics["projection"]["static_midpoints"] = {}
    for name in ("midpoints_v1", "midpoints_locked_v1"):
        records = data[ART + f"contact_projection_20261013/{name}/report.json"]["records"]
        metrics["projection"]["static_midpoints"][name] = [sum(r["accepted"] for r in records), len(records)]
    require("midpoint free/locked local feasibility", metrics["projection"]["static_midpoints"],
            {"midpoints_v1": [3, 3], "midpoints_locked_v1": [0, 3]})
    c2 = data[REF + "c2_contact_20261013/final_iteration13_summary.json"]
    metrics["c2"] = {k: c2[k] for k in ("candidates", "challenge", "challenge_piece", "no_easier_redraw")}
    for name, candidate in c2["candidates"].items():
        primary = data[ART + f"c2_contact_20261013/{name}/report.json"]
        require("C2 summary matches primary: " + name, candidate["summary"], primary["summary"])
    context = data[ART + "two_hand_context_20261013/SUMMARY.json"]
    metrics["context"] = {k: context[k] for k in (
        "left_offcollocation_summary", "left_2deg_native", "left_offcollocation_actual",
        "source_native_invariants", "native_24Hz_middle_abduction_differences",
        "thumb54_full_distal_bounding_box_mm", "czerny33_control", "czerny33_frozen_2deg")}
    require("native correction preserves recorded invariants", all(context["source_native_invariants"].values()), True)
    require("idle clearance is NOT original actuation", context["source_hold_actuation_repaired"], False)
    require("no performance promotion in current context", [context["performance_accepted"], context["rig_promoted"]], [False, False])
    require("Czerny retained failing draw", context["frozen_challenge33"]["candidate_index"], 33)
    before = data[ART + "c2_contact_20261013/challenge30_final_source.anim.json"]
    after = data[ART + "two_hand_context_20261013/abduction_c2offset.anim.json"]
    require("native derivative frame count unchanged", len(after["frames"]), len(before["frames"]))
    require("native derivative clock unchanged", [f["t"] for f in after["frames"]] ==
            [f["t"] for f in before["frames"]], True)
    metrics["whole_native_joint_differences"] = {
        "source": native_joint_differences(before), "corrected": native_joint_differences(after)}
    whole = metrics["whole_native_joint_differences"]
    require("whole-path joint jerk maximum unchanged", whole["corrected"]["jerk_rad_s3"]["maximum_absolute"],
            whole["source"]["jerk_rad_s3"]["maximum_absolute"])
    require("whole-path joint jerk RMS does not improve",
            whole["corrected"]["jerk_rad_s3"]["rms_over_channels_and_time"] >=
            whole["source"]["jerk_rad_s3"]["rms_over_channels_and_time"], True)
    peak = whole["source"]["jerk_rad_s3"]
    first, last = peak["peak_native_frame_range"]
    side, bone, axis = peak["peak_channel"].split("/")
    metrics["whole_native_peak_primary_values"] = {
        "channel": peak["peak_channel"], "frames": list(range(first, last + 1)),
        "times_seconds": [f["t"] for f in before["frames"][first:last + 1]],
        "angles_rad": [f["hands"][side]["angles"][bone][axis]
                       for f in before["frames"][first:last + 1]],
        "scope": "Exported angular speed reversals, not physical force or cause attribution"}
    metrics["context_action_denominators"] = {}
    for name in ("left_2deg_native", "left_offcollocation_actual"):
        records = context[name]["records"]
        eligible = [r for r in records if r["duties"]]
        metrics["context_action_denominators"][name] = {
            "sampled": len(records), "without_eligible_duty": len(records) - len(eligible),
            "eligible_samples": len(eligible),
            "eligible_duties": sum(len(r["duties"]) for r in eligible),
            "fulfilled_eligible_duties": sum(d["fulfilled"] for r in eligible for d in r["duties"]),
            "scope": "Empty-duty samples are ineligible for action, not failed physical actuations"}
    for label, row in metrics["context_action_denominators"].items():
        require(label + ": action denominator", [row["sampled"], row["eligible_duties"],
                row["fulfilled_eligible_duties"], row["without_eligible_duty"]], [3, 1, 0, 2])
    for name in SEALS:
        report = data[RESULTS + name]
        for key in ("performance_accepted", "full_performance_accepted", "rig_promoted", "carry_promoted"):
            if key in report:
                require(name + ":" + key, report[key], False)

    # Hash reconciliation is diagnostic: evolved code != corrupted measurement.
    cache, pins = {}, []
    seen = set()
    for origin, report in data.items():
        for raw, expected, pointer in explicit_pins(report):
            path = Path(raw)
            path = path if path.is_absolute() else ROOT / path
            resolved = path.resolve()
            if not resolved.is_relative_to(ROOT):
                raise ValueError(f"Evidence path outside rig: {raw}")
            relative = resolved.relative_to(ROOT).as_posix()
            identity = (origin, relative, expected)
            if identity in seen:
                continue
            seen.add(identity)
            if relative not in cache:
                cache[relative] = sha(resolved) if resolved.is_file() else None
            actual = cache[relative]
            state = "missing" if actual is None else "matches" if actual == expected else "changed"
            live_source = relative.startswith(("blockout/", "tests/")) or (
                relative.startswith("lab/") and not relative.startswith("lab/references/"))
            category = "mutable_source" if live_source and \
                Path(relative).suffix in (".py", ".js", ".cpp") else "artifact"
            pins.append({"origin": origin, "path": relative, "pointer": pointer,
                         "recorded_sha256": expected, "current_sha256": actual,
                         "state": state, "category": category})
    counts = {category: {state: sum(p["category"] == category and p["state"] == state for p in pins)
                        for state in ("matches", "changed", "missing")}
              for category in ("artifact", "mutable_source")}
    nonmatches = [p for p in pins if p["state"] != "matches"]
    source_hashes = {name: sha(ROOT / name) for name in SOURCES + REPORTS}
    failures = [c for c in checks if not c["matches_primary"]]
    return {
        "schema": "piano-evidence-checkpoint/v1", "status": "reported", "iteration": 15,
        "scope": "Existing evidence plus derived native-clock metrics; no new physical measurement or optimization",
        "auditor_sha256": sha(Path(__file__)),
        "claim_checks": checks, "claim_mismatches": len(failures), "metrics": metrics,
        "pin_counts": counts, "nonmatching_pins": nonmatches, "primary_sha256": source_hashes,
        "pin_coverage": "Explicit path/hash pairs only; seals without paths are not silently inferred. Counts are recorded pairs, not independent physical witnesses.",
        "immutable_artifact_integrity_reconciled": counts["artifact"]["changed"] == 0 and counts["artifact"]["missing"] == 0,
        "performance_accepted": False, "rig_promoted": False,
        "continuous_time_certified": False, "comfort_validated": False,
        "measured_remaining_failures": {
            "right_c2_projected_failed_sites": c2["candidates"]["right_c2_projected_v2"]["summary"]["samples"] - c2["candidates"]["right_c2_projected_v2"]["summary"]["clear"],
            "left_c2_native_failed_sites": c2["candidates"]["left_c2_native_v2"]["summary"]["samples"] - c2["candidates"]["left_c2_native_v2"]["summary"]["clear"],
            "left_c2_lost_holds": c2["candidates"]["left_c2_native_v2"]["summary"]["held_total"] - c2["candidates"]["left_c2_native_v2"]["summary"]["held_fulfilled"],
            "right_release_internal_failed_sites": trans["internal"]["samples"] - trans["internal"]["clear"],
            "right_release_boundary_failed_sites": trans["boundary"]["samples"] - trans["boundary"]["clear"],
            "entire_rig_or_comfort_accepted": False},
        "target_delta": {
            "hand_size": "Keep scale .7284; independently validate palm/finger proportions",
            "original_notes": "100% original onset/hold duties; no dropped/reassigned notes or shortened gates",
            "skin_derived_keys": "Every scored hold >=.9 depth; released depth <=.1; no unintended presses",
            "surface": "Zero unexpected self/interhand/instrument crossings; unchanged .01 mm penetration tolerance",
            "motion": "Audit both hands, complete intervals and source joins; no teleport/reset or hidden retiming",
            "smoothness": "Whole-path continuity and matched joint/wrist jerk nonregression, not additive smoothness",
            "transfer": "Frozen periodic new-song checks with all attempted/failing samples retained",
            "naturalness": "Independent anatomical/reference review; numerical speed limits are not comfort validation",
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare saved checkpoint to current primary evidence")
    args = parser.parse_args()
    try:
        result = reconcile()
        text = json.dumps(result, indent=1, sort_keys=True, allow_nan=False) + "\n"
        path = OUT / "CHECKPOINT.json"
        if args.check:
            if path.read_text(encoding="utf-8") != text:
                raise RuntimeError("Saved checkpoint no longer matches primary evidence")
        else:
            publish_once(path, text)
        if result["claim_mismatches"]:
            print(json.dumps({"checkpoint_claim_mismatches": [c for c in result["claim_checks"] if not c["matches_primary"]]}))
            return 1
        if not result["immutable_artifact_integrity_reconciled"]:
            print(json.dumps({"verdict": "PRIMARY_ARTIFACT_MISMATCH_RECORDED",
                              "pin_counts": result["pin_counts"], "performance_accepted": False}))
            return 1
        print(json.dumps({"verdict": "EVIDENCE_RECONCILED_WITH_EXPLICIT_PROVENANCE_LIMITS",
                          "claim_checks": len(result["claim_checks"]), "claim_mismatches": 0,
                          "pin_counts": result["pin_counts"], "performance_accepted": False,
                          "rig_promoted": False}, sort_keys=True))
        return 0
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, StopIteration) as error:
        print(json.dumps({"verdict": "CHECKPOINT_INCONCLUSIVE", "error": str(error),
                          "performance_accepted": False}, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
