"""Display completed continuity ablation and retained failures."""


def apply_continuous_plan(section, report):
    assert report['status']=='complete' and report['render']['verified']
    rows = [['Treatment','Onsets','Original hold coverage','Maximum joint speed']]
    for name in ('windowed','coherent','warm','composed'):
        m = report['records'][name]['metrics']
        rows.append([name,f"{m['onset_passes']}/{m['original_score_onsets']}",
            f"{100*m['hold_coverage']:.1f}%",f"{m['maximum_joint_speed_rad_s']:.2f} rad/s"])
    a,b = (report['records'][n]['metrics']['chunk_boundaries'][0]['hands']['R'] for n in ('windowed','coherent'))
    worst = max(h['maximum_penetration_mm'] for audit in report['actual_mesh_audit'].values()
                for record in audit['records'] for h in record['instrument'].values())
    section['items'][0:0] = [
        dict(kind='video',src='media/rig_realism_continuous_plan_comparison.mp4',wide=True,
            title='Continuous motion: four matched controller treatments',
            note='Four seconds at the original tempo, score and hand size, in grayscale with original audio. '
                'Top left: independent segments; top right: one complete-score plan. '
                'Bottom left: actual physical warmup; bottom right: warmup plus restrained digits and wrist carry. '
                f"The right-wrist join jump drops from {a['wrist_displacement_mm']:.2f} to {b['wrist_displacement_mm']:.2f} mm. "
                'The one-plan exported windows rejoin with identical poses, keys, body and timestamps. '
                'Warmup adds 48 solved frames; total computation is unequal. '
                f"Eight independently audited skin snapshots still expose failures (up to {worst:.2f} mm instrument clipping). "
                f"{report['unit_tests']['passed']} tests pass. Full realism remains unfinished. "
                '<a href="media/rig_realism_continuous_plan_results.json">All treatments, original music, warmup and actual-skin evidence</a>.'),
        dict(kind='table',title='Continuity helps the join; physical music and skin still need work',rows=rows)]


def apply_full_suite(section, report):
    if report['status'] == 'verified':
        assert report['blender_verification']['reopened'] and not report['full_performance_accepted']
        width, height = report['resolution']
        title = 'Entire Knights Suite: latest low-res Blender review cut (~6:34)'
        note = (f'The same whole piece, {width}×{height} at {report["fps"]} fps and normal tempo, '
            'with audio re-encoded from the unchanged source soundtrack. Latest saved comparisons are inserted '
            'at their music times: Debussy finger-formation comparison when available, ordered minute, curled-finger/wrist-carry trial, wrist-orientation controls, '
            'and physical-key-hold controls. At 316.9 s the staged right-hand repair is a labelled static pose '
            'held for two seconds, not new motion; the left hand still fails. Comparison treatments are '
            'unaccepted diagnostics, not promoted controllers. Older sections and seven minute joins retain '
            'their failures. The Blender file is an editable Video Sequencer timeline, not a new full 3D solve. '
            'Extract the entire Blender bundle so all relative source clips remain beside the timeline. '
            '<a href="media/rig_realism_full_suite_preview_results.json">Sources, Blender reopen checks and limitations</a>. '
            '<a href="media/rig_realism_blender_review.zip">Portable Blender review bundle</a> · '
            '<a href="media/rig_realism_latest_pose.blend">Separate editable static 3D pose</a>.')
    else:
        assert report['status']=='complete' and report['visual_review']['reviewed']
        title = 'Entire Knights Suite: 6:34 progress preview, with original audio'
        note = ('The whole piece from opening through final decay, 512×288 grayscale at 12 fps. '
            'The minute from 4:00–5:00 uses the wrist-order controller; other sections are archived motion. '
            'Skin clipping, independent solver joins and older crossing/curl failures remain. '
            '<a href="media/rig_realism_full_suite_preview_results.json">Sources and limitations</a>.')
    src = 'media/rig_realism_full_suite_progress.mp4'
    section['items'] = [i for i in section['items'] if i.get('src') != src]
    section['items'].insert(0, dict(kind='video', src=src, wide=True, title=title, note=note))
