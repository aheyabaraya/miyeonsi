from PIL import Image
from pathlib import Path
import json,hashlib,statistics
p=Path('production-work/phase7-all-event-modules/loomhq-miyeonsi-game/docs/history/2026-10-10-remote/docs/sources/derived/page-14-mbti-affinity-chart.png')
im=Image.open(p).convert('RGB'); types='INFP ENFP INFJ ENFJ INTJ ENTJ INTP ENTP ISFP ESFP ISTP ESTP ISFJ ESFJ ISTJ ESTJ'.split()
# Read cell interiors only. Palette mapping is source text p14.
palette={0:(193,51,23),10:(252,240,68),20:(173,212,105),30:(78,181,102),40:(62,186,248)}
rows=[]; samples=[]
for r in range(16):
 row=[]
 for c in range(16):
  x=round(155+(c+.5)*(881-155)/16);y=round(44+(r+.5)*(456-44)/16)
  px=[im.getpixel((x+dx,y+dy)) for dx in range(-3,4) for dy in range(-3,4)]
  rgb=tuple(statistics.median(v[k] for v in px) for k in range(3))
  dist=sorted((sum((rgb[k]-v[k])**2 for k in range(3)),score) for score,v in palette.items())
  assert dist[1][0]-dist[0][0]>1000,(r,c,rgb,dist)
  row.append(dist[0][1]);samples.append({'row':r,'col':c,'x':x,'y':y,'rgb':rgb,'value':dist[0][1]})
 rows.append(row)
# Separate manual transcription from displayed source image, color initials B/D/L/Y/R.
manual=['DDDBDBDDRRRRRRRR','DDBDBDDDRRRRRRRR','DBDDDDDBRRRRRRRR','BDDDDDDDBRRRRRRR','DBDDDDDBLLLLYYYY','BDDDDDBDLLLLYYYY','DDDDDBDDLLLLYYYB','DDBDBDDDLLLLYYYY','RRRBLLLLYYYYLBLB','RRRRLLLLYYYYBLBL','RRRRLLLLYYYYLBLB','RRRRLLLLYYYYBLLL','RRRRYLYYLBLBDDDD','RRRRYLYYBLBLDDDD','RRRRYLYYLBLLDDDD','RRRRYLBYBLBLDDDD']
conv={'B':40,'D':30,'L':20,'Y':10,'R':0}
assert rows==[[conv[ch] for ch in s] for s in manual], 'Manual and pixel transcription differ'
out={'schemaVersion':1,'status':'recovered-source-with-approved-axis','rowRole':'playerMBTI','columnRole':'characterMBTI','types':types,'values':rows,'source':str(p),'sourceSHA256':hashlib.sha256(p.read_bytes()).hexdigest(),'legendProvenance': {'sourcePage':14,'directPDFExtraction':'pdftotext -f 14 -l 14 -layout source.pdf; lines10,12','values':{'blue':40,'darkGreen':30,'lightGreen':20,'yellow':10,'red':0}},'verification':{'cells':256,'pixelMedianAndManualTranscriptionMismatches':0,'asymmetricDirectedCells':sum(rows[i][j]!=rows[j][i] for i in range(16) for j in range(16))}}
Path('next-step-planning/mbti-affinity-approved.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
Path('next-step-planning/mbti-affinity-pixel-evidence.json').write_text(json.dumps(samples,indent=2)+'\n')
print(json.dumps(out['verification']));print('\n'.join(str(r) for r in rows))
