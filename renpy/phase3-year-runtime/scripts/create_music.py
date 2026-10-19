"""Original procedural ambient composition; no external recordings or melody inputs."""
import math, wave, array, pathlib, subprocess
root=pathlib.Path(__file__).resolve().parents[1]
rate=22050; seconds=48; samples=array.array('f',[0])*(rate*seconds)
# A restrained four-chord cycle. Every voice is a decaying additive synthesizer.
chords=[(48,55,60,64,67),(45,52,57,60,64),(41,48,53,57,60),(43,50,55,59,62)]
for bar in range(8):
 chord=chords[bar%4]
 for step in range(8):
  midi=chord[[0,2,3,4,1,3,2,4][step]]+(12 if step%3 else 0)
  freq=440*2**((midi-69)/12); start=int((bar*6+step*.75)*rate)
  for i in range(min(rate*5,len(samples)-start)):
   t=i/rate
   env=(1-math.exp(-t*25))*math.exp(-t*1.1)
   tone=math.sin(math.tau*freq*t)+.22*math.sin(math.tau*freq*2*t)*math.exp(-t*1.5)+.07*math.sin(math.tau*freq*3*t)
   samples[start+i]+=tone*env*.065
# short soft fade and loop-safe end silence rather than a loud seam
pcm=array.array('h')
for i,s in enumerate(samples):
 t=i/rate; gain=min(1,t/2,(seconds-t)/3)
 pcm.append(round(max(-1,min(1,s*gain))*32760))
p=root/'game/audio/quiet-pages.wav'
with wave.open(str(p),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(pcm.tobytes())
subprocess.run(['ffmpeg','-y','-hide_banner','-loglevel','error','-i',str(p),'-c:a','libvorbis','-q:a','4',str(p.with_suffix('.ogg'))],check=True)
p.unlink()
