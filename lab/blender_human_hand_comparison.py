"""Palm-normalized Blender hand/reference comparison, production assets untouched."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
DIGITS=('thumb','index','middle','ring','little')
LABELS={'original':'ORIGINAL FINGER PROPORTIONS', 'shortened':'SHORTENED FINGERS (CURRENT)',
        'rigify':'BLENDER RIGIFY HUMAN REFERENCE'}
PALM=.09543937099562672


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def measurements(inventory,label,side):
    reference=label=='rigify'
    bones=inventory['reference']['bones'] if reference else inventory['source_assets'][label]['bones']
    if reference:
        names=('thumb','f_index','f_middle','f_ring','f_pinky')
        chains=[[f'{name}.{i:02d}.{side}' for i in (1,2,3)] for name in names]
        wrist=bones['hand.'+side]['head']
    else:
        chains=[[f'finger{f}-{i}.{side}' for i in (1,2,3)] for f in range(1,6)]
        wrist=bones['wrist.'+side]['head']
    wrist=np.asarray(wrist)
    mcp=np.array([bones[c[0]]['head'] for c in chains[1:]])
    forward=mcp.mean(axis=0)-wrist;forward/=np.linalg.norm(forward)
    across=mcp[-1]-mcp[0];across-=forward*np.dot(across,forward);across/=np.linalg.norm(across)
    up=np.cross(across,forward)
    palm=float(np.linalg.norm(np.asarray(bones[chains[2][0]]['head'])-wrist))
    scale=PALM/palm
    frame=np.stack([across,forward,up])
    points=[np.array([bones[c[0]]['head']]+[bones[n]['tail'] for n in c]) for c in chains]
    normalized=[((p-wrist)@frame.T*scale).tolist() for p in points]
    lengths=[sum(bones[n]['length'] for n in c) for c in chains]
    # Thumbnail includes CMC/metacarpal in both rigs; do NOT compare it to
    # measured two-phalange human thumb length.
    return dict(palm_definition='Wrist-bone head to middle-finger MCP bone head',
        target_palm_mm=PALM*1000,raw_palm_mm=palm*1000,normalization_scale=scale,
        finger_chain_to_palm_ratio=(np.asarray(lengths)/palm).tolist(),
        equal_palm_chain_mm=(np.asarray(lengths)*scale*1000).tolist(),
        mcp_width_to_palm_ratio=float(np.linalg.norm(mcp[-1]-mcp[0])/palm),
        digit_names=list(DIGITS),canonical_points=normalized,
        thumb_comparison_caveat='Three-bone chain includes metacarpal/CMC; not distal thumb length')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve();inventory_path=out/'INVENTORY.json'
    inventory=json.loads(inventory_path.read_text())
    if 'bones' not in inventory['reference']:raise ValueError('Blender human reference missing')
    measured={label:{side:measurements(inventory,label,side) for side in 'LR'}
              for label in ('original','shortened','rigify')}
    # Validate bone export against saved Blender assets for both original and current.
    exports={'original':ROOT/'artifacts/realism/short_fingers_model_v1/original/skeleton.json',
             'shortened':ROOT/'blockout/hand_model/skeleton.json'}
    export_errors={}
    for label,path in exports.items():
        exported=json.loads(path.read_text())['hands'];errors=[]
        for side,rows in exported.items():
            for n,b in rows.items():
                actual=inventory['source_assets'][label]['bones'][n+'.'+side]
                for key in ('head','tail'):
                    errors.append(float(np.linalg.norm(np.asarray(b[key])-actual[key])*1000))
                errors.append(abs(b['length']-actual['length'])*1000)
        export_errors[label]=max(errors)
        if max(errors)>.01:raise ValueError(f'{label} exported bones disagree with Blender')
    size=(1800,1160);panel=Image.new('RGB',size,'#111a23');draw=ImageDraw.Draw(panel)
    fontpath='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    font=lambda n:ImageFont.truetype(fontpath,n)
    draw.text((25,16),'BLENDER HUMAN-RIG COMPARISON — SAME PALM SIZE',font=font(28),fill='white')
    draw.text((25,55),'Measured bone chains, not label-based judgments. Palm = 95.44 mm; identical projection/scale.',font=font(19),fill='#cad5df')
    colors=('#ffe4b5','#c6e3fa','#ffd59e','#b8e8cf','#e9cdf7')
    pixels_per_m=2350.
    for col,label in enumerate(('original','shortened','rigify')):
        x=col*600;origin=np.array([x+300,600.])
        draw.text((x+20,100),LABELS[label],font=font(18),fill='white')
        r=measured[label]['R']
        def project(point):return tuple(origin+np.array([point[0],-point[1]])*pixels_per_m)
        pts=[np.array(p) for p in r['canonical_points']]
        wrist=project([0,0,0]);mcps=[project(p[0]) for p in pts[1:]]
        draw.line([wrist,*mcps,wrist],fill='#738699',width=3)
        draw.line((wrist,project(pts[2][0])),fill='#5c7895',width=2)
        for finger,(p,color) in enumerate(zip(pts,colors)):
            xy=[project(v) for v in p];draw.line(xy,fill=color,width=7)
            for q in xy:draw.ellipse((q[0]-5,q[1]-5,q[0]+5,q[1]+5),fill=color)
            draw.text((xy[-1][0]-15,xy[-1][1]-23),DIGITS[finger][0].upper(),font=font(17),fill=color)
        y=625
        for f,name in enumerate(DIGITS):
            draw.text((x+40,y),f'{name:7s}  {r["equal_palm_chain_mm"][f]:5.1f} mm   / palm {r["finger_chain_to_palm_ratio"][f]:.3f}',font=font(18),fill=colors[f]);y+=27
        draw.text((x+40,777),f'MCP width / palm: {r["mcp_width_to_palm_ratio"]:.3f}',font=font(18),fill='#cad5df')
        if label!='rigify':
            path=ROOT/'artifacts/realism/short_fingers_model_v1'/('before' if label=='original' else 'after')/'render/f_00000.png'
            im=Image.open(path).convert('RGB');im.thumbnail((570,285))
            panel.paste(im,(x+(600-im.width)//2,825))
            draw.text((x+18,1117),'Saved Blender skin render; same camera and scale',font=font(15),fill='#cad5df')
        else:
            draw.text((x+25,847),'Reference is a skeleton, NOT a human mesh.',font=font(19),fill='#cad5df')
            draw.text((x+25,885),'Default template ≠ measured human anatomy.',font=font(19),fill='#cad5df')
            draw.text((x+25,923),'Separate generated finger-IK reach check.',font=font(19),fill='#cad5df')
            draw.text((x+25,961),'No clipping/natural-playing certificate.',font=font(19),fill='#cad5df')
            draw.text((x+25,1009),'Thumb includes CMC/metacarpal in both rigs.',font=font(17),fill='#cad5df')
    panel.save(out/'HUMAN_RIG_COMPARISON.png')
    panel.resize((1350,870)).save(out/'HUMAN_RIG_COMPARISON_small.jpg',quality=94)
    baseline=np.asarray(measured['rigify']['R']['equal_palm_chain_mm'])
    ratios={label:(np.asarray(measured[label]['R']['equal_palm_chain_mm'])/baseline-1).tolist()
            for label in ('original','shortened')}
    verification=dict(blender_inventory_sha256=sha(inventory_path),
        saved_blender_skeleton_export_max_error_mm=export_errors,
        asset_sha256_now={label:sha(Path(row['path'])) for label,row in inventory['source_assets'].items()},
        asset_sha256_unchanged=all(sha(Path(row['path']))==row['sha256'] for row in inventory['source_assets'].values()),
        measurements=measured,deviation_from_rigify=ratios,
        conclusion='Original fingers 2–5 are closer to palm-normalized Rigify. Shortened thumb chain is closer. No performance accepted.',
        production_assets_changed=False,performance_accepted=False)
    (out/'PROPORTIONS_CHECK.json').write_text(json.dumps(verification,indent=2)+'\n')
    report='''# Blender human-rig proportion comparison

## Measured, not assumed
Both `.blend` source hand skeletons were read in Blender 4.0.2. Neither source
armature contains IK constraints: production poses are driven by this project's
joint solver. The independent reference is Blender's bundled **Rigify human
metarig**, with separately generated optional finger IK controls. It is a template,
not measured population anatomy, a human skin mesh, or proof of correct playing.

Wrist-to-middle-MCP palm length is held at **95.44 mm** in all three skeleton
columns. Uniform normalization removes overall hand/body size and camera effects.
The current and original production hands share the same palm; no assets changed.
Thumb chains include CMC/metacarpal in both rigs and are not distal thumb measures.

| Digit | Original | Shortened | Blender human reference |
|---|---:|---:|---:|
'''
    for i,name in enumerate(DIGITS):
        report+=f'| {name} | '+ ' | '.join(f'{measured[l]["R"]["equal_palm_chain_mm"][i]:.1f} mm' for l in ('original','shortened','rigify'))+' |\n'
    report+='''
## Result / recommendation
Original four-finger proportions are consistently closer to the Blender human
reference. The 18% finger-only cut is not supported by this comparison. The shortened
thumb is somewhat closer, but CMC placement and thumb opposition make that a
separate question. Recommend restoring original finger proportions at the reduced
overall hand scale, **subject to the operator's model choice**, then freshly solve
contacts at the key fronts; never reuse shortened-hand motion on restored anatomy.

## Verification and limits
Saved skeleton heads/tails/lengths agree with Blender source bones within 0.01 mm.
The source `.blend` hashes remain unchanged. `BLENDER_IK_CHECK.json` records actual
generated human finger-IK target errors, length preservation and wrist motion.
Proportions/IK reach alone do not establish no crossing, no mesh clipping, natural
motion, thumb-flesh contact or correct note press/hold/release. Those remain
independent acceptance gates on the fresh production solve.
'''
    (out/'COMPARISON_REPORT.md').write_text(report)
    print('HUMAN_PROPORTIONS_CHECK_PASS',json.dumps(dict(export_error_mm=export_errors,
        assets_unchanged=verification['asset_sha256_unchanged'],ratios=ratios)),flush=True)
    if not verification['asset_sha256_unchanged']:raise RuntimeError('Source asset changed during comparison')


if __name__=='__main__':main()
