// Display-only scene editor. Validation and game writes remain in the local developer command.
import {GraphView,KIND_LABEL} from './graph.js';   // node graph view, wired at the end of this file
// Korean labels for weather and time-of-day codes (display only; the stored value stays the code).
const KO={clear:'맑음',cloudy:'흐림',windy:'바람',rain:'비',after_rain:'비 갠 뒤',snow:'눈',morning:'아침',noon:'낮',afternoon:'오후',sunset:'해 질 녘',evening:'저녁',night:'밤'};
const $ = id => document.getElementById(id);
const config = window.COLLAB_CONFIG || {};
const pendingKey = 'miyeonsi.collab.pending.v2';
const authorKey = 'miyeonsi.collab.author';
let site, baseSite, chapter, scene, selected = 0, tab = 'lines';
let pending = JSON.parse(localStorage.getItem(pendingKey) || '[]');
const files = new Map();

function fileDB() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('miyeonsi-collab-files', 1);
    request.onupgradeneeded = () => request.result.createObjectStore('files');
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(Error('브라우저 파일 저장소를 열지 못했습니다.'));
  });
}
async function filePut(id, file) {
  files.set(id, file);
  const db = await fileDB();
  await new Promise((resolve, reject) => { const tx = db.transaction('files', 'readwrite'); tx.objectStore('files').put(file, id); tx.oncomplete = resolve; tx.onerror = reject; });
  db.close();
}
async function fileGet(id) {
  if (files.has(id)) return files.get(id);
  const db = await fileDB();
  const value = await new Promise((resolve, reject) => { const tx = db.transaction('files'); const req = tx.objectStore('files').get(id); req.onsuccess = () => resolve(req.result); req.onerror = reject; });
  db.close(); return value;
}
function save() { localStorage.setItem(pendingKey, JSON.stringify(pending)); renderPending(); graphBadges(); }
function applyVisual(op) {
  const sc=site.chapters.flatMap(c=>c.scenes).find(s=>s.id===op.scene); if(!sc)return;
  if(op.op==='line.insert'||op.op==='line.delete'){
    const parent=op.path.slice(0,op.path.lastIndexOf('/')),at=Number(op.path.slice(op.path.lastIndexOf('/')+1));
    if(op.op==='line.delete'){
      const pos=sc.rows.findIndex(r=>r.lineArray===parent&&r.path.startsWith(`${parent}/${at}/`));if(pos>=0)sc.rows.splice(pos,1);
    }
    for(const row of sc.rows.filter(r=>r.lineArray===parent))for(const key of ['path','speakerPath']){
      const value=row[key];if(!value)continue;const match=value.match(new RegExp(`^${parent.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')}/(\\d+)/`));
      if(match&&Number(match[1])>=(op.op==='line.insert'?at:at+1))row[key]=`${parent}/${Number(match[1])+(op.op==='line.insert'?1:-1)}/${value.slice(match[0].length)}`;
    }
    if(op.op==='line.insert'){
      const row={path:`${parent}/${at}/text`,group:'본문',speaker:op.speaker,speakerPath:`${parent}/${at}/speaker`,text:op.text,lineArray:parent};
      const next=sc.rows.findIndex(r=>r.lineArray===parent&&Number(r.path.split('/').at(-2))>=at);
      sc.rows.splice(next<0?sc.rows.length:next,0,row);
    }
  }
  if(op.op==='line.set'){const row=sc.rows.find(r=>r.path===op.path||r.speakerPath===op.path);if(row){if(row.path===op.path)row.text=op.value;else row.speaker=op.value;}}
  if(op.op==='line.voiceException'){const row=sc.rows.find(r=>r.path===op.path+'/text');if(row)row.exception=op.value;}
  if(op.op==='scene.set'){if(op.field.startsWith('slotRoles.'))sc.planning.slotRoles[op.field.slice(10)]=op.value;else sc.planning[op.field]=op.value;}
  if(op.op==='art.background')sc.background=site.backgrounds.find(b=>b.id===op.id);
  if(op.op==='sound.scene')Object.assign(sc.audio,Object.fromEntries(Object.entries(op).filter(([k])=>['bgm','ambience','volume'].includes(k))));
}
function rebuildVisual(){const chapterId=chapter?.id,sceneId=scene?.id;site=structuredClone(baseSite);pending.forEach(p=>applyVisual(p.op));
  chapter=site.chapters.find(c=>c.id===chapterId)||site.chapters[0];scene=chapter.scenes.find(s=>s.id===sceneId)||chapter.scenes[0];preview();renderEditor();}
