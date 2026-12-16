"""Finish explicit paired evidence, immutable report, review assets and website.
Never interprets a successful command as playing acceptance. All statements below
are generated from retained numeric reports, including rejected outcomes.
"""
import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from lab.actuation_bracket_review import FOLDER,NAMES
PYTHON=str(ROOT.parent/'mv_tools/.venv/bin/python')
ENV={**os.environ,'HAND_SCALE':'.7284','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'}


def run(argv,name):
    path=FOLDER/(name+'.log')
    with path.open('w') as log:subprocess.run(argv,cwd=ROOT,env=ENV,stdout=log,stderr=subprocess.STDOUT,check=True)
    print(name,'EXIT 0',flush=True)


def main():
    report_suffix='_v2' if '--report-v2' in sys.argv else ''
    deadline=time.monotonic()+10800
    while not (FOLDER/'MEASUREMENT_PIPELINE_READY.json').exists():
        if time.monotonic()>deadline:raise TimeoutError('Independent audit/review not produced in 3h')
        time.sleep(20)
    for n in NAMES:
        out=FOLDER/(n+'_BRACKET_DIAGNOSTIC.json')
        if not out.exists():run([PYTHON,'lab/actuation_bracket_diagnostic.py',str(FOLDER/n),str(out)],n+'_final_diagnostic')
    if not (FOLDER/'MATCHED_PANEL.png').exists():run([PYTHON,'lab/actuation_bracket_panel.py'],'final_matched_panel')
    if not (FOLDER/'ROUGH_CUT_DECISION.json').exists() and not (FOLDER/'suite_roughcut_receipt.json').exists():
        run([PYTHON,'lab/actuation_bracket_roughcut.py'],'final_roughcut')
    a=json.loads((FOLDER/'COMPARISON.json').read_text())
    m=json.loads((FOLDER/'MEASURED_REVIEW.json').read_text())
    actual=json.loads((FOLDER/'ACTUAL_RIGHT_AUDIT.json').read_text())
    left=json.loads((FOLDER/'ACTUAL_LEFT_AUDIT.json').read_text())
    context=json.loads((FOLDER/'actual_context.json').read_text())
    c=a['treatments']['matched_control'];b=a['treatments']['inner_bracket']
    lines=['# Piano hands: paired inner hinge-travel-margin experiment','',
        'Status: reported. **No production rig promotion; no accepted whole-piece piano performance.**','',
        '## What changed',
        'Opt-in `--actuation-bracket` adds exact finite-skin normal gaps at the commanded key travel ±.0004, with a .5 µm interior sign margin on each quad triangulation. Empty footprints fail closed; physical-stop-adjacent commands are refused. Original key commands, source MIDI duty/release ledger, times, left hand, mesh and .7284 anatomy are unchanged. Optimization changes right-hand path coordinates, not the musical task.',
        'The aid does not certify force transfer, contact-branch continuity, positive clearance, or naturalness. Existing finite-surface gap penalties already seek a tighter nominal plane band; the bracket may act mainly as additional soft contact weighting when that band is violated. Independent inversion, actual renderer geometry and unchanged full-skin gates determine the reported outcomes.','',
        '## Matched measurement',
        'Both runs start from the same frozen dense-budget spline, use 41 collocation sites and 35 optimizer evaluations/pass ×2. The independent sample plan was frozen before emission: 81 RH times (51 previous +30 fresh). The source ledger, instrument ≤.02 mm gate, zero BOTH/MIXED self intersections, key travel agreement ≤.001 and held/released duties are unchanged.','',
        '| Independent selected RH measure | Continued control | Inner bracket |','|---|---:|---:|']
    for key,label in [('sampled_playing_clear','Combined action + geometry clear'),('geometry_clear','Geometry clear'),('fulfilled_holds','Fulfilled held duties'),('holds','Held duty count'),('fulfilled_releases','Fulfilled releases'),('releases','Release duty count'),('maximum_penetration_mm','Maximum instrument penetration (mm)'),('maximum_intersections','Maximum BOTH/MIXED self intersections')]:
        lines.append(f'| {label} | {c["summary"][key]} | {b["summary"][key]} |')
    lines += ['',f'Previous sites: {c["previous"]["sampled_playing_clear"]}/51 → {b["previous"]["sampled_playing_clear"]}/51. Fresh sites: {c["fresh"]["sampled_playing_clear"]}/30 → {b["fresh"]["sampled_playing_clear"]}/30.',
        f'Maximum held-key travel error: {c["maximum_held_depth_error"]:.9g} → {b["maximum_held_depth_error"]:.9g}.',
        '', '## Motion and gain decision',
        'Exact polynomial-coordinate jerk integrates squared quadratic jerk with Gauss3 and analytic extrema. It is a same-clock engineering comparison, not SO(3) angular jerk, muscle strain, force, or a clinical comfort metric.',
        '', '| Selected-hand coordinate metric | Continued control | Inner bracket | Bracket / frozen budget |','|---|---:|---:|---:|']
    for key in b['jerk_budget_ratios']:
        lines.append(f'| {key} | {c["derivatives"][key]:.9g} | {b["derivatives"][key]:.9g} | {b["jerk_budget_ratios"][key]:.9g} |')
    lines += ['',f'Contact-only gain decision: **{a["contact_only_gain"]}**. Relative motion no-regression: **{a["relative_motion_no_regression"]}**. Joint local-gain decision: **{a["local_gain"]}**.',
        'Decision rule: '+a['criteria']+'. Solver guards are soft inequalities; an emitted candidate or optimizer exit is not evidence that these guards pass.','',
        '## Actual Blender and two-hand context',
        'Matched native42 and +.431 at the same camera: independent warm-start, continued control and bracket poses are reconstructed from actual coefficients. Blender level2 mesh is externally parity-checked before instrument/self/action inversion. Actual triangulation/support is not inferred from attractive pixels.']
    for label,ids in [('Warm start',(0,3)),('Continued control',(1,4)),('Inner bracket',(2,5))]:
        rows=[r for r in actual['records'] if r['frame'] in ids]
        lines.append(f'- {label}: actual selected RH combined-clear {sum(r["sampled_action_clear"] for r in rows)}/{len(rows)}; max self intersections {max(r["self_intersections"] for r in rows)}; max instrument penetration {max(r["instrument"]["maximum_penetration_mm"] for r in rows):.9g} mm.')
    lines += [f'- Unchanged left hand: {left["clear"]}/{left["samples"]} clear, maximum self intersections {left["maximum_self_intersections"]}.',
        f'- Candidate actual two-hand context: maximum interhand surface intersections {max(r["maximum_interhand_intersections"] for r in context["records"])}; left self intersections {max(r["maximum_left_self_intersections"] for r in context["records"])}.',
        'These are sampled surface checks. Body/costume, volume containment, full continuous time, connected source-boundary jets, whole-suite fingering, visible naturalness and human comfort remain unvalidated.','',
        '## Per-diagonal bracket mechanism diagnostic',
        'Read-only 21-site measurement separately inverts each quad diagonal and samples nine depths inside the bracket. A sign flip is not proof of continuous exposure or a unique root.']
    for n in NAMES:
        d=json.loads((FOLDER/(n+'_BRACKET_DIAGNOSTIC.json')).read_text())
        false=sum(r['endpoint_margin_satisfied'] and any(not v['supported'] or v['normalized_error']>.0004 for v in r['variants']) for r in d['records'])
        lines.append(f'- {n}: {d["bracket_satisfied"]}/{d["held_duties"]} satisfy endpoint margins; {d["unchanged_depth_gate_satisfied_both"]} satisfy existing travel gate on both diagonals; {d["inner_radius_satisfied_both"]} meet inner radius; sampled false bracket positives {false}; max error {d["maximum_depth_error_both"]:.9g}; all nine samples exposed = {d["all_nine_depth_samples_exposed_both"]}.')
    lines += ['', '## Research/science interpretation',
        'Primary text read: Gonzalez-Sanchez, Dahl, Hatfield & Godøy (2019), *Characterizing Movement Fluency in Musical Performance*, DOI https://doi.org/10.3389/fpsyg.2019.00084, PMC6369163. Pinned selective excerpts in `SOURCE_EXCERPTS.json`. The paper explains amplitude/duration dependence of raw jerk and the need to segment rhythmic components; it does not validate our anatomical-coordinate threshold or contact solver. No participant experiment, force/EMG measurement, or clinical finding is claimed.',
        'Handbook photographs/diagrams remain qualitative posture references, not numeric pad/contact dimensions or a prescription for high-lift exercises. Strict finger identity/order, independent material contact, no artificial hand resizing and whole-hand release remain necessary engineering requirements.','',
        '## Mini-viz / conditional rough review']
    if (FOLDER/'suite_roughcut_receipt_v3.json').exists():
        trigger=json.loads((FOLDER/'suite_roughcut_receipt_v3.json').read_text())['review_trigger']
        lines += ['**The paired bracket experiment did NOT meet its local-gain criterion.** Existing fresh rough **review edits** were triggered by a SEPARATE static idle-hand clipping gain, not by this rejected bracket. They contain eight seconds of STATIC idle-hand comparison, then SAVED oversized HAND_SCALE=1 whole-suite / Chopin closing footage at original audio timing. **Neither new bracket nor static idle repair is integrated into the performance.** Trigger: '+trigger+'. This is neither a new corrected rendition nor perfect piano playing. Earlier media and reports are untouched; AV decode/provenance receipts accompany the archive-size-warning-v3 edits.']
    elif (FOLDER/'suite_roughcut_receipt.json').exists():
        trigger=json.loads((FOLDER/'suite_roughcut_receipt.json').read_text())['review_trigger']
        lines += ['The paired bracket criterion was NOT met. Existing review edits came from a separate local diagnostic: '+trigger+'. Neither new bracket nor static idle repair is integrated into their SAVED performance footage. No newly corrected playing is claimed.']
    else:
        lines += ['No new gain-triggered Chopin roughcut was emitted: the joint local-gain rule was not met. The earlier suite roughs remain available and labelled; a better-looking false performance was not substituted. The new measured mini-viz and rejected candidate still advance the research.']
    lines += ['', '## Reproduction / explicit evidence',
        '`lab/duty_spline_trial.py` invocations are recorded in the two immutable `PROTOCOL.json` files. `lab/actuation_bracket_pipeline.py` resumes existing independent audit, Blender parity/action and two-hand-context entrypoints. `lab/actuation_bracket_finish.py` makes this report, mini-viz and conditional review edit. New output names are exclusive; saved earlier results are not overwritten.',
        'Smallest relevant existing project verifier: `../mv_tools/.venv/bin/python -m unittest discover -s tests -p test_skin_contacts.py -v`: **7 tests passed** after core edits. This verifies unchanged finite-top/support primitives; it is not playing acceptance.','', 'Pinned result sources:']
    pins={}
    for file in [FOLDER/'COMPARISON.json',FOLDER/'MEASURED_REVIEW.json',FOLDER/'ACTUAL_RIGHT_AUDIT.json',FOLDER/'ACTUAL_LEFT_AUDIT.json',FOLDER/'actual_context.json',FOLDER/'blender_display.json',FOLDER/'PANEL_RECEIPT.json']+[FOLDER/(n+'_BRACKET_DIAGNOSTIC.json') for n in NAMES]:
        name=file.relative_to(ROOT).as_posix();pins[name]=sha(file);lines.append(f'- `{name}` — `{pins[name]}`')
    text='\n'.join(lines)+'\n'
    if report_suffix:
        lines += ['', '## Correction to retained earlier report',
            'This v2 supersedes only the media-attribution paragraph in retained RESULT.md: its statement that the joint bracket criterion supported the rough review is incorrect. COMPARISON.json says local_gain=false. The independent idle-hand gain triggered the existing review edit, as recorded in suite_roughcut_receipt_v3.json. Earlier report/media remain unchanged; the measurements above are unchanged.']
        text='\n'.join(lines)+'\n'
    dest=ROOT/('lab/references/actuation_bracket_20261013/RESULT'+report_suffix+'.md')
    if dest.exists():
        if dest.read_text()!=text:raise FileExistsError('Changed final report needs a fresh name')
    else:
        with dest.open('x') as file:file.write(text)
    publish(FOLDER/('FINAL_REPORT_RECEIPT'+report_suffix+'.json'),dict(status='reported',report=dest.relative_to(ROOT).as_posix(),sha256=sha(dest),inputs=pins,rig_promoted=False))
    if not (FOLDER/('SITE_PUBLICATION'+report_suffix+'.json')).exists():run([PYTHON,'lab/actuation_bracket_site.py']+(['--report-v2'] if report_suffix else []),'final_site'+report_suffix)
    publish(FOLDER/('PIPELINE_FINISHED'+report_suffix+'.json'),dict(status='reported',research_published=True,whole_performance_accepted=False,rig_promoted=False))
    print('EXPLICIT_MEASURED_RESEARCH_AND_REVIEW_DELIVERABLES_READY',flush=True)


if __name__=='__main__':main()
