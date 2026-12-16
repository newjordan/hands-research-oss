"""Rough system showcase: native 24-Hz motion, real audit data, explicit limits."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from blockout import midi,synth
from lab.contact_feasibility_trial import save,sha


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--finish-poster',action='store_true',help='Finish only the poster after a successful video encode; validate unchanged receipt')
    args=parser.parse_args();root=args.directory.resolve();out=root/'showcase'
    if args.finish_poster:
        receipt=json.loads((out/'showcase_receipt.json').read_text())
        video=out/'piano_rig_systems_rough.mp4'
        if receipt['output_sha256']!=sha(video):raise ValueError('Existing encoded showcase changed')
        poster_path=out/'piano_rig_systems_poster.jpg'
        if poster_path.exists():raise FileExistsError(poster_path)
        Image.open(out/'priority_fixed_close_frames/f_00043.png').convert('RGB').save(poster_path,quality=88)
        save(out/'poster_receipt.json',dict(status='reported',input_sha256={
            str(p.relative_to(ROOT)):sha(p) for p in (out/'showcase_receipt.json',out/'priority_fixed_close_frames/f_00043.png')},
            code_sha256=sha(Path(__file__)),output=str(poster_path.relative_to(ROOT)),output_sha256=sha(poster_path),
            video_unchanged=True,performance_accepted=False,rig_promoted=False))
        print('EXISTING_VIDEO_UNCHANGED; POSTER_FINISHED');return
    frames_dir=out/'edit_frames';frames_dir.mkdir(exist_ok=False)
    before_path=root/'challenge24_source_holds';after_path=root/'challenge24_source_holds_priority'
    before,after=[json.loads(p.read_text()) for p in (before_path,after_path)]
    pair_path=root/'priority_matched_motion.json';pair=json.loads(pair_path.read_text())
    right_path=root/'priority_right_release_corrected.json';left_path=root/'priority_left_release_corrected.json'
    right,left=[json.loads(p.read_text()) for p in (right_path,left_path)]
    if not pair['matched_priority'] or before['key_action_ledger']!=after['key_action_ledger'] or after['fps']!=24 or len(after['frames'])!=84:
        raise ValueError('Exact matched native showcase required')
    inputs={str(p.relative_to(ROOT)):sha(p) for p in (before_path,after_path,pair_path,right_path,left_path)}
    font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    fonts={n:ImageFont.truetype(font_path,n) for n in (17,20,23,27,32,40)}
    sequence=[];segments=[]
    def canvas(title,sub=''):
        image=Image.new('RGB',(1280,720),'#0e1320');draw=ImageDraw.Draw(image)
        draw.text((28,16),title,font=fonts[32],fill='white')
        draw.text((28,62),sub,font=fonts[20],fill='#b3c1d8')
        draw.text((28,684),'ROUGH BLENDER / normal hand size 0.7284 / unaccepted research, not a finished performance',font=fonts[17],fill='#fbbf24')
        return image,draw
    def text(draw,x,y,lines,size=23,color='white',step=39):
        for line in lines:
            draw.text((x,y),line,font=fonts[size],fill=color);y+=step
    def asset(path):
        inputs[str(path.relative_to(ROOT))]=sha(path)
        return Image.open(path).convert('RGB')
    def emit(image):
        image.save(frames_dir/f'f_{len(sequence):05d}.png');sequence.append(None)
    def repeat(image,count,name,kind):
        begin=len(sequence)/24
        for _ in range(count):emit(image)
        segments.append(dict(name=name,begin=begin,end=len(sequence)/24,kind=kind))
    def sample_stats(report,index):
        record=next((r for r in report['records'] if r['frame']==index),None)
        if record is None:return 'Full skin audit at frames 43, 44, 47 only; no claim for this frame.'
        return f'Actual skin: penetration {record["instrument"]["maximum_penetration_mm"]:.3f} mm / self pairs {record["self_intersections"]} / FAIL'
    def duty(report,index,pitch,role):
        row=next(r for r in report['records'] if r['frame']==index)
        return next(d for d in row['obligations'] if d['pitch']==pitch and d['role']==role)

    image,draw=canvas('PIANO HAND RIG | systems in motion','Scientific improvement: source duties → anatomical FK → skin/key action → independent checks')
    text(draw,38,143,['New rough render of the frozen Brahms Op.118 No.2 passage.',
        'Real native poses at original tempo: no motion smoothing or frame interpolation.',
        'Fixed cameras. Normal-size hands. Full-score fingering before cropping.',
        'Hold priority improved; clipping, contact loss and jerk remain visible.'],size=27,step=60)
    text(draw,38,458,['Next: wrist/arm rig • matched hand control • source release • handbook photo • measured gates'],size=20,color='#b3c1d8')
    repeat(image,48,'introduction','static explanatory card')

    begin=len(sequence)/24
    for i,frame in enumerate(after['frames']):
        image,draw=canvas('1 | Arm + wrist + joint motion','Brahms 68.25–71.75 s • current held-first control • native 24 fps • source-MIDI guide audio')
        image.paste(asset(out/'priority_fixed_wide_frames'/f'f_{i:05d}.png').resize((640,360)),(0,122))
        image.paste(asset(out/'priority_fixed_close_frames'/f'f_{i:05d}.png').resize((640,360)),(640,122))
        draw=ImageDraw.Draw(image)
        text(draw,25,91,['Fixed three-quarter: torso / elbows / wrists'],size=17)
        text(draw,658,91,['Fixed overhead: anatomical fingers / keys'],size=17)
        absolute=after['start']+frame['t']
        text(draw,28,501,[f'Original time {absolute:.3f} s | native frame {i}/83',
            f'Right-hand assigned pitches: {frame["hands"]["R"]["assigned_keys"]}',
            sample_stats(right,i)],size=20,step=41)
        emit(image)
    segments.append(dict(name='native body and hand views',begin=begin,end=len(sequence)/24,kind='native source time, simultaneous fixed cameras',source_start=68.25,source_end=71.75))

    begin=len(sequence)/24
    for i,frame in enumerate(after['frames']):
        image,draw=canvas('2 | Same source, same full-score ledger, one priority change','Replaying the same 3.5 s, both native 24 fps: previous priority (left) / held-key-first (right)')
        image.paste(asset(out/'previous_fixed_close_frames'/f'f_{i:05d}.png').resize((640,360)),(0,122))
        image.paste(asset(out/'priority_fixed_close_frames'/f'f_{i:05d}.png').resize((640,360)),(640,122))
        draw=ImageDraw.Draw(image)
        old=before['frames'][i]
        text(draw,28,91,['PREVIOUS priority | retained source gates'],size=17)
        text(draw,658,91,['HELD-KEY-FIRST | retained source gates'],size=17)
        text(draw,28,501,[f'Pinky assignment {old["hands"]["R"]["assigned_keys"][4]} | E4 stored depth {old["keys"].get("64",0.):.3f}',
            'Correct held ownership: 393 / 400 observations'],size=20,step=41)
        text(draw,658,501,[f'Pinky assignment {frame["hands"]["R"]["assigned_keys"][4]} | E4 stored depth {frame["keys"].get("64",0.):.3f}',
            'Correct held ownership: 400 / 400 observations'],size=20,step=41)
        text(draw,28,606,['Stored depth is not achieved support. Right wrist maximum jerk worsens: 86.7 → 100.8 m/s³.'],size=20,color='#fbbf24')
        emit(image)
    segments.append(dict(name='matched native priority comparison',begin=begin,end=len(sequence)/24,kind='same source passage replay; native time on both sides',source_start=68.25,source_end=71.75))

    image,draw=canvas('3 | Release belongs to the old note, not the next assignment','Explicit STATIC diagnostic: frame 47, original time 70.208 s (+83.3 ms after both notes ended)')
    still=asset(out/'priority_fixed_close_frames'/'f_00047.png');image.paste(still.resize((704,396)),(0,129));draw=ImageDraw.Draw(image)
    l=duty(left,47,37,'release');r=duty(right,47,64,'release')
    text(draw,731,144,['Right pinky moves E4 → D4.',f'Old E4 complete-hand depth: {r["independent_skin_depth"]:.3f}',
        'E4 release duty is fulfilled.', '', 'Left hand moves to the next note.', 'Stored C#2 depth: 0.000',
        f'Complete-hand C#2 depth: {l["independent_skin_depth"]:.3f}', 'Release limit: 0.100 → FAIL'],size=23,step=43)
    text(draw,28,566,['Audit both the historical owner and all hand skin, including crossing triangles.',
        'Reassignment is lawful after release; incidental key actuation is not hidden by it.'],size=20,color='#fbbf24')
    repeat(image,96,'whole-hand release witness','explicit static audited pose')

    photo_path=ROOT/'lab/references/contact_window_20261013/bree_pdf32.png'
    image,draw=canvas('4 | Photographed teaching reference → testable duty','Brée / Leschetizky, 1905 • Fig.16, printed page 20 / PDF page 32 • not a rig render')
    photo=asset(photo_path);photo.thumbnail((620,545));image.paste(photo,(max(0,(640-photo.width)//2),113));draw=ImageDraw.Draw(image)
    text(draw,664,143,['Thumb holds D;', 'index moves C# ↔ D#.', '', 'Engineering consequence:', 'retain held contact while another', 'finger moves across neighboring keys.', '', 'Photo does NOT determine forces,', 'joint-angle limits or clinical comfort.'],size=23,step=45)
    repeat(image,84,'historical reference','static primary-source scan and scoped interpretation')

    plot_path=root/'priority_and_release_findings_v2.png'
    image,draw=canvas('5 | Measure the failure, not just the endpoints','Assignment improves; actual support and release still fail. Native poses do not prove a clear path.')
    plot=asset(plot_path);plot.thumbnail((1240,557));image.paste(plot,((1280-plot.width)//2,112))
    repeat(image,144,'measured diagnostics','static dot/line plot with independent audits')

    image,draw=canvas('NEXT GATE | held + released + collision-free connecting motion','No performance promoted. No enlarged fingers. No easier redraw of the frozen repertoire test.')
    text(draw,38,151,['• Source ownership now survives the frozen passage.',
        '• Full skin catches the released-key mismatch.',
        '• Endpoint-only optimization still fails 9 / 15 interior checks.',
        '• Joint-window search is experimental; dense sampling is not continuous proof.',
        '• Contact and clearance must survive before “smooth and comfortable.”'],size=27,step=62)
    text(draw,38,553,['Website: toymaker.tail2d8af4.ts.net/band/#rig-realism'],size=23,color='#b3c1d8')
    repeat(image,72,'limits and next gate','static honest closing card')

    # Synthetic original-score guide audio only for the two real-time 3.5 s motion segments.
    midi_path=ROOT/'examples/piano/brahms_intermezzo_op118_no2.mid';inputs[str(midi_path.relative_to(ROOT))]=sha(midi_path)
    notes=midi.read(str(midi_path));guide=synth.render(notes,start=68.25,dur=3.5,speed=1.,sustain=False)
    soundtrack=np.zeros((len(sequence)*synth.SR//24,2),dtype=np.float32)
    for segment in segments:
        if 'source_start' in segment:
            start=round(segment['begin']*synth.SR);count=min(len(guide),round((segment['end']-segment['begin'])*synth.SR))
            soundtrack[start:start+count]=guide[:count]*.5
    wav=out/'original_score_guide.wav';synth.write_wav(wav,soundtrack)
    video=out/'piano_rig_systems_rough.mp4'
    subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-n','-framerate','24','-i',str(frames_dir/'f_%05d.png'),
        '-i',str(wav),'-c:v','libx264','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart','-shortest',str(video)],check=True)
    save(out/'showcase_receipt.json',dict(schema='piano-rig-system-showcase/v1',status='reported',
        input_sha256=inputs,code_sha256=sha(Path(__file__)),output=str(video.relative_to(ROOT)),output_sha256=sha(video),
        frames=len(sequence),fps=24,seconds=len(sequence)/24,segments=segments,
        guide_audio='Synthetic original MIDI only; not audio proof of key actuation. Same passage replayed in matched comparison.',
        motion_retained_at_native_source_times=True,cameras_fixed=True,interpolated_motion=False,
        static_cards_disclosed=True,continuous_time_certified=False,comfort_validated=False,performance_accepted=False,rig_promoted=False))
    # Poster uses a real native pose; contact not inferred from it.
    poster=Image.open(out/'priority_fixed_close_frames/f_00043.png').convert('RGB');poster.save(out/'piano_rig_systems_poster.jpg',quality=88)
    print(video)


if __name__=='__main__':main()