function add(op, description, fileId) {
  pending.push({op, chapter: chapter.id, sceneId: scene.id, description, fileId: fileId || null}); save();
  if(op.op==='line.insert'||op.op==='line.delete'){applyVisual(op);selected=Math.min(selected,scene.rows.length-1);preview();renderEditor();}
  $('status').textContent = '변경을 보낼 목록에 넣었습니다.';
}
function make(tag, text, parent, className) { const el = document.createElement(tag); if (text != null) el.textContent = text; if (className) el.className = className; parent.append(el); return el; }
function field(label, value, onChange, multiline=false) {
  const wrap = make('label', label, $('editor'), 'field');
  const control = make(multiline ? 'textarea' : 'input', null, wrap);
  control.value = value ?? ''; control.onchange = () => onChange(control.value); return control;
}
function select(label, options, value, onChange) {
  const wrap = make('label', label, $('editor'), 'field');
  const box = make('select', null, wrap);
  for (const [id, title] of options) { const option = make('option', title, box); option.value = id; }
  box.value = value ?? ''; box.onchange = () => onChange(box.value); return box;
}
function button(label, action) { make('button', label, $('editor')).onclick = action; }
function currentRows() { return scene.rows; }
function scale() { $('stage').style.transform = `scale(${$('stage').parentElement.clientWidth / 1600})`; }
function preview() {
  scale(); $('sceneTitle').textContent = `${chapter.title} · ${scene.title}`;
  $('badge').textContent = `${scene.date} ${scene.clock} · ${KO[scene.weather]||scene.weather} · ${scene.place}`;
  $('bg').src = scene.background?.path || '';
  $('portraits').replaceChildren();
  const present = scene.present.filter(id => site.casts.some(c => c.castID === id && c.portrait));
  const centers = {1:[800],2:[528,1072],3:[320,800,1280]}[Math.min(present.length,3)] || [];
  present.slice(0,3).forEach((id,index) => {
    const cast = site.casts.find(c => c.castID === id); const img = make('img', null, $('portraits'));
    img.src = cast.portrait; img.alt = cast.nameKo; img.style.left = `${centers[index]}px`;
  });
  const row = currentRows()[selected];
  const speaker = site.speakers.find(s => s.id === row?.speaker);
  $('speaker').textContent = speaker?.nameKo || row?.speaker || '서술';
  $('speaker').style.color = speaker?.color || '#3154a5'; $('spoken').textContent = row?.text || '';
  $('lineList').replaceChildren();
  currentRows().forEach((item,index) => {
    const b = make('button', `${index+1}. ${rowTags(item)}${item.text}`, $('lineList'), 'linepick' + (index===selected?' selected':''));
    b.onclick = () => { selected=index; preview(); renderEditor(); };
  });
}
// Generation frame PR 6 shapes: a body line's turn ID and a keyed reaction line (variant) shown as labels.
function shortTurn(turn){return turn.match(/\.(t\d+|talk\d+\.[a-z])$/)?.[1]||turn;}
function rowTags(row){return `${row.turn?`[차례 ${shortTurn(row.turn)}] `:''}${row.variantKey?`[변형 ${row.variantKo||row.variantKey}] `:''}${row.locked?'[잠김] ':''}`;}
function rights() {
  const box = $('editor'); make('p','올린 파일은 개발자가 권리를 확인한 뒤 반영합니다.',box,'hint');
  const creator = field('만든 사람', $('author').value || '', () => {});
  const source = select('출처', site.allowed.sourceKind.map(v=>[v,v]), 'generated', () => {});
  const terms = field('이용 조건', '', () => {});
  const proof = field('권리 근거', '', () => {});
  const credit = field('표기할 이름', '', () => {});
  const status = select('권리 상태', [['unknown','확인 전'],['private_only','비공개 전용']], 'unknown', () => {});
  return () => ({creator:creator.value,sourceKind:source.value,licenseTerms:terms.value,licenseProof:proof.value,attribution:credit.value,rightsStatus:status.value});
}
function upload(label, accept, kind, buildOp) {
  const wrap = make('label', label, $('editor'), 'field'); const input = make('input', null, wrap); input.type='file'; input.accept=accept;
  const getRights = rights();
  button('파일을 변경 목록에 추가', async () => {
    const file = input.files[0]; if (!file) return;
    const max={image:4,video:40,audio:15}[kind]*1024*1024;
    if(file.size>max){$('status').textContent=`파일 크기는 ${max/1024/1024}MB 이하로 해 주세요.`;return;}
    if (!getRights().creator.trim()) { $('status').textContent='만든 사람을 적어 주세요.'; return; }
    const id = crypto.randomUUID(); await filePut(id,file);
    add(buildOp(file,getRights()), `${label}: ${file.name}`,id);
  });
}
function renderEditor() {
  $('editor').replaceChildren();
  document.querySelectorAll('[data-tab]').forEach(b => b.classList.toggle('active', b.dataset.tab===tab));
  const row = currentRows()[selected];
  if (tab==='lines') {
    if (!row) return;
    if (row.variantKey) make('p',`변형 줄: ${row.variantKo||''} (키 ${row.variantKey}). 게임에서 이 상태일 때만 기본 줄 대신 나옵니다.`,$('editor'),'hint');
    if (row.turn) make('p',`본문 차례 ${shortTurn(row.turn)} (${row.turn}). 차례 ID는 고치지 않습니다.`,$('editor'),'hint');
    if (row.locked) { make('p','검토를 통과해 원고에 들어간 생성 대사입니다. 여기서는 고칠 수 없습니다. 바꾸려면 원고 검토에서 새 후보를 보거나 개발자에게 되돌리기를 요청해 주세요.',$('editor'),'hint'); return; }
    field('대사 또는 선택지 문구',row.text,value=>{ add({op:'line.set',scene:scene.id,path:row.path,value},'대사 수정'); row.text=value; preview(); },true);
    if (row.speakerPath) select('말하는 사람',site.speakers.map(s=>[s.id,s.nameKo]),row.speaker,value=>{
      add({op:'line.set',scene:scene.id,path:row.speakerPath,value},'화자 변경'); row.speaker=value; preview();
    });
    if (row.lineArray) {
      const box=make('label','일부러 말투 규칙을 벗어난 줄 (작가 예외 요청)',$('editor'),'field');
      const input=make('input',null,box); input.type='checkbox'; input.checked=!!row.exception;
      input.onchange=()=>{ row.exception=input.checked; add({op:'line.voiceException',scene:scene.id,path:row.path.replace(/\/text$/,''),value:input.checked},'작가 예외 요청'); };
      button('이 줄 뒤에 한 줄 추가',()=>{ const path=row.path.replace(/\/text$/,''); const index=Number(path.split('/').pop())+1;
        add({op:'line.insert',scene:scene.id,path:`${row.lineArray}/${index}`,speaker:row.speaker||'narrator',text:'새 대사'},'대사 추가');
      });
      button('이 줄 삭제',()=>add({op:'line.delete',scene:scene.id,path:row.path.replace(/\/text$/,'')},'대사 삭제'));
    }
  } else if (tab==='art') {
    select('배경 고르기',site.backgrounds.map(b=>[b.id,b.labelKo]),scene.background?.id,id=>{
      add({op:'art.background',scene:scene.id,id},'배경 변경'); scene.background=site.backgrounds.find(b=>b.id===id); preview();
    });
    upload('배경 올리기 (1600×900 JPEG)', '.jpg,.jpeg','image',(file,rights)=>({op:'art.uploadBackground',scene:scene.id,id:`bg.collab.${crypto.randomUUID().slice(0,8)}`,labelKo:file.name,file:'',rights}));
    const videoMode=select('영상 방식',[['background','배경 반복'],['cutin','장면 시작 컷인']],'background',()=>{});
    upload('장면 영상 올리기', '.webm,.mp4','video',(file,rights)=>({op:'art.video',scene:scene.id,file:'',mode:videoMode.value,rights}));
    for(const castId of scene.present) upload(`${site.casts.find(c=>c.castID===castId)?.nameKo||castId} 초상 올리기 (PNG)`,'.png','image',(file,rights)=>({op:'art.portrait',castID:castId,file:'',rights}));
  } else if (tab==='plan') {
    for(const [key,label] of [['situationKo','상황'],['moodKo','분위기'],['clock','시각'],['spot','자리 이름']])
      field(label,scene.planning[key],value=>{add({op:'scene.set',scene:scene.id,field:key,value},`${label} 변경`);scene.planning[key]=value;preview();},key==='situationKo'||key==='moodKo');
    for(const [key,label] of [['weather','날씨'],['timeOfDay','때']])
      select(label,site.allowed[key].map(v=>[v,KO[v]||v]),scene.planning[key],value=>{add({op:'scene.set',scene:scene.id,field:key,value},`${label} 변경`);scene.planning[key]=value;preview();});
    for(const [slot,value] of Object.entries(scene.planning.slotRoles||{})) field(`${slot} 역할`,value,v=>add({op:'scene.set',scene:scene.id,field:`slotRoles.${slot}`,value:v},'자리 역할 변경'));
  } else {
    const options=kind=>[['keep','그대로'],['stop','끄기'],...site.audio.filter(a=>a.kind===kind).map(a=>[a.id,a.labelKo])];
    select('배경 음악',options('bgm'),scene.audio.bgm,value=>add({op:'sound.scene',scene:scene.id,bgm:value},'배경 음악 변경'));
    select('환경음',[['none','없음'],...site.audio.filter(a=>a.kind==='ambience').map(a=>[a.id,a.labelKo])],scene.audio.ambience||'none',value=>add({op:'sound.scene',scene:scene.id,ambience:value},'환경음 변경'));
    const audioKind=select('올릴 소리 종류',[['bgm','배경 음악'],['ambience','환경음']],'bgm',()=>{});
    upload('소리 올리기 (OGG)','.ogg','audio',(file,rights)=>({op:'sound.upload',id:`asset.audio.collab_${crypto.randomUUID().slice(0,8)}`,kind:audioKind.value,labelKo:file.name,file:'',rights}));
  }
}
function renderPending(){ const root=$('pending');root.replaceChildren();if(!pending.length)make('p','아직 변경이 없습니다.',root,'hint');pending.forEach((entry,index)=>{
  const line=make('div',`${entry.description} · ${entry.sceneId}`,root);make('button','취소',line).onclick=()=>{pending.splice(index,1);save();rebuildVisual();};
});}
function choose(ch,sc){chapter=ch;scene=sc;selected=0;preview();renderEditor();renderCards();refreshSent();}
function renderChapters(){const root=$('chapters');site.chapters.forEach((ch,i)=>{const group=make('details',null,root);group.open=i===0;make('summary',ch.title,group);
  ch.scenes.forEach((sc,j)=>{const b=make('button',`${j===0?'도입':j===ch.scenes.length-1?'마무리':`비트 ${j}`} · ${sc.title}`,group);b.onclick=()=>choose(ch,sc);});});}
