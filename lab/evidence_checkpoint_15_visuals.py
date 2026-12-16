"""Audited reference/diagnosis panel; reuse immutable renders, no new Blender solve.

Run with the existing mv_tools Python (Pillow/matplotlib). Images are annotations
of existing evidence, not extra physical measurements or anatomical calibration.
"""
from pathlib import Path
import hashlib
import json
import os
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from lab.evidence_checkpoint_15 import OUT, publish_once, sha
VISUAL_OUT = OUT / "visual_v2"


def main():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from PIL import Image, ImageDraw, ImageFont

    checkpoint = json.loads((OUT / "CHECKPOINT.json").read_text())
    source = ROOT / "artifacts/realism/c2_contact_20261013/challenge30_final_source.anim.json"
    corrected = ROOT / "artifacts/realism/two_hand_context_20261013/abduction_c2offset.anim.json"
    for p in (source, corrected):
        if sha(p) != checkpoint["primary_sha256"][p.relative_to(ROOT).as_posix()]:
            raise ValueError("Native path changed since audit")
    before, after = (json.loads(p.read_text()) for p in (source, corrected))
    times = [f["t"] for f in before["frames"]]
    figure, axes = plt.subplots(1, 2, figsize=(14, 3.7), layout="constrained")
    for label, animation in (("Source", before), ("Left clearance correction", after)):
        axes[0].plot(times, [f["hands"]["L"]["angles"]["finger3-1"]["abd"]
                            for f in animation["frames"]], label=label)
    axes[0].set(title="Edited LEFT middle abduction only", xlabel="Native time (s)", ylabel="Angle (rad)")
    axes[0].legend(fontsize=8)
    peak = checkpoint["metrics"]["whole_native_peak_primary_values"]
    axes[1].plot(peak["times_seconds"], peak["angles_rad"], "o-", color="#bc554e")
    axes[1].set(title="Unchanged RIGHT middle: dominant whole-path jerk", xlabel="Native time (s)", ylabel="Abduction (rad)")
    axes[1].annotate("+12 to -12 rad/s in one step", xy=(peak["times_seconds"][2], peak["angles_rad"][2]),
                     xytext=(3.30, -.025), fontsize=10,
                     arrowprops=dict(arrowstyle="->"))
    axes[1].set_xlim(3.3, 3.49)
    figure.suptitle("Matched 24-fps emitted angles: a speed bound does not imply a smooth path", fontsize=13)
    VISUAL_OUT.mkdir(parents=True, exist_ok=True)
    plot = VISUAL_OUT / "native_joint_scope_plot.png"
    if plot.exists():
        raise FileExistsError("Use a fresh publication version; no image overwrites")
    figure.savefig(plot, dpi=160)
    plt.close(figure)

    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    def font(size):
        return ImageFont.truetype(font_path, size)
    board = Image.new("RGB", (1900, 1560), "#18212b")
    draw = ImageDraw.Draw(board)
    def text(x, y, line, size=23, color="#edf2f5"):
        draw.text((x, y), line, fill=color, font=font(size))
    def paste(path, xy, bounds):
        with Image.open(path) as opened:
            im = opened.convert("RGB")
            im.thumbnail(bounds, Image.Resampling.LANCZOS)
            board.paste(im, xy)

    art = ROOT / "artifacts/realism/two_hand_context_20261013"
    page = ROOT / "lab/references/hand_style_20261012/pages/p16-016.png"
    verified_figures = json.loads((ROOT / "lab/references/hand_style_20261012/checked_figures.json").read_text())
    right = next(r for r in verified_figures["records"] if r["key"] == "right_hand_Fig1_print2_pdf14")
    crop = ROOT / right["crop"]
    if sha(crop) != right["crop_sha256"]:
        raise ValueError("Checked photograph crop changed")
    text(28, 22, "ITERATION 15 | EVIDENCE AUDIT, NOT A NEW PLAYING PERFORMANCE", 31)
    text(28, 70, "Fixed hand scale factor .7284 in these statics. Archived photos are qualitative references, not motion ground truth.", 21)
    text(28, 119, "CLEMENTI LEFT f54: SAME CAMERA / SCALE", 23)
    text(760, 119, "ARCHIVAL HAND PHOTOGRAPHS", 23)
    paste(art / "before_left_fixed/f_00054.png", (25, 165), (690, 290))
    text(28, 455, "Source: 354 unexpected surface pairs", 22)
    paste(art / "after_left_fixed/f_00054.png", (25, 505), (690, 290))
    text(28, 795, "+2 degrees: 0 pairs; held thumb still misses C48", 22, "#f3c38e")
    paste(crop, (760, 165), (490, 290))
    text(760, 459, "Bree 1905, Fig.1; print p.2 / PDF p.14", 20)
    with Image.open(page) as im:
        # Crop the photo alone, below its original heading; full source is pinned.
        photo = im.convert("RGB").crop((90, 370, 1175, 925))
        photo.thumbnail((490, 285), Image.Resampling.LANCZOS)
        board.paste(photo, (760, 510))
    text(760, 800, "Bree 1905, Fig.3; print p.4 / PDF p.16", 20)
    text(1280, 173, "REFERENCE LIMIT", 24, "#f3c38e")
    for y, line in zip(range(222, 411, 36), (
            "Rounded static posture: observed.", "Retained fingertips: handbook prose.",
            "Photo-derived joint angles: NOT fitted.", "Continuous contact / forces: NOT measured.",
            "Human comfort: NOT validated.")):
        text(1280, y, line, 20)
    text(1280, 486, "FINITE-KEY SCHEMATIC", 24, "#f3c38e")
    draw.line((1290, 654, 1820, 654), fill="#edcc91", width=4)
    draw.rectangle((1510, 585, 1820, 653), outline="#8ed5c4", width=3)
    draw.ellipse((1340, 558, 1450, 630), outline="#f3a68a", width=3)
    draw.line((1451, 590, 1507, 590), fill="#f3a68a", width=3)
    text(1280, 526, "Thumb distal skin wholly before key front", 20)
    text(1510, 667, "key top starts y=0", 18)
    text(1280, 711, "Skin y_max = -4.196 mm; key depth = 0", 20)
    text(1280, 752, "Not to scale. Smoother alone cannot add reach.", 19)
    paste(plot, (30, 870), (1840, 510))
    text(28, 1390, "AUDIT CORRECTION: +2.5% jerk refers to ONE left coordinate, not whole-hand jerk.", 24, "#f3c38e")
    text(28, 1435, "All 40 joint channels: peak unchanged at 24,479.65 rad/s^3; RMS 1,397.9217 -> 1,397.9443 rad/s^3.", 23)
    text(28, 1480, "No new skin measurement / retiming / hand resizing / controller promotion. Finite differences are not a comfort certificate.", 20)
    panel = VISUAL_OUT / "reference_and_diagnosis_panel.png"
    if panel.exists():
        raise FileExistsError("Use a fresh publication version; no image overwrites")
    board.save(panel)
    pins = [source, corrected, OUT / "CHECKPOINT.json", page, crop,
            art / "before_left_fixed/f_00054.png", art / "after_left_fixed/f_00054.png", Path(__file__)]
    manifest = dict(schema="piano-checkpoint-visual/v1", status="reported",
        input_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in pins},
        output_sha256={p.relative_to(ROOT).as_posix():sha(p) for p in (panel, plot)},
        archived_photo_source="https://archive.org/details/cu31924021744275",
        no_new_render_or_physical_measurement=True, performance_accepted=False,
        rig_promoted=False, comfort_validated=False)
    publish_once(VISUAL_OUT / "VISUAL_EVIDENCE.json", json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    print(panel.relative_to(ROOT))


if __name__ == "__main__":
    main()
