"""Burn readable clip/score timecodes and frame indices into a verified render.

This separate export step can wait for a running renderer's receipt without
changing the renderer or its pinned source. Source clock mapping is only valid
for continuous real-time footage, never padded/slow diagnostic comparisons.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf'


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def probe(path):
    return json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-count_frames',
             '-show_streams', '-show_format', '-of', 'json', str(path)]))


def timecode(seconds, fps):
    value = float(seconds) * fps
    if value < 0 or abs(value - round(value)) > 1e-7:
        raise ValueError('Source start must align to an exact nonnegative frame')
    total = round(value)
    whole, frame = divmod(total, fps)
    minutes, second = divmod(whole, 60)
    hour, minute = divmod(minutes, 60)
    return f'{hour:02d}\\:{minute:02d}\\:{second:02d}\\:{frame:02d}'


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--video', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--source-start', type=float,
                   help='Original score seconds; only for continuous real-time footage')
    p.add_argument('--fps', type=int, default=24)
    p.add_argument('--ready-receipt', type=Path)
    p.add_argument('--wait-seconds', type=int, default=21600)
    p.add_argument('--expect-seconds', type=float)
    args = p.parse_args()
    if args.fps <= 0 or args.wait_seconds < 0:
        p.error('Positive fps and nonnegative wait required')
    output = args.out.resolve()
    receipt = output.with_suffix('.TIMESTAMPS.json')
    if output.exists() or receipt.exists():
        raise FileExistsError(output)
    zero = timecode(0, args.fps)
    source = timecode(args.source_start, args.fps) if args.source_start is not None else None
    if args.ready_receipt:
        print('TIMESTAMP_EXPORT_WAITING_FOR_VERIFIED_RENDER', args.ready_receipt, flush=True)
        deadline = time.monotonic() + args.wait_seconds
        while not args.ready_receipt.exists():
            if time.monotonic() >= deadline:
                raise TimeoutError('Renderer did not produce acceptance receipt')
            time.sleep(15)
        ready = json.loads(args.ready_receipt.read_text())
        if ready.get('status') != 'rough_render_export_verified' or ready.get('full_decode_errors') != 0:
            raise ValueError('Input renderer receipt is not a verified export')
        if ready.get('video_sha256') != sha(args.video):
            raise ValueError('Input video hash does not match renderer receipt')
        if args.source_start is not None and (ready.get('source_audio_start') != args.source_start
                or ready.get('playback_speed') != 1 or ready.get('loops') != 0):
            raise ValueError('Score clock cannot be mapped to this input')
    before = probe(args.video)
    vin = next(s for s in before['streams'] if s['codec_type'] == 'video')
    if vin['avg_frame_rate'] != f'{args.fps}/1':
        raise ValueError('Timecode fps does not match input')
    if args.expect_seconds is not None and abs(float(vin['duration']) - args.expect_seconds) > .05:
        raise ValueError('Input duration does not match request')
    digest = sha(args.video)
    # Timecode is HH:MM:SS:FF, non-drop-frame. Frame index is zero-based.
    filters = ["drawbox=x=12:y=h-88:w=720:h=76:color=black@0.75:t=fill",
               f"drawtext=fontfile={FONT}:text='CLIP ':timecode='{zero}':r={args.fps}:"
               "x=22:y=h-78:fontsize=22:fontcolor=white"]
    if source is not None:
        filters.append(f"drawtext=fontfile={FONT}:text='SCORE ':timecode='{source}':r={args.fps}:"
                       "x=22:y=h-47:fontsize=22:fontcolor=white")
    filters.append(f"drawtext=fontfile={FONT}:text='FRAME %{{eif\\:n\\:d\\:4}} / {args.fps} fps':"
                   "x=420:y=h-78:fontsize=18:fontcolor=white")
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg','-v','error','-nostdin','-n','-i',str(args.video),
           '-map','0:v:0','-map','0:a?','-vf',','.join(filters),
           '-c:v','libx264','-threads','2','-preset','veryfast','-crf','20',
           '-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',str(output)],check=True)
    after = probe(output)
    vout = next(s for s in after['streams'] if s['codec_type'] == 'video')
    for key in ('width','height','avg_frame_rate','nb_read_frames'):
        if vout[key] != vin[key]:
            raise ValueError('Timestamp export altered '+key)
    if abs(float(vout['duration'])-float(vin['duration'])) > .001:
        raise ValueError('Timestamp export altered duration')
    audio_before = [s for s in before['streams'] if s['codec_type']=='audio']
    audio_after = [s for s in after['streams'] if s['codec_type']=='audio']
    if len(audio_before) != len(audio_after):
        raise ValueError('Timestamp export lost audio')
    for a,b in zip(audio_before,audio_after):
        if (a['codec_name'],a['sample_rate'],a['channels']) != (b['codec_name'],b['sample_rate'],b['channels']):
            raise ValueError('Timestamp export changed copied audio format')
    decoded = subprocess.run(['ffmpeg','-v','error','-i',str(output),'-f','null','-'],capture_output=True,text=True)
    if decoded.returncode or decoded.stderr:
        raise ValueError('Timestamp movie decode failed: '+decoded.stderr)
    if sha(args.video) != digest:
        raise ValueError('Input changed during timestamp export')
    result = dict(status='timestamp_export_verified', input=str(args.video.resolve()),
         input_sha256=digest, output_sha256=sha(output), ffprobe=after,
         timecode_format='HH:MM:SS:FF (non-drop-frame)', fps=args.fps,
         source_start_seconds=args.source_start, clip_start_seconds=0,
         zero_based_frame_index=True, audio_stream_copied=True, full_decode_errors=0,
         performance_accepted=False)
    receipt.write_text(json.dumps(result,indent=2)+'\n')
    print('TIMESTAMP_EXPORT_PASS', output, flush=True)


if __name__ == '__main__':
    main()