function headers(){return {'apikey':config.SUPABASE_ANON_KEY,'Authorization':`Bearer ${config.SUPABASE_ANON_KEY}`};}
function endpoint(path){return config.SUPABASE_URL.replace(/\/$/,'')+path;}
async function request(path,options={}){const response=await fetch(endpoint(path),{...options,headers:{...headers(),...(options.headers||{})}});
  if(!response.ok)throw Error(`서버 요청 실패 (${response.status})`);const body=await response.text();return body?JSON.parse(body):null;}
async function refreshSent(){const root=$('sent');root.replaceChildren();if(!config.SUPABASE_URL||!config.SUPABASE_ANON_KEY){root.textContent='서버 설정이 없습니다.';return;}
  try{const rows=await request(`/rest/v1/collab_changes?chapter=eq.${encodeURIComponent(chapter.id)}&select=created_at,author,op,status,note&order=created_at.desc&limit=30`);
    rows.forEach(r=>make('div',`${new Date(r.created_at).toLocaleString('ko-KR')} · ${r.author} · ${r.op} · ${r.status}${r.note?' · '+r.note:''}`,root));
  }catch{root.textContent='보낸 변경을 불러오지 못했습니다.';}}
function batchId(){return new Date().toISOString().replace(/[-:]/g,'').replace(/\..*/,'')+'-'+crypto.randomUUID().slice(0,6);}
function clean(op){const {scene:unused,...rest}=op;return {...rest,...(op.scene?{scene:op.scene}:{})};}
async function prepare(entries,batch,remote){const ops=[],uploads=[];
  for(const item of entries){const op=clean(item.op);
    if(item.fileId){const file=await fileGet(item.fileId);if(!file)throw Error('올린 파일을 찾지 못했습니다. 다시 선택해 주세요.');
      const ext=file.name.split('.').pop().toLowerCase();const id=crypto.randomUUID();const path=`uploads/${new Date().toISOString().slice(0,10)}/${id}.${ext}`;
      if(remote){await request(`/storage/v1/object/collab-uploads/${path}`,{method:'POST',headers:{'Content-Type':file.type||'application/octet-stream'},body:file});
        uploads.push({id,batch_id:batch,kind:op.op==='sound.upload'?'audio':op.op==='art.video'?'video':'image',storage_path:path,bytes:file.size,mime:file.type,author:$('author').value.trim(),rights:op.rights});}
      op.file=`uploads/${id}.${ext}`;op.upload_id=id;op.storage_path=path;
    }ops.push(op);
  }return {ops,uploads};}
