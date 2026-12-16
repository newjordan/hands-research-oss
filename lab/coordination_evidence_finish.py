"""Seal measured coordination/size findings, including rejected temporal transfer.

No new pose acceptance is inferred from attractive pixels or successful jobs.
All numeric claims below are read from existing independent result files.
"""
import json,os,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from PIL import Image,ImageDraw,ImageFont
FOLDER=ROOT/'artifacts/realism/coordination_review_20261013'
REF=ROOT/'lab/references/coordination_20261013'

def load(p):return json.loads(p.read_text())
def immutable_text(p,text):
    p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():
        if p.read_text()!=text:raise FileExistsError('Changed report requires new name: '+str(p))
        return
    fd,stage=tempfile.mkstemp(prefix='.coordination-',dir=p.parent)
    try:
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(text);f.flush();os.fsync(f.fileno())
        os.link(stage,p)
    finally:os.unlink(stage)

def main():
    FOLDER.mkdir(exist_ok=True);REF.mkdir(parents=True,exist_ok=True)
    idle=ROOT/'artifacts/realism/idle_thumb_window_20261013_v2'
    fold=ROOT/'artifacts/realism/anchored_fold_temporal_20261013_v2'
    static=ROOT/'artifacts/realism/anchored_roll_fold_solve_20261013'
    scale=ROOT/'artifacts/realism/hand_proportion_20261013'
    bracket=ROOT/'artifacts/realism/actuation_bracket_20261013'
    video=ROOT/'artifacts/realism/chopin_calibrated_excerpt_20261013'
    files=[idle/f for f in ('PROTOCOL.json','RESULT.json','ACTUAL_REVIEW.json','ACTUAL_PARITY.json')]+[fold/f for f in ('PROTOCOL.json','RESULT.json','ACTUAL_REVIEW.json','ACTUAL_PARITY.json','display.anim.json')]+[static/f for f in ('RESULT.json','ACTUAL_REVIEW.json')]+[scale/'PROPORTION_REPORT.json',bracket/'COMPARISON.json',video/'VIDEO_RECEIPT.json',video/'RESULT.json',video/'PROTOCOL.json',ROOT/'lab/references/actuation_bracket_20261013/SOURCE_EXCERPTS.json',Path(__file__)]
    pins={p.relative_to(ROOT).as_posix():sha(p) for p in files}
    i=load(idle/'RESULT.json');ip=load(idle/'PROTOCOL.json');ia=load(idle/'ACTUAL_REVIEW.json')
    t=load(fold/'RESULT.json');ta=load(fold/'ACTUAL_REVIEW.json');s=load(static/'RESULT.json');sa=load(static/'ACTUAL_REVIEW.json')
    sc=load(scale/'PROPORTION_REPORT.json');bc=load(bracket/'COMPARISON.json');vr=load(video/'VIDEO_RECEIPT.json')
    if vr['video_sha256']!=sha(video/'calibrated_review.mp4') or vr['full_decode_errors']!=0:raise ValueError('Video provenance mismatch')
    if any(load(p/'ACTUAL_PARITY.json')['validation']!='complete' for p in (idle,fold)):raise ValueError('Actual mesh parity is incomplete')
    ir={r['frame']:r for r in ia['records']};tr={r['frame']:r for r in ta['records']}
    sr={r['frame']:r for r in sa['records']}
    actual_fold={name:dict(samples=5,clear=sum(tr[k]['sampled_action_clear'] for k in ids),max_penetration_mm=max(tr[k]['instrument']['maximum_penetration_mm'] for k in ids)) for name,ids in [('warm',range(0,10,2)),('fold',range(1,10,2))]}
    midpoint=next(r for r in t['records'] if r['variant']=='fold' and r['site']==6)
    thumb=next(d for d in midpoint['obligations'] if d['role']=='held' and d['digit']==1)
    c=bc['treatments']['matched_control'];b=bc['treatments']['inner_bracket']
    # Mini-viz: both variants at the SAME physical time in each row. Never play
    # alternating variants as if they were a continuous movement.
    canvas=Image.new('RGB',(1800,1660),'#111923');d=ImageDraw.Draw(canvas)
    font=lambda n:ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',n)
    d.text((24,20),'THUMB ANCHOR: A CLEAR STILL DOES NOT CERTIFY THE MOVEMENT',font=font(27),fill='white')
    d.text((24,60),'Matched Blender poses at three physical times | .7284 anatomy, same key commands and original duties',font=font(20),fill='#c0d4e5')
    d.text((24,96),'Warm moving reference',font=font(25),fill='#8cd5a8');d.text((914,96),'Single static-target fold transferred in time',font=font(25),fill='#ffaa92')
    for row,(wi,fi) in enumerate([(2,3),(4,5),(6,7)]):
        y=140+row*430
        for col,index in enumerate((wi,fi)):
            p=fold/'renders'/f'f_{index:05d}.png';pins[p.relative_to(ROOT).as_posix()]=sha(p)
            im=Image.open(p).convert('RGB');im.thumbnail((856,350));x=24+col*890;canvas.paste(im,(x,y))
            r=tr[index];verdict='combined CLEAR' if r['sampled_action_clear'] else 'combined FAIL'
            d.text((x,y+357),f't={r["t"]:.6f} s | {verdict}',font=font(22),fill='#8cd5a8' if r['sampled_action_clear'] else '#ffaa92')
            d.text((x,y+390),f'Instrument penetration: {r["instrument"]["maximum_penetration_mm"]:.4f} mm | self crossings: {r["self_intersections"]}',font=font(19),fill='#c0d4e5')
    d.text((24,1443),f'13 CPU times: combined clear {t["summary"]["warm"]["combined_eligible_clear"]}/13 warm vs {t["summary"]["fold"]["combined_eligible_clear"]}/13 fold. Actual selected times: {actual_fold["warm"]["clear"]}/5 vs {actual_fold["fold"]["clear"]}/5.',font=font(24),fill='white')
    d.text((24,1490),f'Thumb anchor stays on warm trajectory; midpoint travel error {abs(thumb["command_depth"]-thumb["independent_skin_depth"]):.6f} > unchanged .001 gate.',font=font(22),fill='#ffaa92')
    d.text((24,1535),'Same material point is not the whole finite contact patch. Changing/releasing keys require duty-aware coordination.',font=font(22),fill='#c0d4e5')
    d.text((24,1580),'0.208 s local diagnostic. Left-hand folds remain. No source-join, continuous-clearance or naturalness acceptance.',font=font(21),fill='#c0d4e5')
    panel=FOLDER/'TEMPORAL_TRANSFER_PANEL.png'
    if panel.exists():raise FileExistsError(panel)
    canvas.save(panel)
    facts=dict(status='reported',idle_cpu=i['summary'],idle_actual=dict(control_crossings=[ir[k]['self_intersections'] for k in (0,2,4)],repair_crossings=[ir[k]['self_intersections'] for k in (1,3,5)],repair_max_penetration_mm=max(ir[k]['instrument']['maximum_penetration_mm'] for k in (1,3,5)),interhand_max=max(r['maximum_interhand_intersections'] for r in ia['context']),scope='Three declared review times, original duties empty; not a playing-duty pass'),temporal_cpu=t['summary'],temporal_actual=actual_fold,material_anchor_maximum_error_mm=max(r['anchor_error_mm'] for r in t['invariants']),midpoint_thumb_command=thumb['command_depth'],midpoint_thumb_skin_depth=thumb['independent_skin_depth'],midpoint_thumb_depth_error=abs(thumb['command_depth']-thumb['independent_skin_depth']),paired_bracket=dict(control_clear=c['summary']['sampled_playing_clear'],bracket_clear=b['summary']['sampled_playing_clear'],sample_count=81,local_gain=bc['local_gain']),input_sha256=pins,temporal_panel_sha256=sha(panel),performance_accepted=False,rig_promoted=False)
    publish(FOLDER/'COORDINATION_FINDINGS.json',facts)
    lines=['# Piano hand coordination: evidence and next necessary constraint','',
        'Status: **reported**. Actual geometry is checked at selected sites, but no continuous or whole-performance acceptance and no clinical comfort claim. Production playing controller unchanged by these experiments.','',
        '## New temporal idle-hand result','',
        f'- In the {ip["physical_duration_seconds"]:.9f} s inactive L-hand window (native 40–45), C2 thumb-rest repair is geometry-clear at **{i["summary"]["thumb_rest"]["geometry_clear"]}/41** declared times versus **{i["summary"]["control"]["geometry_clear"]}/41** reference times.',
        f'- Maximum crossings: {i["summary"]["control"]["maximum_self_intersections"]} → {i["summary"]["thumb_rest"]["maximum_self_intersections"]}; total sampled crossing witnesses {i["summary"]["control"]["total_self_intersections"]} → 0. Crossings are discrete mesh witnesses, not a penetration-volume or injury measure.',
        f'- Actual Blender full/BOTH/MIXED selected-hand crossings at three review times: {facts["idle_actual"]["control_crossings"]} → {facts["idle_actual"]["repair_crossings"]}; repair instrument penetration {facts["idle_actual"]["repair_max_penetration_mm"]:.9g} mm. Separate actual both-hand context finds zero interhand crossings and zero self crossings of both hands for the three repaired poses.',
        '- Four nonthumb vectors, wrist/root and other-hand frame stay equal between variants at all 41 sites. Original key commands/times retained, source-held and release obligations empty. This is idle geometry evidence, **not 41 successful playing duties**. The mixed idle audit exits 2 because it includes defective controls and has no eligible playing duty; its zero `sampled_action_clear` does not negate the independently reported idle geometry.',
        f'- Internal C2 join residuals through order 2: {i["paths"]["thumb_rest"]["join_residuals"]}. Joint rate control-hull bound {i["paths"]["thumb_rest"]["joint_rate_hull_bound_rad_s"]:.9g} rad/s is an engineering measurement, not a human comfort limit.',
        '- Native endpoints themselves were clipped before repair. Their repair changes the exterior source join: a zero-endpoint patch cannot fix a collision at its fixed endpoint. Entry/exit windows must be extended and constrained before playback integration. No continuous skin-clearance certificate is inferred from C2 coordinate regularity.','',
        '## Static coordinated fold: useful, but not transferable by itself','',
        f'- Earlier selected static pose: roll {load(ROOT/"artifacts/realism/anchored_roll_fold_20261013/RESULT.json")["records"][0]["roll_degrees"]:.4f}° → {s["roll_degrees"]:.4f}°, inward world yaw 4°; measured native coordinates, not angles recovered from a master-pianist video. Root moves {s["root_displacement_mm"]:.5f} mm to retain the same thumb material point, thumb articulation changes too. This is not a fixed-wrist experiment or proof the whole thumb contact patch is stationary.',
        f'- Static actual selected R-hand check: {sr[1]["sampled_action_clear"]}; time-varying transplant using a zero-position/velocity/acceleration bell and bounded convex blend fails. Initial additive variant refused anatomy violation, rather than clipping joints; retained v2 has no such clipping.',
        f'- Thirteen same-clock samples: combined-clear **{t["summary"]["warm"]["combined_eligible_clear"]}/13 → {t["summary"]["fold"]["combined_eligible_clear"]}/13**. Geometry-clear {t["summary"]["warm"]["geometry_clear"]}/13 → {t["summary"]["fold"]["geometry_clear"]}/13. Held duties fulfilled {t["summary"]["warm"]["hold_pass"]}/{t["summary"]["warm"]["hold_count"]} → {t["summary"]["fold"]["hold_pass"]}/{t["summary"]["fold"]["hold_count"]}; release duties {t["summary"]["warm"]["release_pass"]}/{t["summary"]["warm"]["release_count"]} → {t["summary"]["fold"]["release_pass"]}/{t["summary"]["fold"]["release_count"]}.',
        f'- CPU maximum instrument penetration {t["summary"]["warm"]["maximum_instrument_penetration_mm"]:.9g} → {t["summary"]["fold"]["maximum_instrument_penetration_mm"]:.9g} mm. Both variants have zero self crossings. All original keys/other hand retained; maximum material-anchor error relative to warm moving trajectory {facts["material_anchor_maximum_error_mm"]:.9g} mm (floating-point scale, not physical measurement precision).',
        f'- Actual selected review: combined-clear **{actual_fold["warm"]["clear"]}/5 → {actual_fold["fold"]["clear"]}/5**, fold maximum instrument penetration {actual_fold["fold"]["max_penetration_mm"]:.9g} mm. Actual other-hand context retains 86–88 L self witnesses under its BOTH-diagonal count, no interhand crossings; this is not a clean two-hand passage.',
        f'- At t={midpoint["time"]:.9f}, thumb command {thumb["command_depth"]:.9f}, independently inferred depth {thumb["independent_skin_depth"]:.9f}, error **{facts["midpoint_thumb_depth_error"]:.9f}**, versus unchanged .001 tolerance. Worst solid {midpoint["instrument"]["worst_solid"]}: {midpoint["instrument"]["maximum_penetration_mm"]:.9g} mm. Holding one material vertex is insufficient to keep the whole surface in the finite exposed top, or to follow neighboring key release.',
        '- Decision: reject this temporal transplant. Next solver must optimize shared temporal coefficients against every changing original held/released duty and all key solids, while enforcing thumb material trajectory, anatomical bounds and source-boundary jets. Do not further tune the single static target and describe it as a playable passage.','',
        '## Equal-budget key-travel-margin experiment: negative result','',
        f'- 81 independent sites: control {c["summary"]["sampled_playing_clear"]}/81 combined-clear; inner bracket {b["summary"]["sampled_playing_clear"]}/81. Held duties {c["summary"]["fulfilled_holds"]}/{c["summary"]["holds"]} vs {b["summary"]["fulfilled_holds"]}/{b["summary"]["holds"]}. Both 35 evaluations/pass ×2, same frozen warm start/key commands/.001 inversion gate.',
        f'- Combined-clear delta {bc["clear_site_delta"]}; relative-motion no-regression {bc["relative_motion_no_regression"]}; joint gain criterion {bc["local_gain"]}. No added-bracket promotion. Selected Blender R poses all clear for both treatments, illustrating why a few attractive poses miss off-grid failures.',
        '- Coordinate jerk here is exact polynomial same-clock engineering evidence, not SO(3) angular jerk, biomechanical load or a naturalness score. Read the full paired report in `lab/references/actuation_bracket_20261013/RESULT.md`.','',
        '## Hand size and a fresh Chopin motion review','',
        f'- Archive uses HAND_SCALE=1: **{100*sc["archive_scale_linear_excess"]:.4f}% larger linearly** than .7284 research. Static matched orthographic views separate scale from perspective; a matched 30 mm vs 65 mm view also separates perspective. Midshaft measurements are rig/section definitions, not a human biometric validation; the thumb chain includes its modeled base.',
        '- New four-second **freshly generated** Chopin controller excerpt at original suite time 280–284 s uses .7284 anatomy, native 24 fps with 48 declared 12 fps review frames, fixed 65 mm camera. This is not a resized archival movie. Generation diagnostics remain failures: visible strain and current-controller contact/anatomy defects are not hidden.',
        f'- Full AV decode errors: {vr["full_decode_errors"]}; source-track presentation offset {vr["archived_audio_presentation_offset_seconds"]:.9f} s preserved. Archived audio is review soundtrack, not evidence of skin actuation. The static fold/idle repair is **NOT integrated**. The earlier full Chopin/suite review roughs stay labelled as oversized archived performance.',
        '- Visual caveats: smooth/bulky mannequin skin, exaggerated L-hand tipping/splay, and exposed open forearm at one reviewed pose remain. Camera-body cropping is not proof of a source-connected limb; no human-likeness acceptance based on this clip.','',
        '## Research / science interpretation','',
        '- New falsifiable distinction: coordinate smoothness, single-point anchoring, finite contact-patch persistence, and changing-key duty fulfillment are different constraints. A smooth algebraic patch can preserve its anchor to machine precision while penetrating another key and missing commanded thumb travel. Reject the proxy, not the musical requirement.',
        '- Gonzalez-Sanchez et al. (2019), *Characterizing Movement Fluency in Musical Performance*, DOI [10.3389/fpsyg.2019.00084](https://doi.org/10.3389/fpsyg.2019.00084), primary-text excerpts retained with source hash: smoothness depends on amplitude, duration and movement components. Entire rhythmic passages should not receive an unqualified single jerk-to-naturalness interpretation. This work does not supply clinical angle limits or validate our 4° inward turn.',
        '- C2 is a kinematic representation property, not a continuous collision/contact proof or comfort diagnosis. All learning from these tests remains local to the declared rig/clock/source, not a study of expert human players.','',
        '## Verification, artifacts, reproduction','',
        '- Existing smallest project motion verifier after edits: `HAND_SCALE=.7284 ../mv_tools/.venv/bin/python -m unittest discover -s tests -p test_rig_motion.py -v`: 3 tests passed (`EXISTING_MOTION_TEST.log`). Pipeline resume initially failed `ModuleNotFoundError: lab`; source adds repository root to import path, unchanged outputs resumed successfully in `PIPELINE_v4.log`. Neither green process result implies playing acceptance.',
        '- Reproduce to fresh output names; reports are exclusive/immutable. Entry points: `lab/idle_thumb_window.py`, `lab/anchored_fold_temporal.py`, `lab/coordination_actual_review.py`, `lab/chopin_calibrated_excerpt.py`, `lab/chopin_calibrated_review.py`. Protocols specify all sites, source hashes and versions. `ACTUAL_PARITY.json` validation is complete before the actual geometry checks.',
        '- Mini-viz: `COORDINATION_PANEL.png` (five static poses), `TEMPORAL_TRANSFER_PANEL.png` (three paired physical times), `hand_proportion_20261013/PROPORTION_PANEL.png`. Mini-viz is evidence display, not five consecutive performance frames.',
        '- No perfect-playing declaration, no production/controller promotion, no relaxed tolerance, no musical duties discarded.','',
        '### Explicit input hashes']
    lines += [f'- `{p}` — `{h}`' for p,h in pins.items()]
    report=REF/'RESULT.md';immutable_text(report,'\n'.join(lines)+'\n')
    publish(FOLDER/'FINDINGS_RECEIPT.json',dict(status='reported',report=report.relative_to(ROOT).as_posix(),report_sha256=sha(report),findings_sha256=sha(FOLDER/'COORDINATION_FINDINGS.json'),panel_sha256=sha(panel),input_sha256=pins,performance_accepted=False,rig_promoted=False))
    print('EXPLICIT_COORDINATION_TEMPORAL_AND_SIZE_FINDINGS_REPORTED')
if __name__=='__main__':main()
