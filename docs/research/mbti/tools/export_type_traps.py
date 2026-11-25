import re,json,glob,os,sys
D=sys.argv[1]; out=[]
for f in sorted(glob.glob(D+'/types/[EI]*.md')):
    t=os.path.basename(f)[:4]; s=open(f).read(); ver=int(re.search(r'^version: (\d+)',s,re.M).group(1))
    sec=s[s.find('### 7.5'):s.find('### 7.6')]
    hints={}
    for l in sec.splitlines():
        c=[x.strip() for x in l.strip('|').split('|')]
        if l.startswith('| `') and len(c)==3: hints[c[0].strip('`')]=(c[1],c[2])
    for l in sec.splitlines():
        c=[x.strip() for x in l.strip('|').split('|')]
        if not (l.startswith('| `') and len(c)>=7): continue
        m=re.search(r'`([a-z_]+\.[a-z_]+)`',c[1])
        if not m: continue
        tag=c[0].strip('`'); iid=m.group(1); v=int(c[3].replace('−','-').replace('+',''))
        tagv=c[4].strip('`'); tagv=None if tagv in ('없음','') else tagv
        out.append({"trap_id":f"trap.{t}.{iid}","mbti":t,"situation_tag_id":tag,"intent_id":iid,"delta":v,"emotion_tag":tagv,
          "type_doc_ref":f"docs/research/mbti/types/{t}.md#7.5 (v{ver})","evidence":c[6],
          "hint_text_key":f"trap.{t}.{tag}.hint","journal_text_key":f"trap.{t}.{tag}.journal",
          "hint_text_draft":hints.get(tag,(None,None))[0],"journal_text_draft":hints.get(tag,(None,None))[1]})
json.dump({"generatedFrom":"docs/research/mbti/types/*.md section 7.5","note":"Generated; edit the type documents, then regenerate. Hint/journal texts are drafts for writers.","type_traps":out},open(D+'/registry/type_traps.json','w'),ensure_ascii=False,indent=1)
print(len(out),'rows', len({r['mbti'] for r in out}),'types', sum(1 for r in out if not r['hint_text_draft']),'missingHints')