async function send(){const author=$('author').value.trim(),note=$('note').value.trim();if(!author||!pending.length){$('status').textContent='이름과 변경을 확인해 주세요.';return;}
  if(!config.SUPABASE_URL||!config.SUPABASE_ANON_KEY){$('status').textContent='서버 설정이 없습니다. 변경 묶음을 내려받아 주세요.';return;}
  const chapterIds=[...new Set(pending.map(x=>x.chapter))];if(chapterIds.length!==1){$('status').textContent='한 장의 변경만 한 번에 보내 주세요.';return;}
  $('send').disabled=true;try{const batch=crypto.randomUUID();const {ops,uploads}=await prepare(pending,batch,true);
    if(uploads.length)await request('/rest/v1/collab_uploads',{method:'POST',headers:{'Content-Type':'application/json','Prefer':'return=minimal'},body:JSON.stringify(uploads)});
    const rows=ops.map((op,i)=>({batch_id:batch,chapter:pending[i].chapter,scene_id:pending[i].sceneId,op:op.op,field_path:op.path||null,
      old_value:null,new_value:op,author,note,status:'new'}));
    await request('/rest/v1/collab_changes',{method:'POST',headers:{'Content-Type':'application/json','Prefer':'return=minimal'},body:JSON.stringify(rows)});
    pending=[];save();$('status').textContent='보냈습니다 · 개발자가 가져가면 게임에 들어갑니다';refreshSent();
  }catch(e){$('status').textContent=`${e.message} · 변경은 남아 있습니다. 변경 묶음을 내려받을 수 있습니다.`;}finally{$('send').disabled=false;}}

// Small store-only ZIP writer for the offline changeset route.
const encoder=new TextEncoder();const le16=n=>[n&255,n>>>8&255],le32=n=>[n&255,n>>>8&255,n>>>16&255,n>>>24&255];
function crc(bytes){let c=-1;for(const b of bytes){c^=b;for(let k=0;k<8;k++)c=(c>>>1)^((c&1)?0xedb88320:0);}return(c^-1)>>>0;}
function zip(entries){const parts=[],central=[];let offset=0;entries.forEach(([name,body])=>{const n=encoder.encode(name),d=body instanceof Uint8Array?body:encoder.encode(body),sum=crc(d);
  const local=new Uint8Array([80,75,3,4,20,0,0,0,0,0,0,0,0,0,...le32(sum),...le32(d.length),...le32(d.length),...le16(n.length),0,0,...n]);
  const head=new Uint8Array([80,75,1,2,20,0,20,0,0,0,0,0,0,0,...le32(sum),...le32(d.length),...le32(d.length),...le16(n.length),0,0,0,0,0,0,0,0,0,0,...le32(offset),...n]);
  parts.push(local,d);central.push(head);offset+=local.length+d.length;});const size=central.reduce((n,x)=>n+x.length,0);
  return new Blob([...parts,...central,new Uint8Array([80,75,5,6,0,0,0,0,...le16(entries.length),...le16(entries.length),...le32(size),...le32(offset),0,0])],{type:'application/zip'});}
