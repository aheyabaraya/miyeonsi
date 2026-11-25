import json,re,sys,os
import pathlib
R=str(pathlib.Path(__file__).resolve().parent.parent/'registry'/'situation_tags.json')
reg=json.load(open(R)); intents={i['intent_id']:i['situation_tag_id'] for i in reg['option_intents']}; tags={t['situation_tag_id'] for t in reg['situation_tags']}
ALLOW={'flustered':{'+5','0','−5'},'anger':{'−5'},'flutter':{'+5'},'moved':{'+5'},'sulk':{'−5'},'hurt':{'−5'},'jealousy':{'0'},'disappointment':{'0'},'wariness':{'+5','0','−5'}}
norm=lambda v:v.strip().replace('-','−').replace('+0','0')
for f in sys.argv[1:]:
    s=open(f).read(); a=s.find('### 7.5'); b=s.find('### 7.6'); sec=s[a:b]
    rows=[l for l in sec.splitlines() if l.startswith('| `') and len(l.strip('|').split('|'))>=7 and re.search(r'`[a-z_]+\.[a-z_]+`',l.split('|')[2])]
    bad=[]; seen=[]
    for l in rows:
        c=[x.strip() for x in l.strip('|').split('|')]
        tag=c[0].strip('`'); iid=re.search(r'`([a-z_]+\.[a-z_]+)`',c[1]); iid=iid.group(1) if iid else None
        d=norm(c[2]); v=norm(c[3]); t=c[4].strip('`')
        if tag not in tags: bad.append(('unknown tag',tag))
        if iid not in intents: bad.append(('unknown intent',iid))
        elif intents[iid]!=tag: bad.append(('intent/tag mismatch',iid,tag))
        if v not in {'+5','0','−5'}: bad.append(('bad value',v))
        if d==v: bad.append(('trap equals default',iid))
        if t in ALLOW and v not in ALLOW[t]: bad.append(('tag/score',t,v))
        seen.append((tag,iid,v))
    stale=re.findall(r'맞바꾼|맞바꿈|맞바뀐|뒤바뀐다|결과가 바뀐다',s.split('changes:')[0]+s[s.find('---',4):])
    stale=[x for x in stale if True]
    body=s[s.find('---',4):]
    stale=[m for m in re.findall(r'[^\n]*(?:맞바꾼|맞바꿈|맞바뀐|뒤바뀐다)[^\n]*',body) if 'F23' not in m and '없앰' not in m and '대체' not in m]
    tagsUsed=sorted({x[0] for x in seen})
    print(os.path.basename(f),'trapRows',len(rows),'tags',tagsUsed,'bad',bad[:4],'staleSwapLines',len(stale))
    for x in stale[:2]: print('   ',x[:120])
