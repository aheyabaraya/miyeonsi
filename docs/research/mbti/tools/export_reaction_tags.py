import re,json,glob,os,sys
D=sys.argv[1]; out=[]; probs=[]
def cells(l): return [x.strip() for x in l.strip().strip('|').split('|')]
def tagof(x):
    m=re.search(r'`(\w+)`',x); return m.group(1) if m else None
def sc(x):
    m=re.search(r'([+−-]5|(?<![\d])0(?![\d]))',x); return int(m.group(1).replace('−','-').replace('+','')) if m else None
for f in sorted(glob.glob(D+'/types/[EI]*.md')):
    t=os.path.basename(f)[:4]; s=open(f).read(); ver=int(re.search(r'^version: (\d+)',s,re.M).group(1))
    def sec(a,b): i=s.find(a); return s[i:s.find(b,i+1)] if i>=0 else ''
    ref=lambda n:f"docs/research/mbti/types/{t}.md#{n} (v{ver})"
    for l in sec('### 7.1','### 7.2').splitlines():
        c=cells(l)
        if l.startswith('|') and len(c)>=3 and c[0] in list('EISNTFJP'):
            out.append({"mbti":t,"reaction_kind":f"pole:{c[0]}","delta":sc(c[1]),"emotion_tag":tagof(c[2]),"summary":c[3] if len(c)>3 else "","type_doc_ref":ref('7.1')})
    for l in sec('### 7.2','### 7.3').splitlines():
        c=cells(l)
        if not l.startswith('|') or len(c)<2 or c[0] in ('반응 종류','---') or set(c[0])<=set('-'): continue
        k='keep_high_stakes' if '기대' in c[0] else 'first_meet_zero' if '시작 호감' in c[0] else 'keep' if '보통' in c[0] else None
        if k: out.append({"mbti":t,"reaction_kind":k,"delta":0 if k!='first_meet_zero' else None,"emotion_tag":tagof(c[1]),"summary":c[2] if len(c)>2 else "","type_doc_ref":ref('7.2')})
        else: probs.append((t,'7.2',c[0][:30]))
    for l in sec('### 7.3','### 7.4').splitlines():
        c=cells(l)
        if not l.startswith('|') or len(c)<4 or c[0] in ('종류',) or set(c[0])<=set('-'): continue
        d=sc(c[1]); 
        if d is None: probs.append((t,'7.3',c[0][:30])); continue
        kind='favors_other' if '편듦' in c[0] or '편든' in c[0] else ('quality_neg' if d<0 else 'quality_pos')
        out.append({"mbti":t,"reaction_kind":kind,"quality_label":c[0],"delta":d,"emotion_tag":tagof(c[2]),"summary":c[3],"type_doc_ref":ref('7.3')})
json.dump({"generatedFrom":"docs/research/mbti/types/*.md sections 7.1-7.3","note":"Generated (G2 type_reaction_tag). Edit the type documents, then regenerate. delta for pole kinds is the 03 rule result; for quality rows it is the writer default example.","type_reaction_tags":out},open(D+'/registry/type_reaction_tags.json','w'),ensure_ascii=False,indent=1)
from collections import Counter
c=Counter(r['mbti'] for r in out); print(len(out),'rows'); print(dict(c)); print('unparsed',probs[:10])