async function download(){try{if(!pending.length||!$('author').value.trim())throw Error('이름과 변경을 확인해 주세요.');
  const batch=batchId(),entries=[['changeset.json','']],ops=[],parts=new Set();
  for(const item of pending){const op=clean(item.op);parts.add(op.op.split('.')[0]);if(item.fileId){const file=await fileGet(item.fileId);if(!file)throw Error('올린 파일을 찾지 못했습니다.');op.file=`uploads/${item.fileId}.${file.name.split('.').pop().toLowerCase()}`;entries.push([op.file,new Uint8Array(await file.arrayBuffer())]);}ops.push(op);}
  const part=parts.size===1?({line:'writing',scene:'planning',art:'art',sound:'sound'}[[...parts][0]]||'mixed'):'mixed';
  entries[0][1]=JSON.stringify({schema:'collab.changeset.v1',id:batch,part,author:$('author').value.trim(),note:$('note').value.trim(),ops},null,2);
  const url=URL.createObjectURL(zip(entries)),a=document.createElement('a');a.href=url;a.download=`collab-${batch}.zip`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);$('status').textContent='변경 묶음을 내려받았습니다.';
}catch(e){$('status').textContent=e.message;}}
// Manuscript review gate: decisions are a separate change kind (review.decision), sent as their own batch.
const reviewKey='miyeonsi.collab.review.v1';
let reviewPending=JSON.parse(localStorage.getItem(reviewKey)||'{}');
const DECISION_KO={pass:'통과',reject:'거절',edit_pass:'고쳐서 통과'};
function saveReview(){localStorage.setItem(reviewKey,JSON.stringify(reviewPending));}
function renderReview(){const items=site.review||[];$('reviewToggle').hidden=!items.length;$('reviewToggle').textContent=`원고 검토 (${items.length})`;
  const root=$('reviewList');root.replaceChildren();
  items.forEach(item=>{const card=make('div',null,root,'reviewcard');const mine=reviewPending[item.candidateID];
    const unit=item.unitKind&&item.unitKind!=='reaction'?`${UNIT_KO[item.unitKind]||item.unitKind}${item.slot?' '+item.slot:''}`:`선택지 ${item.optionKey}`;
    make('h3',`${item.chapter} · ${item.scene} · ${unit} · ${item.nameKo}`,card);
    if(item.optionText)make('p',`선택지: ${item.optionText}`,card);
    make('p',`규칙 점수 ${item.ruleDelta>0?'+':''}${item.ruleDelta}${item.ruleTagKo?' · 감정 '+item.ruleTagKo:''} · 관계 ${item.relationKo} · ${item.speechKo}`,card,'meta');
    const cell=make('p',null,card,'cell');make('span',item.variantKo||'관계: (단계 정보 없음)',cell);
    make('span',`변형 ${item.variantKey||'기본'}`,cell,'chip');if(item.stage!=null)make('span',`단계 ${item.stage}`,cell,'chip');
    if(item.scriptChanged){make('span','대본 바뀜',cell,'chip warn');make('p','이 줄을 쓴 뒤 앞 순서 히로인의 줄이 바뀌어, 지금 대본이 이 줄이 본 대본과 다릅니다. 다시 쓸지는 사람이 정합니다(자동으로 다시 부르지 않음).',card,'hint');}
    make('p',`지금 원고 (${item.manuscriptTier==='casual'?'반말':'해요체'}): ${item.manuscriptText||'(이 히로인의 원고 줄 없음 · 새로 더함)'}`,card,'current');
    const box=make('div',null,card,'cand');if(item.relationRead)make('p',`그녀의 자리 (이 사건): ${item.relationRead}`,box,'relread');
    item.lines.forEach(l=>make('p',`후보 ${l.tierKo}: ${l.text}`,box));
    const a=item.auto,waiting=a.verdict==='needs_second_review';make('p',`자동 검토 (${a.reviewer}): ${({pass:'통과',fail:'안 됨',needs_second_review:'두 번째 검토 필요',needs_human:'사람 확인'})[a.verdict]||a.verdict} · 점수 ${a.score}/5 · ${a.note}`,card,a.verdict==='pass'?'autopass':a.verdict==='needs_human'?'autocheck':'autofail');
    if(a.verdict==='needs_human')make('p','검토 점수가 3 이하라서 사람이 확인해야 합니다. 통과·고쳐서 통과·거절 중 하나로 결정해 주세요(통과 판정이 아니라 확인 요청입니다).',card,'hint');
    if(waiting)make('p','−5 반응은 Grok과 Claude 두 검토가 모두 통과해야 합니다. 두 번째 검토가 끝나면 통과할 수 있고, 거절은 지금도 됩니다.',card,'hint');
    a.flags.forEach(f=>make('p',`- ${f.axis} ${f.fit==='misfit'?'안 맞음':'약함'}: ${f.reason}`,card,'hint'));
    if(item.decision)make('p',`이미 결정됨: ${DECISION_KO[item.decision.decision]} (${item.decision.source})`,card,'hint');
    const row=make('div',null,card,'decide');const edits={};
    const choose=(decision)=>{const entry={decision,note:noteInput.value.trim()};if(decision==='edit_pass'){entry.lines={};for(const [t,el] of Object.entries(edits))if(el.value.trim()&&el.value.trim()!==item.lines.find(l=>l.tier===t).text)entry.lines[t]=el.value.trim();
        if(!Object.keys(entry.lines).length){$('reviewStatus').textContent='고친 문장이 없습니다.';return;}}
      reviewPending[item.candidateID]={...entry,gateKey:item.gateKey,chapter:item.chapter,scene:item.scene};saveReview();renderReview();$('reviewStatus').textContent='결정을 보낼 목록에 넣었습니다.';};
    if(!waiting)make('button','통과',row).onclick=()=>choose('pass');make('button','거절',row).onclick=()=>choose('reject');
    item.lines.forEach(l=>{const f=make('label',`${l.tierKo} 고치기`,card,'field');const t=make('textarea',null,f);t.value=mine?.lines?.[l.tier]||l.text;edits[l.tier]=t;});
    if(item.reading){const rd=item.reading;const label={pass:'통과',revise:'고칠 것 있음',reject:'안 맞음',revise_rejected_overedit:'고칠 곳 있음 · 제안은 범위를 넘어 후보 줄을 그대로 둠'}[rd.verdict]||rd.verdict;
      const rb=make('div',null,card,'reading');make('p',`편집자 읽기 (${rd.reviewer}): ${label}`,rb,'meta');make('p',rd.reading,rb);
      if(rd.revision){make('p',`제안 수정 (말투 검사 ${rd.revisionCheck||'-'}): `+Object.entries(rd.revision).map(([t,x])=>`${t==='casual'?'반말':'해요체'} ${x}`).join(' / '),rb,'current');
        make('button','제안을 고치기 칸에 넣기',rb).onclick=()=>{for(const [t,x] of Object.entries(rd.revision))if(edits[t])edits[t].value=x;$('reviewStatus').textContent='제안을 넣었습니다. 확인 뒤 고쳐서 통과를 누르세요.';};}}
    if(item.lines.length>1)make('p','판이 둘이면 둘 다 같은 뜻으로 고쳐 주세요(말투만 다르게).',card,'hint');
    if(!waiting)make('button','고쳐서 통과',card).onclick=()=>choose('edit_pass');
    const nf=make('label','메모 (선택)',card,'field');const noteInput=make('input',null,nf);noteInput.maxLength=300;noteInput.value=mine?.note||'';
    if(mine){const m=make('p',`보낼 결정: ${DECISION_KO[mine.decision]}`,card,'pendingdecision');make('button','취소',m).onclick=()=>{delete reviewPending[item.candidateID];saveReview();renderReview();};}
  });}
async function sendReview(){const author=$('reviewAuthor').value.trim();const ids=Object.keys(reviewPending);
  if(!author||!ids.length){$('reviewStatus').textContent='이름과 결정을 확인해 주세요.';return;}
  if(!config.SUPABASE_URL||!config.SUPABASE_ANON_KEY){$('reviewStatus').textContent='서버 설정이 없습니다.';return;}
  $('reviewSend').disabled=true;try{const batch=crypto.randomUUID();
    const rows=ids.map(id=>{const d=reviewPending[id];const op={op:'review.decision',scene:d.scene,candidateID:Number(id),gateKey:d.gateKey,decision:d.decision,...(d.lines?{lines:d.lines}:{}),...(d.note?{note:d.note}:{})};
      return {batch_id:batch,chapter:d.chapter,scene_id:d.scene,op:'review.decision',field_path:`/candidates/${id}`,old_value:null,new_value:op,author,note:'원고 검토',status:'new'};});
    await request('/rest/v1/collab_changes',{method:'POST',headers:{'Content-Type':'application/json','Prefer':'return=minimal'},body:JSON.stringify(rows)});
    reviewPending={};saveReview();renderReview();$('reviewStatus').textContent='보냈습니다 · 개발자가 확인하고 가져가면 원고에 들어갑니다';
  }catch(e){$('reviewStatus').textContent=`${e.message} · 결정은 남아 있습니다.`;}finally{$('reviewSend').disabled=false;}}
