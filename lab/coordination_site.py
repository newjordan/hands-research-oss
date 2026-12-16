"""Explicit mini-viz + calibrated motion review publication; no acceptance inference."""
import json,os,subprocess,sys,tempfile,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
WEB=ROOT.parent/'results/band_site/web'
FOLDER=ROOT/'artifacts/realism/coordination_review_20261013'
URL='https://toymaker.tail2d8af4.ts.net/band/'

def exclusive_copy(source,destination):
    if destination.exists():
        if sha(source)!=sha(destination):raise FileExistsError('Conflicting published asset: '+str(destination))
        return
    fd,stage=tempfile.mkstemp(prefix='.coordination-',dir=destination.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(source.read_bytes());f.flush();os.fsync(f.fileno())
        os.link(stage,destination)
    finally:os.unlink(stage)

def main():
    receipt=json.loads((FOLDER/'FINDINGS_RECEIPT.json').read_text())
    report=ROOT/receipt['report']
    if sha(report)!=receipt['report_sha256']:raise ValueError('Research report changed')
    mapping=[(FOLDER/'COORDINATION_PANEL.png','rig_coordination_static_20261013.png'),(FOLDER/'TEMPORAL_TRANSFER_PANEL.png','rig_coordination_temporal_20261013.png'),(FOLDER/'COORDINATION_FINDINGS.json','rig_coordination_findings_20261013.json'),(report,'rig_coordination_result_20261013.md'),(ROOT/'artifacts/realism/hand_proportion_20261013/PROPORTION_PANEL.png','rig_coordination_proportion_20261013.png'),(ROOT/'artifacts/realism/chopin_calibrated_excerpt_20261013/calibrated_review.mp4','rig_coordination_calibrated_chopin_20261013.mp4'),(ROOT/'artifacts/realism/chopin_calibrated_excerpt_20261013/VIDEO_RECEIPT.json','rig_coordination_calibrated_receipt_20261013.json')]
    assets=[]
    for source,name in mapping:
        exclusive_copy(source,WEB/'media'/name);assets.append(dict(source=source.relative_to(ROOT).as_posix(),published='media/'+name,sha256=sha(source)))
    mfile=WEB/'manifest.json';before=sha(mfile)
    history=WEB/'manifest_history';history.mkdir(exist_ok=True)
    exclusive_copy(mfile,history/('pre_coordination_'+before[:16]+'.json'))
    m=json.loads(mfile.read_text());section=next(s for s in m['sections'] if s['id']=='rig-realism')
    section['items']=[i for i in section['items'] if not i.get('src','').startswith('media/rig_coordination_')]
    link='<a href="media/rig_coordination_result_20261013.md">Research + science</a> · <a href="media/rig_coordination_findings_20261013.json">Pinned measurements</a>'
    new=[dict(kind='image',wide=True,src='media/rig_coordination_static_20261013.png',title='Coordinated inward fold — static pose evidence, not a movement',note='Selected pose roll 11.77° → 5.89°, inward yaw 4°, material thumb point retained. Root moves 13.35 mm; thumb/free digits articulate. Actual selected RH checks pass at this pose only. <b>Not a fixed-wrist or whole-contact-patch guarantee.</b> '+link),dict(kind='image',wide=True,src='media/rig_coordination_temporal_20261013.png',title='New temporal counterexample — a thumb anchor is not enough',note='13 same-clock sites: combined-clear 8/13 reference → 2/13 transferred fold; actual selected times 4/5 → 2/5. Other fingers penetrate the releasing key; thumb travel error .009224 vs .001 gate despite machine-precision anchor retention. <b class="bad">Rejected temporal transplant; duty-aware coordination still required.</b> '+link),dict(kind='image',wide=True,src='media/rig_coordination_proportion_20261013.png',title='Those oversized fingers: matched anatomy and camera evidence',note='Archived HAND_SCALE=1 is 37.29% larger linearly than .7284 research anatomy. Orthographic scale comparison and 30/65 mm matched framing distinguish perspective from anatomy. These are rig measurements, not human biometric validation.'),dict(kind='video',wide=True,src='media/rig_coordination_calibrated_chopin_20261013.mp4',title='Fresh calibrated-size Chopin motion review — current-controller diagnostic',note='Newly generated .7284 hand geometry, suite source 280–284 s, native 24 fps / review 12 fps, fixed 65 mm camera, review soundtrack with original timing offset. <b class="bad">NOT improved/accepted playing: strained left-hand poses and contact/anatomy failures remain. Fold and idle repair NOT integrated; open forearm visible in one pose.</b> This is a four-second review, not the full suite. <a href="media/rig_coordination_calibrated_receipt_20261013.json">Full decode and provenance receipt</a>.'),dict(kind='note',title='New idle-interior gain: 41/41 geometry-clear samples, not playing duties',note='Thumb-only calibrated rest clears idle L-hand crossings at 41/41 declared times vs 0/41, with unchanged wrist and nonthumb coordinates. Actual crossings at three review times [88,90,88] → [0,0,0]; repaired selected two-hand poses have zero interhand/self crossings. No original L playing duties exist. <b>Exterior source joins/continuous clearance remain unaccepted.</b> '+link)]
    section['items']=new+section['items'];section['intro']='Hand size, inward-fold coordination and measured temporal transfer. New local idle-interior gain and explicit failed contact experiments; no perfect-playing or clinical-naturalness claim. Fresh smaller-hand review above; oversized archival suite roughs retained and labelled below.'
    m['updated']='2026-10-13 — coordinated fold, temporal counterexample and calibrated-size motion review'
    fd,stage=tempfile.mkstemp(prefix='.coordination-manifest-',dir=WEB)
    try:
        with os.fdopen(fd,'w') as f:f.write(json.dumps(m,indent=2)+'\n');f.flush();os.fsync(f.fileno())
        os.replace(stage,mfile)
    finally:
        if os.path.exists(stage):os.unlink(stage)
    subprocess.run([sys.executable,str(ROOT.parent/'mv_tools/band_site.py'),str(WEB)],check=True)
    live=[]
    with urllib.request.urlopen(URL,timeout=30) as response:page=response.read()
    for source,name in mapping:
        if name not in ('rig_coordination_findings_20261013.json','rig_coordination_result_20261013.md','rig_coordination_calibrated_receipt_20261013.json') and name.encode() not in page:raise ValueError('Live page asset missing: '+name)
        with urllib.request.urlopen(URL+'media/'+name,timeout=60) as response:b=response.read()
        import hashlib
        if hashlib.sha256(b).hexdigest()!=sha(source):raise ValueError('Live content mismatch: '+name)
        live.append(dict(asset='media/'+name,bytes=len(b),sha256=sha(source),http_status=200))
    # Archive warnings and existing Chopin/full suite links must survive publication.
    if b'rig_idle_chopin_roughcut_20261013_v3.mp4' not in page or b'rig_idle_suite_roughcut_20261013_v3.mp4' not in page or b'oversized HAND_SCALE=1' not in page:raise ValueError('Earlier archive scope warning/rough links lost')
    publish(FOLDER/'SITE_PUBLICATION.json',dict(status='reported',assets=assets,url=URL+'#rig-realism',previous_manifest_sha256=before,manifest_sha256=sha(mfile),html_sha256=sha(WEB/'index.html'),live_http_exact_assets=live,preserved_archive_scope_warning=True,performance_accepted=False,rig_promoted=False))
    print('EXPLICIT_COORDINATION_MEDIA_LIVE_HTTP_EXACT')
if __name__=='__main__':main()
