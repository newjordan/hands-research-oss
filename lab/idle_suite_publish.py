"""Publish explicit local-gain review edits without relabelling saved performance."""
import json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from lab.native_joint_path_trial import publish,sha
from lab.actuation_bracket_review import FOLDER

def main():
    suffix='_v3' if '--archive-size-warning-v3' in sys.argv else '_v2' if '--clean-caption-v2' in sys.argv else ''
    web=ROOT.parent/'results/band_site/web';manifest=web/'manifest.json';old=manifest.read_bytes();m=json.loads(old)
    history=web/'manifest_history';history.mkdir(exist_ok=True);archive=history/('pre_idle_suite_'+sha(manifest)[:16]+'.json')
    if not archive.exists():archive.write_bytes(old)
    items=[];pins={}
    for label,title in [('chopin','Chopin closing movement — new local-gain review roughcut'),('suite','Whole Knights Suite — new local-gain review roughcut')]:
        source=FOLDER/(label+'_roughcut'+suffix+'.mp4');receipt=FOLDER/(label+'_roughcut_receipt'+suffix+'.json');a=json.loads(receipt.read_text())
        assert a['sha256']==sha(source) and a['full_decode_errors']==0 and not a['controller_integrated']
        for p,name in [(source,'rig_idle_'+label+'_roughcut_20261013'+suffix+'.mp4'),(receipt,'rig_idle_'+label+'_receipt_20261013'+suffix+'.json')]:
            dest=web/'media'/name
            if dest.exists():assert sha(dest)==sha(p)
            else:
                stage=dest.with_suffix(dest.suffix+'.stage');stage.write_bytes(p.read_bytes())
                try:os.link(stage,dest)
                finally:stage.unlink()
            pins[p.relative_to(ROOT).as_posix()]=sha(p)
        items.append(dict(kind='video',wide=True,src='media/rig_idle_'+label+'_roughcut_20261013'+suffix+'.mp4',title=title,
            note='Fresh 1280×720 /12fps review edit: 8 seconds of STATIC measured idle-hand clipping gain (90→0 actual skin crossings), then SAVED earlier-controller performance footage and its original audio timing. <b class="bad">Archive uses oversized HAND_SCALE=1 anatomy (37.3% larger linearly than .7284 research); wrist roll is still under review. New local repair is NOT integrated; connecting paths, clipping, held-key action and naturalness remain unaccepted.</b> This is a review rough, not a corrected rendition. <a href="media/rig_idle_'+label+'_receipt_20261013'+suffix+'.json">AV provenance/full-decode receipt</a>.'))
    section=next(s for s in m['sections'] if s['id']=='rig-realism');section['items']=items+[i for i in section['items'] if not i.get('src','').startswith('media/rig_idle_suite_roughcut_20261013') and not i.get('src','').startswith('media/rig_idle_chopin_roughcut_20261013')];m['updated']='2026-10-13 — actual idle-hand clipping lead and fresh Chopin/suite review roughs'
    stage=manifest.with_suffix('.idle-suite-stage');stage.write_text(json.dumps(m,indent=2)+'\n');os.replace(stage,manifest)
    subprocess.run([sys.executable,str(ROOT.parent/'mv_tools/band_site.py'),str(web)],check=True)
    publish(FOLDER/('IDLE_SUITE_SITE'+suffix+'.json'),dict(status='reported',input_sha256=pins,manifest_sha256=sha(manifest),controller_integrated=False,rig_promoted=False))
    print('CHOPIN_SUITE_REVIEW_SITE_READY')

if __name__=='__main__':main()