// Generation-frame cards (PR 7): the chapter's event card and the beat's option card beside the lines. A person edits
// the model-filled fields (card.set) and approves or rejects (card.decision); these go as their own change batch, and
// the developer's `collab pull --accept-cards` puts them into the card queue (the card promote job writes the seed).
const cardKey='miyeonsi.collab.cards.v1';
let cardPending=JSON.parse(localStorage.getItem(cardKey)||'[]'),cardStatus='';
const STATUS_KO={pending:'승인 전',approved:'승인됨'},CHECK_KO={ok:'검사 통과',hold:'검사 보류',fail:'검사 실패'};
const FIT_KO={ok:'장면과 맞음',tangled:'엉킴 (두 갈래로 읽힘)',off_scene:'장면 밖'};
const UNIT_KO={reaction:'반응',beat_line:'본문 줄',entry_line:'도입 첫마디',conclusion:'결론',narration:'서술',option_text:'선택지 글',aside:'한마디'};
function saveCards(){localStorage.setItem(cardKey,JSON.stringify(cardPending));}
function castName(id){return id==='narrator'?'서술':site.casts.find(c=>c.castID===id)?.nameKo||id||'';}
function sceneLabel(id){const i=chapter.scenes.findIndex(s=>s.id===id);return i<0?'':i===0?'도입':i===chapter.scenes.length-1?'마무리':`비트 ${i}`;}
function cardEdit(card,path){return cardPending.find(e=>e.op.op==='card.set'&&e.op.cardID===card.cardID&&e.op.path===path);}
function cardSet(card,path,original,value,label){cardPending=cardPending.filter(e=>!(e.op.op==='card.set'&&e.op.cardID===card.cardID&&e.op.path===path));
  if(value!==(original??''))cardPending.push({chapter:chapter.id,kind:card.kind,op:{op:'card.set',scene:card.scene,cardID:card.cardID,cardHash:card.cardHash,path,value},description:`카드 #${card.cardID} ${label} 고침`});
  saveCards();renderCards();}
function cardField(root,card,path,value,label,choices,single){const edit=cardEdit(card,path);const wrap=make('label',label,root,'field'+(edit?' edited':''));
  const box=make(choices?'select':single?'input':'textarea',null,wrap);if(choices)for(const [id,title] of choices){const o=make('option',title,box);o.value=id;}
  box.value=edit?edit.op.value:(value??'');box.onchange=()=>cardSet(card,path,value,box.value,label);return box;}
function findings(root,card){card.findings.forEach(f=>make('p',`${f.severity==='fail'?'실패':'보류'} ${f.code} · ${f.labelKo}${f.where?` (${f.where})`:''}${f.message?` — ${f.message}`:''}`,root,f.severity==='fail'?'autofail':'autocheck'));}
function cardDecision(root,card){const mine=cardPending.find(e=>e.op.op==='card.decision'&&e.op.cardID===card.cardID);
  const edited=cardPending.some(e=>e.op.op==='card.set'&&e.op.cardID===card.cardID);const row=make('div',null,root,'decide');
  const note=make('input',null,row);note.placeholder='메모 (선택)';note.maxLength=300;note.value=mine?.op.note||'';
  const decide=d=>{cardPending=cardPending.filter(e=>!(e.op.op==='card.decision'&&e.op.cardID===card.cardID));
    cardPending.push({chapter:chapter.id,kind:card.kind,op:{op:'card.decision',scene:card.scene,cardID:card.cardID,cardHash:card.cardHash,decision:d,...(note.value.trim()?{note:note.value.trim()}:{})},
      description:`카드 #${card.cardID} ${d==='approve'?(edited?'고친 판 승인':'승인'):'거절'}`});saveCards();renderCards();};
  if((card.status==='pending'&&card.check!=='fail')||edited)make('button',edited?'고친 판 승인':'승인',row).onclick=()=>decide('approve');
  if(card.status==='pending')make('button','거절',row).onclick=()=>decide('reject');
  if(card.status==='approved'&&!edited)make('p','승인된 카드입니다. 고치면 새 판이 승인 전 카드로 들어갑니다.',root,'hint');
  if(mine)make('p',`보낼 결정: ${mine.op.decision==='approve'?'승인':'거절'}`,root,'pendingdecision');}
function renderEventCard(root,card){card.kind='event_card';const box=make('details',null,root,'cardblock');box.open=scene.id===card.scene;
  make('summary',`사건 카드 #${card.cardID} · ${STATUS_KO[card.status]||card.status} · ${CHECK_KO[card.check]||card.check}${card.revision?' · 사람 고침 판':''}`,box);findings(box,card);
  const c=card.carryIn;make('h4','물려받는 맥락',box);
  make('p',c.previous?`앞 사건: ${c.previous.title} (${c.previous.date}) · ${c.previous.situationKo||''} · ${c.previous.moodKo||''}`:'앞 사건 없음 (물려받는 값이 없는 첫 사건)',box,'hint');
  c.heroines.forEach(h=>make('p',`${castName(h.castID)}: 관계 ${h.relationKo.join(' · ')}${h.conclusionsKo.length?` · 지난 결론 ${h.conclusionsKo.join('·')}`:''}${h.emotionsKo.length?` · 끝 감정 ${h.emotionsKo.join('·')}`:''}`,box,'hint'));
  cardField(box,card,'/carryIn/summary',c.summary,'물려받는 맥락 요약');
  make('h4','장면',box);cardField(box,card,'/purpose',card.purpose,'목적 (이 장면이 이야기에서 하는 일)');
  card.senses.forEach((v,i)=>cardField(box,card,`/senses/${i}`,v,`감각 ${i+1}`,null,true));
  make('h4','진행 (비트마다 일어나는 일과 다음 비트로 넘기는 것)',box);
  card.progression.forEach((st,i)=>{const sub=make('div',null,box,'cardstep'+(st.scene===scene.id?' here':''));make('strong',sceneLabel(st.scene)||'비트',sub);
    cardField(sub,card,`/progression/${i}/happens`,st.happens,'일어나는 일');cardField(sub,card,`/progression/${i}/handsOff`,st.handsOff,'넘기는 것');});
  make('h4','히로인의 지금 상태와 바람',box);
  card.heroines.forEach((h,i)=>{const sub=make('div',null,box,'cardheroine');make('strong',castName(h.castID),sub);
    cardField(sub,card,`/heroines/${i}/state`,h.state,'지금 상태');cardField(sub,card,`/heroines/${i}/wants`,h.wants,'바람');});
  const turns=card.speechPlan.map((t,i)=>[t,i]).filter(([t])=>t.scene===scene.id);make('h4',`발화 계획 · ${sceneLabel(scene.id)} (${turns.length}차례)`,box);
  if(!turns.length)make('p','이 장면의 발화 계획은 없습니다. 다른 장면을 고르면 그 장면의 차례가 보입니다.',box,'hint');
  turns.forEach(([t,i])=>cardField(box,card,`/speechPlan/${i}/gist`,t.gist,`${castName(t.speaker)} · 요지`));
  make('p','사건 카드를 고치거나 새로 승인하면 이 사건의 선택지 카드는 새 사건 카드에 맞춰 다시 만들어야 승인할 수 있습니다.',box,'hint');cardDecision(box,card);}
