"""Add the pose-to-pose rig review to the band site (section 'pose-rig', first) and rebuild it."""
import json, pathlib, shutil, subprocess, sys
G = pathlib.Path.home() / "h3/hands_loop/grace_20261016"
WEB = pathlib.Path.home() / "h3/results/band_site/web"
MED = WEB / "media"
media = {  # site name: source
    "grace_suite_v1.mp4": G / "suite_g2/suite_grey.mp4",
    "grace_brahms_full.mp4": G / "brahms_g1/suite_grey.mp4",
    "grace_turca_full.mp4": G / "turca_g1/suite_grey.mp4",
}
for k in ("rach_wide", "rach_rhand", "chopin_swing_wide", "chopin_swing_lhand", "chopin_rhand", "deb_wide", "deb_rhand",
          "brahms_wide", "brahms_rhand", "turca_wide", "rach_open_wide"):
    media[f"grace_sbs_{k}.mp4"] = G / f"sbs2/{k}.mp4" if (G / f"sbs2/{k}.mp4").exists() else G / f"sbs/{k}.mp4"
for name, src in media.items():
    if src.exists():
        shutil.copy2(src, MED / name)
    else:
        print("missing", src)
T = json.load(open(G / "tables.json"))
V = lambda src, title, note="", wide=True: {"kind": "video", "wide": wide, "src": f"media/{src}", "title": title, "note": note}
sec = {
    "id": "pose-rig",
    "title": "Pose-to-pose rig (16 Oct pm): the arm lands each chord, fingers key their notes",
    "intro": T["intro"],
    "items": [
        {"kind": "table", "title": "Knight's Suite, full (same metric as the v18 handoff table; new / v18)", "rows": T["suite"]},
        {"kind": "table", "title": "Against real pianists (FürElise captures, same keypoint measures, 24 fps)", "rows": T["human"]},
        {"kind": "table", "title": "Music the rig was never tuned on (whole pieces)", "rows": T["heldout"]},
        V("grace_suite_v1.mp4", "Knight's Suite, new rig, full 5:50 (still edit, piano audio)"),
        V("grace_sbs_rach_wide.mp4", "A. Rachmaninoff agitato 100–110 s: v18 | new rig", "Was the worst spot: 83 pops/min in v18. Watch the hands land the leaps."),
        V("grace_sbs_rach_rhand.mp4", "B. Same, right-hand close-up (camera follows the hand)"),
        V("grace_sbs_chopin_swing_wide.mp4", "C. Chopin 284–294 s, where v18's left hand swung off the keys: v18 | new rig"),
        V("grace_sbs_chopin_swing_lhand.mp4", "D. Same, left-hand close-up"),
        V("grace_sbs_chopin_rhand.mp4", "E. Chopin 266–276 s (the rebase review's window), right-hand close-up"),
        V("grace_sbs_deb_wide.mp4", "F. Clair de Lune 48–56 s: v18 | new rig"),
        V("grace_sbs_deb_rhand.mp4", "G. Same, right-hand close-up"),
        V("grace_sbs_brahms_wide.mp4", "H. Brahms Op. 118 No. 2, opening (never tuned on): v18 | new rig"),
        V("grace_sbs_brahms_rhand.mp4", "I. Same, right-hand close-up"),
        V("grace_sbs_turca_wide.mp4", "J. Mozart Alla Turca, opening (never tuned on): v18 | new rig"),
        V("grace_sbs_rach_open_wide.mp4", "K. Rachmaninoff Prelude opening (outside the suite's excerpt): v18 | new rig"),
        V("grace_brahms_full.mp4", "Brahms Op. 118 No. 2, complete, new rig (4:40)"),
        V("grace_turca_full.mp4", "Mozart Alla Turca, complete, new rig (4:16)"),
        {"kind": "note", "title": "Known issues (next pass)", "note": T["known"]},
        {"kind": "note", "title": "How to run any piece", "note": T["howto"]},
    ],
}
m = json.load(open(WEB / "manifest.json"))
m["sections"] = [s for s in m["sections"] if s["id"] != "pose-rig"]
m["sections"].insert(0, sec)
m["updated"] = T["updated"]
st = [x for x in m.get("status", []) if not x.startswith("16 Oct pm:")]
m["status"] = [T["status"]] + st
json.dump(m, open(WEB / "manifest.json", "w"), indent=1)
subprocess.run([sys.executable, str(pathlib.Path.home() / "h3/mv_tools/band_site.py")], check=True)
print("published")
