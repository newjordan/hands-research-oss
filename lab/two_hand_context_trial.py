"""Reproduce complete-frame context metrics and actual Blender fold attribution.

This is a diagnostic experiment, not a new acceptance test. Native samples stay
unchanged. Complete predictor versus legacy selected-hand predictor uses the same
anatomy, score, calibration, timing and hand scale. Region labels do NOT exempt
any triangle from the full existing surface audit.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import sys

for name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[name] = '1'
os.environ['HAND_SCALE'] = '.7284'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from scipy.spatial import cKDTree
from blockout.rig.hand import HandRig
from blockout.rig.motion import interpolate_frame, interpolate_complete_frame
from blockout.skin import Skin
from blockout.subdivision import catmull_clark
from blockout.mesh_self import quad_self_intersections


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def maximum_geometry_delta(a, b):
    return max(float(np.max(np.linalg.norm(np.asarray(a[k])-np.asarray(b[k]), axis=-1)))
               for k in ('fingers', 'pads'))


def interpolation_metrics(source, rigs, pairs):
    frames = source['frames']
    rows = []
    for index in pairs:
        first, second = frames[index:index+2]
        before = copy.deepcopy((first, second))
        legacy = interpolate_frame(first, second, .5, {'R': rigs['R']})
        complete = interpolate_complete_frame(first, second, .5, rigs)
        # Finite chord to exact-copy endpoint diagnoses jumps; not jerk/comfort.
        epsilon = 1e-8
        near = interpolate_complete_frame(first, second, epsilon, rigs)
        old_near = interpolate_frame(first, second, epsilon, rigs)
        end = interpolate_complete_frame(first, second, 1.-epsilon, rigs)
        assert first == before[0] and second == before[1]
        assert interpolate_complete_frame(first, second, 0., rigs) == first
        assert interpolate_complete_frame(first, second, 1., rigs) == second
        sides = {}
        for side in rigs:
            hand, old = complete['hands'][side], legacy['hands'][side]
            elbow = np.asarray(hand['elbow'])
            shoulder = np.asarray(complete['body']['shoulders'][side])
            sides[side] = dict(
                legacy_to_complete_geometry_mm=maximum_geometry_delta(old, hand)*1000.,
                legacy_elbow_body_mismatch_mm=float(np.linalg.norm(np.asarray(old['elbow'])-
                    np.asarray(legacy['body']['elbows'][side])))*1000.,
                complete_elbow_body_mismatch_mm=float(np.linalg.norm(elbow-
                    np.asarray(complete['body']['elbows'][side])))*1000.,
                legacy_upper_arm_m=float(np.linalg.norm(np.asarray(old['elbow'])-
                    np.asarray(legacy['body']['shoulders'][side]))),
                legacy_forearm_m=float(np.linalg.norm(np.asarray(old['elbow'])-np.asarray(old['wrist']))),
                upper_arm_m=float(np.linalg.norm(elbow-shoulder)),
                forearm_m=float(np.linalg.norm(elbow-np.asarray(hand['wrist']))),
                start_epsilon_geometry_mm=maximum_geometry_delta(first['hands'][side], near['hands'][side])*1000.,
                end_epsilon_geometry_mm=maximum_geometry_delta(second['hands'][side], end['hands'][side])*1000.,
                legacy_start_epsilon_geometry_mm=maximum_geometry_delta(first['hands'][side], old_near['hands'][side])*1000.)
        rows.append(dict(interval=[index,index+1],fraction=.5,hands=sides))
    rejected = {}
    first, second = frames[pairs[0]:pairs[0]+2]
    for label, a, b, supplied in (
        ('missing_hand_rig',first,second,{'R':rigs['R']}),
        ('wrong_side_rig',first,second,{'R':rigs['L'],'L':rigs['R']}),
        ('changed_calibration',first,copy.deepcopy(second),rigs)):
        if label == 'changed_calibration':
            b['hands']['L']['root']['rot'][0][0] += .0001
        try:
            interpolate_complete_frame(a,b,.5,supplied)
        except ValueError as error:
            rejected[label] = str(error)
        else:
            raise AssertionError(f'{label} did not fail closed')
    return dict(records=rows,invalid_context_rejections=rejected,
                endpoints_exact=True,inputs_unchanged=True,continuous_time_certified=False)


def attribution(vertices, faces, weights, skin):
    audit = quad_self_intersections(vertices,faces)
    # Group all nonfinger bones rather than assuming a specific arm-bone name.
    region_names = ['non_digit']+[f'digit{d}' for d in range(1,6)]
    region_weights = np.zeros((len(weights),6))
    for name, index in skin.bone_index.items():
        digit = int(name[6]) if name.startswith('finger') else 0
        region_weights[:,digit] += weights[:,index]
    alternatives = [np.concatenate([faces[:,[0,1,2]],faces[:,[0,2,3]]]),
                    np.concatenate([faces[:,[1,2,3]],faces[:,[1,3,0]]])]
    namespaces = alternatives+[np.concatenate(alternatives)]
    reports = []
    for name,result,triangles in zip(('diagonal0','diagonal1','mixed'),
                                   audit['triangulations']+[audit['cross_diagonal']],namespaces):
        labels = np.argmax(region_weights[triangles].mean(1),axis=1)
        bones = np.argmax(weights[triangles].mean(1),axis=1)
        bone_names = {value:key for key,value in skin.bone_index.items()}
        region_pairs, bone_pairs, kinds = Counter(), Counter(), Counter()
        centers = []
        for a,b in result['pairs']:
            pair = sorted([int(labels[a]),int(labels[b])])
            region_pairs['/'.join(region_names[d] for d in pair)] += 1
            bone_pairs['/'.join(sorted([bone_names[int(bones[a])],bone_names[int(bones[b])]]))] += 1
            category = ('between_digits' if pair[0] and pair[1] and pair[0] != pair[1]
                        else 'within_digit' if pair[0] and pair[0] == pair[1]
                        else 'non_digit_or_boundary')
            kinds[category] += 1
            centers.append(vertices[triangles[[a,b]]].reshape(-1,3).mean(0))
        reports.append(dict(namespace=name,unexpected=result['unexpected_surface_intersections'],
            degenerate=result['degenerate_triangles'],geometric_kinds=result['kinds'],
            anatomical_category=dict(kinds),dominant_region_pairs=dict(region_pairs),
            dominant_bone_pairs=dict(bone_pairs),intersection_centers_m=np.asarray(centers).tolist()))
    return dict(full_surface_clear=audit['surface_intersection_clear'],
                unexpected_maximum=audit['unexpected_surface_intersections'],
                possible_triangulation_pairs=audit['possible_triangulation_crossing_pairs'],
                labeling='Mean subdivision skin-weight dominant anatomical group per triangle; diagnostic only',
                records=reports)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=ROOT/'artifacts/realism/two_hand_context_20261013')
    args = parser.parse_args();args.out.mkdir(parents=True,exist_ok=True)
    source_path = ROOT/'artifacts/realism/c2_contact_20261013/challenge30_final_source.anim.json'
    source = json.loads(source_path.read_text())
    rigs = {s:HandRig(s) for s in ('L','R')}
    skins = {s:Skin(s,scale=.7284) for s in rigs}
    surfaces = {s:catmull_clark(len(k.vertices),k.faces,2,limit=True) for s,k in skins.items()}
    weights = {s:np.asarray(surfaces[s][0]@skins[s].weights) for s in rigs}
    inputs = {str(source_path.relative_to(ROOT)):sha(source_path),
              str(Path(__file__).relative_to(ROOT)):sha(Path(__file__)),
              'blockout/rig/motion.py':sha(ROOT/'blockout/rig/motion.py')}
    result = dict(schema='piano-complete-context-native-folds/v1',status='reported',
                  normal_hand_scale=.7284,input_sha256=inputs,
                  clementi_interpolation=interpolation_metrics(source,rigs,[29,30,41,42,53,54]),
                  actual_native_folds=[],performance_accepted=False,rig_promoted=False,
                  continuous_time_certified=False,comfort_validated=False)
    for index in (30,42,54):
        path = ROOT/f'artifacts/realism/c2_contact_20261013/challenge30_production_frame{index}.npz'
        inputs[str(path.relative_to(ROOT))]=sha(path)
        with np.load(path,allow_pickle=False) as data:
            canonical = np.concatenate([surfaces[s][0]@data[s] for s in rigs])
            distance,mapping = cKDTree(canonical).query(data['blender'])
            if len(np.unique(mapping)) != len(canonical) or distance.max()>.00001:
                raise ValueError('Actual Blender full vertex map does not match')
            ordered = np.empty_like(data['blender']);ordered[mapping]=data['blender']
            offset = 0
            for side in rigs:
                operator,faces = surfaces[side];skin=skins[side]
                hand = source['frames'][index]['hands'][side]
                base = skin.pose(hand['root']['rot'],hand['root']['pos'],hand['angles'],hand['elbow'])
                delta = float(np.max(np.linalg.norm(base-data[side],axis=1)))
                if delta > 1e-8:
                    raise ValueError('Current skin producer differs from the frozen native export')
                report = attribution(ordered[offset:offset+operator.shape[0]],faces,weights[side],skin)
                report.update(frame=index,side=side,base_reproduction_error_mm=delta*1000.)
                result['actual_native_folds'].append(report)
                print(json.dumps(dict(frame=index,side=side,unexpected=report['unexpected_maximum'],
                    categories=[r['anatomical_category'] for r in report['records']])),flush=True)
                offset += operator.shape[0]
        (args.out/'measurements.json').write_text(json.dumps(result,indent=2)+'\n')
    print('Wrote',args.out/'measurements.json',flush=True)


if __name__=='__main__':
    main()