function renderOptionCard(root,card){card.kind='option_card';const box=make('details',null,root,'cardblock');box.open=true;
  make('summary',`선택지 카드 #${card.cardID} · ${sceneLabel(card.scene)} · ${STATUS_KO[card.status]||card.status} · ${CHECK_KO[card.check]||card.check}${card.revision?' · 사람 고침 판':''}${card.oldVersion?' · 옛 판(v1)':''}`,box);
  if(card.eventCardMatches===false)make('p','이 선택지 카드는 지금 보이는 사건 카드와 묶이지 않았습니다(사건 카드가 새로 나옴). 사건 카드가 승인된 뒤 다시 만들어야 승인할 수 있습니다.',box,'autocheck');
  findings(box,card);
  if(card.leadIn.length){make('h4','선택 앞에서 히로인이 하는 말 (발화 계획에서 옴)',box);card.leadIn.forEach(t=>make('p',`${castName(t.speaker)}: ${t.gist}`,box,'hint'));}
  card.options.forEach((o,i)=>{const fit=cardEdit(card,`/options/${i}/fit`)?.op.value||o.fit;const ob=make('div',null,box,'cardoption fit-'+fit);
    make('h4',`선택지 ${o.key}${o.text?' · '+o.text:''}`,ob);
    cardField(ob,card,`/options/${i}/playerAct`,o.playerAct,'플레이어가 하는 일');
    cardField(ob,card,`/options/${i}/fit`,o.fit,'장면과 맞는가',Object.entries(FIT_KO));
    cardField(ob,card,`/options/${i}/fitReason`,o.fitReason,'맞지 않는 이유 (맞으면 비워 둠)');
    o.heroines.forEach(h=>{const hb=make('div',null,ob,'cardheroine');make('strong',castName(h.castID),hb);
      cardField(hb,card,`/options/${i}/heroines/${h.castID}/asks`,h.asks,'이 선택지가 그녀에게 묻는 것');
      if(h.emotionKo)make('p',`감정 (규칙이 정함, 읽기 전용): ${h.emotionKo}${h.reachableEmotionsKo.length>1?` · 들고 오는 상태에 따라 ${h.reachableEmotionsKo.join('·')}`:''}`,hb,'hint');
      if(h.feelKo)make('p',`느낌 (옛 판 v1, 읽기 전용): ${h.feelKo}`,hb,'hint');
      cardField(hb,card,`/options/${i}/heroines/${h.castID}/why`,h.why,card.oldVersion?'이유':'이유 (그 감정이 왜 켜지는지)');});});
  make('p','장면과 맞지 않는 선택지(엉킴·장면 밖)는 줄을 만들지 않고 멈춥니다. 감정은 점수처럼 규칙이 정하므로 고칠 수 없습니다. 이유는 그 감정이 왜 켜지는지를 장면에서 설명합니다.',box,'hint');cardDecision(box,card);}
function shownCards(){const out=new Set();site.chapters.forEach(c=>{if(c.eventCard)out.add(`${c.eventCard.cardID}:${c.eventCard.cardHash}`);c.scenes.forEach(s=>{if(s.optionCard)out.add(`${s.optionCard.cardID}:${s.optionCard.cardHash}`);});});return out;}
function renderCards(){const root=$('cards');root.replaceChildren();const any=site.chapters.some(c=>c.eventCard||c.scenes.some(s=>s.optionCard));
  root.hidden=!any&&!cardPending.length;if(root.hidden)return;make('h3','카드 · 사건과 선택지의 맥락',root);
  make('p','모델이 쓴 카드입니다. 고칠 칸은 바로 고치고, 승인·거절을 골라 보내 주세요. 카드는 점수와 감정을 정하지 않습니다(규칙이 정함).',root,'hint');
  if(chapter.eventCard)renderEventCard(root,chapter.eventCard);else make('p','이 장에는 아직 사건 카드가 없습니다.',root,'hint');
  if(scene.optionCard)renderOptionCard(root,scene.optionCard);
  if(cardPending.length){const shown=shownCards(),box=make('div',null,root,'cardsend');make('h4',`보낼 카드 변경 (${cardPending.length})`,box);
    cardPending.forEach((e,i)=>{const stale=!shown.has(`${e.op.cardID}:${e.op.cardHash}`);const line=make('div',`${e.description}${stale?' · 낡음(카드가 바뀜)':''}`,box,stale?'stale':'');
      make('button','취소',line).onclick=()=>{cardPending.splice(i,1);saveCards();renderCards();};});
    const row=make('div',null,box,'sendrow');const author=make('input',null,row);author.maxLength=40;author.placeholder='검토자 이름';author.value=localStorage.getItem(authorKey)||'';
    author.onchange=()=>localStorage.setItem(authorKey,author.value);const btn=make('button','카드 변경 보내기',row);btn.onclick=()=>sendCards(author,btn);}
  make('p',cardStatus,root).id='cardStatus';}
async function sendCards(input,btn){const author=input.value.trim();if(!author){cardStatus='이름을 적어 주세요.';renderCards();return;}
  if(!config.SUPABASE_URL||!config.SUPABASE_ANON_KEY){cardStatus='서버 설정이 없습니다(미리보기에서는 보낼 수 없습니다).';renderCards();return;}
  btn.disabled=true;try{const batch=crypto.randomUUID();const rank=e=>(e.kind==='event_card'?0:2)+(e.op.op==='card.decision'?1:0);
    const rows=[...cardPending].sort((a,b)=>rank(a)-rank(b)).map(e=>({batch_id:batch,chapter:e.chapter,scene_id:e.op.scene,op:e.op.op,field_path:`/cards/${e.op.cardID}${e.op.path||''}`,old_value:null,new_value:e.op,author,note:'카드 검토',status:'new'}));
    await request('/rest/v1/collab_changes',{method:'POST',headers:{'Content-Type':'application/json','Prefer':'return=minimal'},body:JSON.stringify(rows)});
    cardPending=[];saveCards();cardStatus='보냈습니다 · 개발자가 가져가면 카드 대기열에 들어갑니다';renderCards();
  }catch(e){cardStatus=`${e.message} · 카드 변경은 남아 있습니다.`;renderCards();}finally{btn.disabled=false;}}
