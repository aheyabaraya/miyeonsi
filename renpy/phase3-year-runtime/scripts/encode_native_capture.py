#!/usr/bin/env python3
"""Encode timestamped native engine frames with no generated/interpolated frames or audio."""
import json,pathlib,subprocess,sys,hashlib
source=pathlib.Path(sys.argv[1]).resolve();out=pathlib.Path(sys.argv[2]).resolve()
frames=json.loads((source/'frames.json').read_text());assert len(frames)>1
manifest=out.with_suffix('.ffconcat')
lines=['ffconcat version 1.0']
for i,f in enumerate(frames):
 p=source/f['file'];assert p.is_file()
 duration=(frames[i+1]['timestamp']-f['timestamp']) if i+1<len(frames) else .05
 assert duration>0
 lines.extend(["file '%s'"%str(p).replace("'","'\\''"), 'option framerate 1000', 'duration %.9f'%duration])
lines.append("file '%s'"%(source/frames[-1]['file']))
manifest.write_text('\n'.join(lines)+'\n')
subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-f','concat','-safe','0','-i',str(manifest),'-fps_mode','cfr','-r','30','-c:v','libx264','-preset','medium','-crf','20','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart','-video_track_timescale','1000000',str(out)],check=True)
probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(out)]))
report={'file':out.name,'sizeBytes':out.stat().st_size,'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'sourceFrames':len(frames),'nativeTimeSpan':frames[-1]['timestamp']-frames[0]['timestamp'],'capture':'Native RenPy SDL software render frames; 30 fps container repeats/holds captured frames at their wall-clock timestamps; no motion interpolation, no audio recording','sourceStates':list(dict.fromkeys(f['nodeID'] for f in frames)),'affectionValues':sorted(set(f['affection'] for f in frames)),'speakingFrames':sum(bool(f['speaking']) for f in frames),'probe':probe}
out.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='probe'},ensure_ascii=False,indent=2))
