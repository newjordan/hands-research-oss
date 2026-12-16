"""Publish measured static idle-hand result, never a performance certificate."""
import json
import os
from pathlib import Path
import sys
import subprocess
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from lab.actuation_bracket_review import FOLDER

def main():
    folder=FOLDER/'idle_rest'
    measurement=json.loads((folder/'MEASUREMENTS.json').read_text())
    actual=json.loads((folder/'ACTUAL_LEFT.json').read_text())
    review=json.loads((folder/'REVIEW.json').read_text())
    rows=actual['records']
    lines=['# Idle-hand clipping: calibrated-rest static trial','','Status: reported. No production promotion or connected-motion acceptance.','',
        'Five static joint blends at original t=1.75 s, wrist/root/arm/keys/normal .7284 scale unchanged. Original left-hand hold and release duties are empty throughout frames40–45; no note is suppressed.','',
        '| Rest blend | CPU BOTH/MIXED crossings | Actual Blender crossings | Actual instrument penetration mm |','|---|---:|---:|---:|']
    for m,r in zip(measurement['records'],rows):
        lines.append(f'| {m["alpha"]:.2f} | {m["maximum_both_mixed_intersections"]} | {r["self_intersections"]} | {r["instrument"]["maximum_penetration_mm"]:.9f} |')
    lines+=['','The source first-diagonal witness sample is dominated by thumb distal/palm skin (finger1-2/metacarpal1). Moving to existing calibrated rest clears the sampled idle pose if the actual geometry agrees. This is a static local lead, not finger timing, human comfort, biomechanical naturalness or a safe joining path. Maximum joint change .3662287524 rad; roots do not move.','',
        'The unchanged playing evaluator intentionally reports FAIL for samples without playing obligations; geometry and duties are reported separately. Empty duties are not counted as perfect playing.','',
        '## Evidence','']
    for p in [folder/'MEASUREMENTS.json',folder/'ACTUAL_LEFT.json',folder/'BLENDER.json',folder/'REVIEW.json']:
        lines.append(f'- `{p.relative_to(ROOT)}` SHA256 `{sha(p)}`')
    report=ROOT/'lab/references/actuation_bracket_20261013/IDLE_RESULT.md'
    with report.open('x') as f:f.write('\n'.join(lines)+'\n')
    web=ROOT.parent/'results/band_site/web';manifest=web/'manifest.json'
    old=manifest.read_bytes();history=web/'manifest_history';history.mkdir(exist_ok=True)
    archive=history/('pre_idle_'+sha(manifest)[:16]+'.json')
    if not archive.exists():archive.write_bytes(old)
    for source,name in [(folder/'IDLE_PANEL.png','rig_idle_rest_20261013.png'),(report,'rig_idle_rest_20261013.md')]:
        destination=web/'media'/name
        if destination.exists():assert sha(destination)==sha(source)
        else:destination.write_bytes(source.read_bytes())
    m=json.loads(old);section=next(s for s in m['sections'] if s['id']=='rig-realism')
    section['items'].insert(0,dict(kind='image',src='media/rig_idle_rest_20261013.png',wide=True,
        title='New local clipping gain: inactive-hand calibrated rest',
        note=f'Actual Blender skin crossings {rows[0]["self_intersections"]} → {rows[-1]["self_intersections"]} at one fixed original time; no playing note removed, wrist/scale unchanged. Static pose only; transition and whole-performance naturalness remain unaccepted. <a href="media/rig_idle_rest_20261013.md">Measured research report</a>.'))
    stage=manifest.with_suffix('.idle-stage');stage.write_text(json.dumps(m,indent=2)+'\n');os.replace(stage,manifest)
    subprocess.run([sys.executable,str(ROOT.parent/'mv_tools/band_site.py'),str(web)],check=True)
    notebook=ROOT/'lab/NOTEBOOK.md'
    with notebook.open('a') as f:f.write('\n\n## 2026-10-13 — Idle left hand: thumb-skin fold is posture-dependent\n\nCPU crossings90→70→49→12→0 across static rest blends0/.25/.5/.75/1.\nActual Blender counts'+str(review['actual_crossings'])+'. Original left hand has no\nplaying duty in frames40–45; no note suppression. Wrist/root/arm/time/scale fixed.\nFirst-diagonal selected witnesses mostly finger1-2/metacarpal1. Existing rest\nclears this static pose, not a source-connected trajectory. See IDLE_RESULT.md\nand the actual skin panel; no production promotion or comfort claim.\n')
    publish(folder/'SITE_PUBLICATION.json',dict(status='reported',report=report.relative_to(ROOT).as_posix(),report_sha256=sha(report),manifest_sha256=sha(manifest),rig_promoted=False))
    print('STATIC_IDLE_RESEARCH_SITE_READY')

if __name__=='__main__':main()