async function init(){try{site=await(await fetch('data/site.json')).json();if(site.schema!=='collab.site.v2')throw Error('사이트 자료 형식이 다릅니다.');baseSite=structuredClone(site);pending.forEach(p=>applyVisual(p.op));
  $('author').value=localStorage.getItem(authorKey)||'';$('author').onchange=()=>localStorage.setItem(authorKey,$('author').value);
  document.querySelectorAll('[data-tab]').forEach(b=>b.onclick=()=>{tab=b.dataset.tab;renderEditor();});
  $('send').onclick=send;$('download').onclick=download;
  $('reviewAuthor').value=localStorage.getItem(authorKey)||'';$('reviewSend').onclick=sendReview;
  $('reviewToggle').onclick=()=>{$('review').hidden=!$('review').hidden;};renderReview();window.addEventListener('resize',scale);renderChapters();renderPending();choose(site.chapters[0],site.chapters[0].scenes[0]);
}catch(e){$('status').textContent=`사이트를 열지 못했습니다: ${e.message}`;}}init();

// Node graph view (Founder 2026-12-01, the v1 graph of ADR-0003 restored): the project at a glance from `nodeMap`
// (titles and links only). A node under a scene-fill chapter opens that chapter/scene in the editor below; other
// nodes only say what they are. It starts once init() has drawn the chapter list, so init() itself stays unchanged.
let graphView=null,graphHits=[],graphHit=-1;
const graphHiddenKey='miyeonsi.collab.graph.hidden';
function graphScenes(){return site.chapters.flatMap(c=>c.scenes);}
function graphBadges(){graphView?.refresh();}
function graphBadge(id){const n=graphView.nodes.get(id);if(!n?.chapter)return null;const changed=new Set(pending.map(p=>p.sceneId));
  if(n.kind==='scene'){const sc=graphScenes().find(s=>s.id===id);return sc?{thumb:sc.background?.path||null,extra:`대사 ${sc.rows.length}줄`,changed:changed.has(id)}:null;}
  if(n.kind==='event'){const ch=site.chapters.find(c=>c.id===id);return ch?{extra:`장면 ${ch.scenes.length}개 · 대사 ${ch.scenes.reduce((a,s)=>a+s.rows.length,0)}줄`,changed:ch.scenes.some(s=>changed.has(s.id))}:null;}
  return null;}
function graphPick(id){const n=graphView.nodes.get(id);graphView.select(id);
  if(!n.chapter){$('gstatus').textContent=`${KIND_LABEL[n.kind]||n.kind} · ${n.title}${n.sub?' · '+n.sub:''} — `+(n.kind==='month'||n.kind==='day'
    ?'묶음 노드입니다. 그 안의 사건·장면을 누르면 편집기에서 열립니다(두 번 누르면 접기·펼치기).':'장면 원고가 아직 없어 편집기에서 열 수 없습니다.');return;}
  const ch=site.chapters.find(c=>c.id===n.chapter);if(!ch)return;const sc=ch.scenes.find(s=>s.id===n.scene)||ch.scenes[0];
  choose(ch,sc);
  if(n.kind==='choice'||n.kind==='option'){const i=sc.rows.findIndex(r=>r.text===n.title);if(i>=0){selected=i;tab='lines';preview();renderEditor();}}
  $('gstatus').textContent=`편집기에서 열었습니다: ${ch.title} · ${sc.title}`;
  document.querySelector('.work').scrollIntoView({behavior:'smooth',block:'start'});}
function graphSearch(q){q=q.trim().toLowerCase();graphHits=[];graphHit=-1;
  if(q){const rowsOf=new Map(graphScenes().map(s=>[s.id,s.rows]));
    for(const n of graphView.nodes.values())if([n.id,n.title,n.sub].some(v=>v&&String(v).toLowerCase().includes(q))||rowsOf.get(n.id)?.some(r=>r.text.toLowerCase().includes(q)))graphHits.push(n.id);}
  $('gqhits').textContent=graphHits.length?`${graphHit+1}/${graphHits.length}`:q?'0':'';}
function graphHidden(on){$('graphPane').classList.toggle('closed',on);$('gtoggle').textContent=on?'그래프 보기':'그래프 숨기기';
  try{localStorage.setItem(graphHiddenKey,on?'1':'');}catch{/* storage blocked */}}
function startGraph(){if(!site.nodeMap){$('gstatus').textContent='그래프 자료가 없습니다. 사이트 자료를 다시 만들어 주세요.';return;}
  graphView=new GraphView($('graph'),{onPick:graphPick,badge:graphBadge});graphView.setData(site.nodeMap);requestAnimationFrame(()=>graphView.home());
  $('gfit').onclick=()=>graphView.fit();$('gzin').onclick=()=>graphView.zoom(1.25);$('gzout').onclick=()=>graphView.zoom(0.8);
  $('gcollapse').onclick=()=>graphView.setCollapsedKinds('event',true);$('gexpand').onclick=()=>graphView.setCollapsedKinds('event',false);
  $('gq').oninput=e=>graphSearch(e.target.value);
  $('gq').onkeydown=e=>{if(e.key==='Escape'){e.target.value='';graphSearch('');return;}if(e.key!=='Enter'||!graphHits.length)return;e.preventDefault();
    graphHit=(graphHit+(e.shiftKey?-1:1)+graphHits.length)%graphHits.length;const id=graphHits[graphHit];graphView.select(id);graphView.focus(id);
    $('gqhits').textContent=`${graphHit+1}/${graphHits.length}`;};
  let hidden=false;try{hidden=localStorage.getItem(graphHiddenKey)==='1';}catch{/* storage blocked */}
  graphHidden(hidden);$('gtoggle').onclick=()=>graphHidden(!$('graphPane').classList.contains('closed'));}
new MutationObserver((_,observer)=>{observer.disconnect();startGraph();}).observe($('chapters'),{childList:true});
