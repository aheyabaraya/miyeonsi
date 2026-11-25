import re,sys,os
ALLOW={'flustered':{'+5','0','−5'},'anger':{'−5'},'flutter':{'+5'},'moved':{'+5'},'sulk':{'−5'},'hurt':{'−5'},'jealousy':{'0'},'disappointment':{'0'},'wariness':{'+5','0','−5'}}
OLD=['untilSoothed','nextMeeting','두 번 연속','우선순위','지속 |','duration']
for f in sys.argv[1:]:
    s=open(f).read(); a=s.find('## 7.'); b=s.find('## 8.'); sec=s[a:b]
    bad=[]; n=0
    for line in sec.splitlines():
        if not line.startswith('|'): continue
        cells=[c.strip() for c in line.strip('|').split('|')]
        for i,c in enumerate(cells):
            for m in re.finditer(r'([+−-]5|(?<![\d+−-])0(?!\d))\s*`(\w+)`',c):
                sc=m.group(1).replace('-','−'); tag=m.group(2)
                if tag in ALLOW: n+=1; 
                if tag in ALLOW and sc not in ALLOW[tag]: bad.append((sc,tag,line[:90]))
        # separate score and tag columns: find score cell then a tag-only cell after it
        idx=[i for i,c in enumerate(cells) if re.fullmatch(r'[+−-]5|0',c)]
        tags=[t for c in cells[idx[-1]+1:] for t in re.findall(r'^`(\w+)`$',c)] if idx else []
        if idx and tags:
            sc=cells[idx[-1]].replace('-','−'); tag=tags[0]; n+=1
            if tag in ALLOW and sc not in ALLOW[tag]: bad.append((sc,tag,line[:90]))
    old=[o for o in OLD if o in sec]
    hdr=re.search(r'version: (\d+)',s).group(1)
    print(os.path.basename(f),'v'+hdr,'tagChecks',n,'bad',len(bad),'oldTerms',old)
    for x in bad[:5]: print('   ',x)
