// Right-side panel. Scene nodes get 대사 · 그림 · 기획 · 소리 · 미리보기; other nodes get 요약.
// Every edit becomes a collab.changeset.v1 op through the store (app.js); nothing here writes files.
import { esc } from './graph.js';

const SCENE_TABS = ['대사', '그림', '기획', '소리', '미리보기'];
const KIND_KO = { month: '달', day: '날짜', event: '사건', scene: '장면', choice: '선택', option: '선택지', ending: '마무리' };
const WEATHER_KO = { clear: '맑음', cloudy: '흐림', windy: '바람', rain: '비', after_rain: '비 갠 뒤', snow: '눈' };
const TOD_KO = { morning: '아침', noon: '한낮', afternoon: '오후', sunset: '해 질 녘', evening: '저녁', night: '밤' };
const SEASON_KO = { spring: '봄', summer: '여름', autumn: '가을', winter: '겨울' };
const VERDICT_KO = { pass: '통과', warn: '경고', fail: '실패', exception: '통과 (끈 규칙만 걸림)', none: '검사 안 함' };
const SEV_KO = { fail: '실패', warn: '경고', exception: '작가 예외', todo: '할 일' };
const TIER_KO = { casual: '반말', polite: '해요체' };
const SOURCE_KO = { generated: '생성', commissioned: '의뢰 제작', procedural: '절차 생성', member_reference: '멤버 참고', third_party: '제3자' };
const RIGHTS_KO = { unknown: '모름', private_only: '내부용만' };
const MEMORIES = [{ id: 'mem.m03_walk', ko: '3월 같이 걷기' }, { id: 'mem.m05_concert', ko: '5월 공연' }];
const CENTRES = { 1: [800], 2: [528, 1072], 3: [320, 800, 1280] };
const VIDEO_MAX = 40 * 1024 * 1024, AUDIO_MAX = 15 * 1024 * 1024;
const OPTION_TEXT = /^\/options\/(\d+)\/(text|textByFocus\/([^/]+))$/;

// ------------------------------------------------------------------ small DOM helpers
function h(html) { const t = document.createElement('template'); t.innerHTML = html.trim(); return t.content.firstElementChild; }
function opt(value, label, sel) { return `<option value="${esc(value)}"${sel ? ' selected' : ''}>${esc(label)}</option>`; }
function debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; }
function grow(ta) { ta.style.height = 'auto'; ta.style.height = Math.min(ta.scrollHeight + 2, 400) + 'px'; }
function splitIndex(p) { const i = p.lastIndexOf('/'); return [p.slice(0, i), Number(p.slice(i + 1))]; }
function lineObjPath(row) { return row.path.replace(/\/text$/, ''); }
function fmtBytes(n) { return n > 1e6 ? (n / 1e6).toFixed(1) + 'MB' : Math.round(n / 1e3) + 'KB'; }
function safeName(s) { return String(s).toLowerCase().replace(/[^a-z0-9._-]+/g, '_'); }

// ------------------------------------------------------------------ Korean particles for preview text
function jong(ch) { const c = ch ? ch.charCodeAt(0) : 0; return c >= 0xAC00 && c <= 0xD7A3 ? (c - 0xAC00) % 28 : null; }
const PARTICLES = [['이', '가'], ['은', '는'], ['을', '를'], ['과', '와'], ['아', '야'], ['이랑', '랑'], ['이나', '나'],
  ['이에요', '예요'], ['이야', '야'], ['이며', '며'], ['이라', '라'], ['이라고', '라고'], ['이지만', '지만'], ['이고', '고']];
function particle(word, p) {
  if (!p) return '';
  const j = jong(word.slice(-1));
  if (p === '으로' || p === '로') return j && j !== 8 ? '으로' : '로';
  const pair = PARTICLES.find(x => x.includes(p));
  if (!pair) return p;
  return j ? pair[0] : pair[1];
}
export function renderTokens(text, { castName, slotCast }) {
  return String(text || '')
    .replace(/\{cast:([^{}|]+)(?:\|([^{}]+))?\}/g, (_, ref, p) => { const id = ref.split('.').slice(0, 2).join('.'); const n = castName(id) || id; return n + particle(n, p); })
    .replace(/\{slot:([^{}|]+)(?:\|([^{}]+))?\}/g, (_, slot, p) => { const n = castName(slotCast(slot)) || slot; return n + particle(n, p); })
    .replace(/\{(?:player|name|self)(?:\|([^{}]+))?\}/g, (_, p) => '플레이어' + particle('플레이어', p))
    .replace(/\{addr:player\}/g, '너');
}

// ------------------------------------------------------------------ media helpers
function loadImageFile(file) {
  return new Promise((res, rej) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => res(img);
    img.onerror = () => rej(new Error('그림을 읽지 못했습니다'));
    img.src = url;
  });
}
function coverCanvas(img, W, H) {
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const s = Math.max(W / img.naturalWidth, H / img.naturalHeight);
  const w = img.naturalWidth * s, hh = img.naturalHeight * s;
  c.getContext('2d').drawImage(img, (W - w) / 2, (H - hh) / 2, w, hh);
  return c;
}
function fitCanvas(img, maxW, maxH) {
  const s = Math.min(1, maxW / img.naturalWidth, maxH / img.naturalHeight);
  const c = document.createElement('canvas'); c.width = Math.round(img.naturalWidth * s); c.height = Math.round(img.naturalHeight * s);
  c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
  return c;
}
function toBlob(canvas, type, q) { return new Promise(res => canvas.toBlob(res, type, q)); }
const imgCache = new Map();
function image(url) {
  if (!url) return Promise.resolve(null);
  if (!imgCache.has(url)) imgCache.set(url, new Promise(res => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = url; }));
  return imgCache.get(url);
}
function videoFrame(url) {
  return new Promise(res => {
    const v = document.createElement('video');
    v.muted = true; v.preload = 'auto'; v.src = url;
    v.onloadeddata = () => { v.currentTime = Math.min(0.1, v.duration || 0); };
    v.onseeked = () => res(v);
    v.onerror = () => res(null);
  });
}

// ------------------------------------------------------------------ rights form
function rightsForm(allowed, prefix) {
  const statuses = (allowed.rightsStatus || ['unknown', 'private_only']).filter(s => s !== 'cleared_for_release');
  const el = h(`<fieldset class="rights"><legend>권리 정보</legend>
    <label class="f">만든 사람 *</label><input class="inp" data-r="creator" placeholder="이름 또는 팀">
    <label class="f">출처 종류 *</label><select class="inp" data-r="sourceKind">${(allowed.sourceKind || []).map(k => opt(k, `${SOURCE_KO[k] || k} (${k})`)).join('')}</select>
    <label class="f">이용 조건</label><input class="inp" data-r="licenseTerms" placeholder="예: 내부 개발용, 상업 이용 협의 중">
    <label class="f">조건 근거</label><input class="inp" data-r="licenseProof" placeholder="계약서·메일·링크 위치">
    <label class="f">표기</label><input class="inp" data-r="attribution" placeholder="크레딧에 적을 이름">
    <label class="f">권리 상태 *</label><select class="inp" data-r="rightsStatus">${statuses.map(k => opt(k, `${RIGHTS_KO[k] || k} (${k})`)).join('')}</select>
    <p class="note">출시 허가(<span class="mono">cleared_for_release</span>)는 Founder만 정합니다. 여기서는 고를 수 없습니다.</p></fieldset>`);
  el.dataset.prefix = prefix || '';
  return {
    el,
    read() {
      const r = {};
      el.querySelectorAll('[data-r]').forEach(i => { r[i.dataset.r] = i.value.trim(); });
      if (!r.creator) throw new Error('만든 사람을 적어 주세요');
      if (!statuses.includes(r.rightsStatus)) throw new Error('권리 상태가 올바르지 않습니다');
      return r;
    },
  };
}

// ------------------------------------------------------------------ panel
export class Panel {
  /**
   * ctx: {site, store, voice, graph, buildRequest, hiddenFamilies, dev, onVoice, focusNode, toast, onClose, onOpen}
   */
  constructor(root, ctx) {
    this.root = root;
    this.ctx = ctx;
    this.id = null;
    this.tabs = { scene: '대사', other: '요약' };
    this.curRow = new Map();
    this.voiceStatus = { state: 'idle', msg: '' };
    this.rules = new Map((ctx.site.voiceRules || []).map(r => [r.code, r]));
    this.nodes = new Map((ctx.site.graph?.nodes || []).map(n => [n.id, n]));
    this.audio = new Audio();
    this.gameAff = new Map();
    this.gameMem = new Map();
  }

  get site() { return this.ctx.site; }
  get store() { return this.ctx.store; }
  isScene(id) { return !!this.site.scenes?.[id]; }

  open(id, opts = {}) {
    this.id = id;
    if (opts.tab) this.tabs[this.isScene(id) ? 'scene' : 'other'] = opts.tab;
    if (opts.row) { this.curRow.set(id, opts.row); this.scrollToRow = opts.row; }
    this.ctx.onOpen();
    this.render();
  }

  close() { this.id = null; this.audio.pause(); this.root.innerHTML = ''; this.ctx.onClose(); }

  /** Full re-render keeping scroll position. */
  refresh() {
    if (!this.id) return;
    const pb = this.root.querySelector('.pb');
    const top = pb ? pb.scrollTop : 0;
    this.render();
    const pb2 = this.root.querySelector('.pb');
    if (pb2 && !this.scrollToRow) pb2.scrollTop = top;
  }

  /** After an edit made inside the panel: keep DOM (and focus), refresh light bits only. */
  softRefresh() {
    if (!this.id) return;
    const tab = this.currentTab();
    if (tab === '미리보기') this.drawStage();
  }

  currentTab() { return this.isScene(this.id) ? this.tabs.scene : this.tabs.other; }

  voiceState(state, msg) {
    this.voiceStatus = { state, msg };
    const b = this.root.querySelector('.vbanner');
    if (b) this.fillVoiceBanner(b);
    if (state === 'failed') this.root.querySelectorAll('.vres[data-pending]').forEach(v => { v.innerHTML = ''; });
  }

  render() {
    const id = this.id;
    const node = this.nodes.get(id) || { id, kind: 'scene', title: id };
    const scene = this.isScene(id);
    const tabs = scene ? SCENE_TABS : ['요약'];
    let tab = this.currentTab();
    if (!tabs.includes(tab)) tab = tabs[0];
    this.root.innerHTML = `<div class="ph"><div class="row"><h2>${esc(node.title || id)}</h2>
        <button class="btn small" type="button" data-close>닫기</button></div>
      <div class="meta">${esc(KIND_KO[node.kind] || node.kind)} · ${esc(id)}${node.sub ? ' · ' + esc(node.sub) : ''}</div>
      <div class="tabs" role="tablist">${tabs.map(t => `<button type="button" role="tab" aria-selected="${t === tab}" data-tab="${t}">${t}</button>`).join('')}</div></div>
      <div class="pb" role="tabpanel"></div>`;
    this.root.querySelector('[data-close]').onclick = () => this.close();
    this.root.querySelectorAll('[data-tab]').forEach(b => b.onclick = () => {
      this.tabs[scene ? 'scene' : 'other'] = b.dataset.tab;
      this.audio.pause();
      this.render();
    });
    const pb = this.root.querySelector('.pb');
    if (!scene) return this.renderSummary(pb, node);
    const s = this.store.scene(id);
    ({ 대사: () => this.renderWriting(pb, s), 그림: () => this.renderArt(pb, s), 기획: () => this.renderPlanning(pb, s),
      소리: () => this.renderSound(pb, s), 미리보기: () => this.renderPreview(pb, s) })[tab]();
  }

  // ================================================================ 대사
  fillVoiceBanner(b) {
    const { state, msg } = this.voiceStatus;
    b.className = 'note vbanner' + (state === 'failed' ? ' bad' : '');
    b.innerHTML = state === 'ready' ? '말투 검사기 준비됨. 고치면 0.4초 뒤 다시 검사합니다. 서버도 저장할 때 같은 검사를 돌립니다.'
      : state === 'failed' ? `말투 검사기를 불러오지 못했습니다(${esc(msg || '')}). 편집은 그대로 할 수 있고, 저장할 때 서버 검사는 그대로 돕니다.`
      : '말투 검사기(Pyodide, 약 10MB) 불러오는 중… 처음 한 번만 걸립니다.';
  }

  renderWriting(pb, s) {
    const banner = h('<div class="note vbanner"></div>');
    this.fillVoiceBanner(banner);
    pb.append(banner);
    if (this.voiceStatus.state === 'idle') this.ctx.voice.ensure().catch(() => {});
    const hiddenN = this.ctx.hiddenFamilies.size;
    if (hiddenN) pb.append(h(`<p class="note warn">공통 말투 규칙에서 ${hiddenN}개 묶음을 화면에서 숨겼습니다(보기 전용).</p>`));
    if (!s.rows.length) { pb.append(h('<p class="empty">이 장면에는 고칠 글이 없습니다.</p>')); return; }
    let lastGroup = null, lastArr = null, lastRow = null;
    const flushAdd = () => {
      if (lastArr && lastRow) {
        const r = lastRow;
        const b = h(`<button class="btn small" type="button" style="margin:2px 0 6px">+ 이 묶음 끝에 줄 추가</button>`);
        b.onclick = () => this.insertAfter(s, r);
        pb.append(b);
      }
    };
    for (const row of s.rows) {
      if (row.group !== lastGroup) {
        flushAdd();
        pb.append(h(`<div class="grp">${esc(row.group)}</div>`));
        lastGroup = row.group;
      }
      lastArr = row.lineArray; lastRow = row;
      pb.append(this.lineCard(s, row));
    }
    flushAdd();
    pb.append(h(`<p class="note">줄 순서·선택지 구조를 바꾸는 일(비트 추가, 선택 다시 잇기)은 이 화면에서 하지 않습니다. 구조 변경은 사건 설계 PR로.</p>`));
    if (this.scrollToRow) {
      const el = pb.querySelector(`.line[data-path="${CSS.escape(this.scrollToRow)}"]`);
      this.scrollToRow = null;
      if (el) requestAnimationFrame(() => { el.scrollIntoView({ block: 'center' }); el.classList.add('cur'); });
    }
    if (this.focusPath) {
      const el = pb.querySelector(`.line[data-path="${CSS.escape(this.focusPath)}"] textarea`);
      this.focusPath = null;
      if (el) requestAnimationFrame(() => { el.scrollIntoView({ block: 'center' }); el.focus(); });
    }
  }

  lineCard(s, row) {
    const site = this.site;
    const sp = (site.speakers || []).find(x => x.id === row.speaker);
    const om = row.path.match(OPTION_TEXT);
    const changed = s._changedPaths.has(row.path) || !!row._ins;
    const card = h(`<div class="line${changed ? ' changed' : ''}${this.curRow.get(s.sceneID) === row.path ? ' cur' : ''}" data-path="${esc(row.path)}"></div>`);
    let who;
    if (row.speakerPath) {
      who = `<select aria-label="화자">${(site.speakers || []).map(x => opt(x.id, x.nameKo || x.id, x.id === row.speaker)).join('')}</select>`;
    } else if (om) who = `<span class="sp" style="color:var(--k-option)">선택지 글${om[3] ? ' · ' + esc(this.castName(om[3]) || om[3]) : ''}</span>`;
    else who = `<span class="muted">${esc(row.path === '/prompt' ? '질문' : (sp ? sp.nameKo : '글'))}</span>`;
    const color = sp && sp.color ? `style="border-left:3px solid ${esc(sp.color)};padding-left:6px"` : '';
    card.innerHTML = `<div class="lh"><span ${color}>${who}</span><span class="mono muted" title="${esc(row.path)}">${esc(row.path.replace(/\/text$/, ''))}</span>
      <span class="acts">${row.lineArray ? `<button class="btn small" type="button" data-add title="아래에 줄 추가">+ 줄 추가</button><button class="btn small" type="button" data-del>줄 삭제</button>` : ''}</span></div>
      <textarea rows="2" aria-label="대사"></textarea><div class="vres" data-pending></div>`;
    const ta = card.querySelector('textarea');
    ta.value = row.text;
    requestAnimationFrame(() => grow(ta));
    const vres = card.querySelector('.vres');
    const base = row.text;
    const recheck = debounce(() => this.checkCard(s.sceneID, row.path, vres), 400);
    ta.addEventListener('input', () => {
      grow(ta);
      if (row._ins) this.store.update(row._ins, { text: ta.value }, { fromPanel: true });
      else this.store.add({ op: 'line.set', scene: s.sceneID, path: row.path, value: ta.value }, base, { fromPanel: true });
      card.classList.add('changed');
      recheck();
    });
    ta.addEventListener('focus', () => {
      this.curRow.set(s.sceneID, row.path);
      card.parentElement?.querySelectorAll('.line.cur').forEach(x => x.classList.remove('cur'));
      card.classList.add('cur');
    });
    const sel = card.querySelector('select');
    if (sel) sel.onchange = () => {
      if (row._ins) this.store.update(row._ins, { speaker: sel.value });
      else this.store.add({ op: 'line.set', scene: s.sceneID, path: row.speakerPath, value: sel.value }, row.speaker);
    };
    const add = card.querySelector('[data-add]');
    if (add) add.onclick = () => this.insertAfter(s, row);
    const del = card.querySelector('[data-del]');
    if (del) del.onclick = () => {
      if (row._ins) { this.store.undo(row._ins); return; }
      const [arr, idx] = splitIndex(lineObjPath(row));
      this.store.add({ op: 'line.delete', scene: s.sceneID, path: `${arr}/${idx}` });
      this.ctx.onVoice(s.sceneID, row.path, null);
      this.ctx.toast('줄을 지웠습니다. 아래 「변경」 목록에서 되돌릴 수 있습니다.');
    };
    this.checkCard(s.sceneID, row.path, vres);
    return card;
  }

  insertAfter(s, row) {
    const [arr, idx] = splitIndex(lineObjPath(row));
    const speaker = row.speaker || 'narrator';
    this.store.add({ op: 'line.insert', scene: s.sceneID, path: `${arr}/${idx + 1}`, speaker, text: '' });
    this.focusPath = `${arr}/${idx + 1}/text`;
    this.curRow.set(s.sceneID, this.focusPath);
  }

  async checkCard(sceneID, path, vres) {
    const s = this.store.scene(sceneID);
    const row = s && s.rows.find(r => r.path === path);
    if (!row) return;
    const req = this.ctx.buildRequest(this.site, s, row);
    if (!req) { vres.removeAttribute('data-pending'); return; }
    if (this.ctx.voice.state === 'failed') { vres.innerHTML = ''; return; }
    if (!vres.innerHTML) vres.innerHTML = '<div class="vh"><span class="vdot"></span>검사 중…</div>';
    let res;
    try { res = await this.ctx.voice.check(req); } catch { vres.innerHTML = ''; return; }
    // The text may have changed while checking; only paint the newest result.
    const now = this.store.scene(sceneID)?.rows.find(r => r.path === path);
    if (!now || now.text !== req.text) return;
    this.ctx.onVoice(sceneID, path, res.verdict);
    vres.removeAttribute('data-pending');
    this.paintIssues(vres, res, now, sceneID);
  }

  rule(code) {
    if (this.rules.has(code)) return this.rules.get(code);
    for (const [c, r] of this.rules) if (c.endsWith('*') && code.startsWith(c.slice(0, -1))) return r;
    const fam = code.startsWith('FORBID_') ? '금지 표현' : code.startsWith('VARIANT_') ? '콘텐츠 할 일' : '기타';
    return { code, labelKo: code, family: fam };
  }

  paintIssues(vres, res, row, sceneID) {
    const hidden = this.ctx.hiddenFamilies;
    const stagesTxt = res.verdictByStage ? Object.keys(res.verdictByStage).filter(k => k !== '-').join('·') : '';
    const meta = [res.tier ? `말투 ${TIER_KO[res.tier] || res.tier}` : null, stagesTxt ? `단계 ${stagesTxt}${res.stageSource === '어림' ? ' (어림)' : ''}` : null,
      res.kind === 'choice' ? '선택지 화면' : null].filter(Boolean).join(' · ');
    const shown = [], hid = [];
    for (const i of res.issues) (hidden.has(this.rule(i.code).family) ? hid : shown).push(i);
    const off = new Set(row.voiceOff || []);
    const canSwitch = !!row.lineArray;
    let html = `<div class="vh"><span class="vdot ${esc(res.verdict)}"></span><b>${esc(VERDICT_KO[res.verdict] || res.verdict)}</b><span>${esc(meta)}</span>
      ${hid.length ? `<span class="pill">숨긴 지적 ${hid.length}</span>` : ''}</div>`;
    for (const i of shown) {
      const r = this.rule(i.code);
      const sev = i.todo ? 'todo' : i.exception ? 'exception' : i.severity;
      const stages = (i.stages || []).filter(x => x !== null && x !== undefined);
      const detail = [i.evidence ? `「${i.evidence}」` : '', i.expected && i.expected.length ? '기대 ' + i.expected.join(', ') : '',
        i.found !== null && i.found !== undefined && i.found !== '' ? '실제 ' + (typeof i.found === 'object' ? JSON.stringify(i.found) : i.found) : '',
        stages.length ? '단계 ' + stages.join('·') : ''].filter(Boolean).join(' · ');
      const sw = i.todo ? '<span class="muted" style="font-size:11.5px">쓸 일(실패 아님)</span>'
        : canSwitch ? `<label class="switch"><input type="checkbox" data-code="${esc(i.code)}"${off.has(i.code) ? ' checked' : ''}>이 줄에서 끄기</label>`
        : '<span class="muted" style="font-size:11.5px" title="선택지·질문 글은 줄 객체가 아니어서 규칙을 끌 수 없습니다">끌 수 없음</span>';
      html += `<div class="issue${i.exception ? ' off' : ''}"><span class="sev ${sev}">${esc(SEV_KO[sev] || sev)}</span>
        <div class="what">${esc(r.labelKo)} <code>${esc(i.code)}</code>${detail ? `<div class="ev">${esc(detail)}</div>` : ''}</div>${sw}</div>`;
    }
    const codesSeen = new Set(res.issues.map(i => i.code));
    const stale = [...off].filter(c => !codesSeen.has(c));
    if (stale.length && canSwitch) {
      html += `<div class="issue"><span class="sev exception">끔</span><div class="what">이 줄에서 꺼 둔 규칙(지금은 걸리지 않음): ${stale.map(c => `<label class="switch"><input type="checkbox" data-code="${esc(c)}" checked>${esc(this.rule(c).labelKo)} <code>${esc(c)}</code></label>`).join(' ')}</div></div>`;
    }
    vres.innerHTML = html;
    vres.querySelectorAll('input[data-code]').forEach(cb => cb.onchange = () => {
      const cur = this.store.scene(sceneID).rows.find(r => r.path === row.path);
      if (!cur) return;
      const codes = new Set(cur.voiceOff || []);
      if (cb.checked) codes.add(cb.dataset.code); else codes.delete(cb.dataset.code);
      const orig = (this.site.scenes[sceneID].rows.find(r => r.path === row.path)?.voiceOff || []).slice().sort().join(',');
      this.store.add({ op: 'line.voiceOff', scene: sceneID, path: lineObjPath(cur), codes: [...codes].sort() }, cur._ins ? undefined : orig, { fromPanel: true });
      vres.closest('.line')?.classList.add('changed');
      this.checkCard(sceneID, row.path, vres);
    });
  }

  // ================================================================ 그림
  renderArt(pb, s) {
    const store = this.store, site = this.site;
    const bg = s.art.background;
    const origBg = site.scenes[s.sceneID].art?.background?.id;
    pb.append(h(`<h3 class="sec">지금 배경</h3>`));
    pb.append(h(`<div>${bg ? `<img class="thumb" src="${esc(bg.path || '')}" alt="">
      <p class="muted" style="margin:4px 0 0"><span class="mono">${esc(bg.id)}</span> · ${esc(bg.labelKo || '')}${bg.pending ? ' · <b>새로 올림(제안)</b>' : ''}</p>` : '<p class="muted">배경 없음</p>'}</div>`));

    pb.append(h(`<h3 class="sec">등록된 배경에서 고르기</h3>`));
    const grid = h('<div class="bggrid"></div>');
    for (const b of store.backgrounds()) {
      const card = h(`<button type="button" class="bgcard${bg && bg.id === b.id ? ' on' : ''}" title="${esc(b.id)}">
        <img src="${esc(b.path || '')}" alt="" loading="lazy"><span>${b.pending ? '<span class="new">새것 · </span>' : ''}${esc(b.labelKo || b.id)}</span></button>`);
      card.onclick = () => store.add({ op: 'art.background', scene: s.sceneID, id: b.id }, origBg);
      grid.append(card);
    }
    pb.append(grid);

    // new background upload
    pb.append(h(`<h3 class="sec">새 배경 올리기</h3>`));
    const place = (s.location?.id || 'place').replace(/^loc\./, '');
    let suggest = `bg.${safeName(place)}.${safeName(s.season || 'season')}_${safeName(s.timeOfDay || 'time')}`;
    if (store.backgrounds().some(b => b.id === suggest)) suggest += '_2';
    const up = h(`<div class="drop"><p class="muted" style="margin:0 0 6px">그림 파일을 고르면 1600×900으로 가운데를 맞춰 자르고 JPEG(품질 0.9)로 바꿉니다.</p>
      <input type="file" accept="image/*" data-file><div data-prev></div>
      <label class="f">배경 ID (<span class="mono">bg.장소.계절_시간</span>)</label><input class="inp mono" data-id value="${esc(suggest)}">
      <label class="f">이름(한국어)</label><input class="inp" data-label placeholder="예: 정문 앞 광장, 봄 해 질 무렵"></div>`);
    const rf = rightsForm(site.allowed || {}, 'bg');
    up.append(rf.el);
    const go = h(`<div class="inline" style="margin-top:8px"><button class="btn primary" type="button" disabled>이 배경으로 제안</button><span class="muted" data-msg></span></div>`);
    up.append(go);
    pb.append(up);
    let blob = null;
    up.querySelector('[data-file]').onchange = async e => {
      const f = e.target.files[0];
      if (!f) return;
      try {
        const img = await loadImageFile(f);
        const c = coverCanvas(img, 1600, 900);
        blob = await toBlob(c, 'image/jpeg', 0.9);
        up.querySelector('[data-prev]').innerHTML = `<img class="thumb" style="margin-top:8px" src="${URL.createObjectURL(blob)}" alt="">
          <p class="muted" style="margin:2px 0 0">원본 ${img.naturalWidth}×${img.naturalHeight} → 1600×900 JPEG ${fmtBytes(blob.size)}</p>`;
        go.querySelector('button').disabled = false;
      } catch (err) { go.querySelector('[data-msg]').textContent = err.message; }
    };
    go.querySelector('button').onclick = async () => {
      const msg = go.querySelector('[data-msg]');
      try {
        const id = up.querySelector('[data-id]').value.trim();
        const labelKo = up.querySelector('[data-label]').value.trim();
        if (!/^bg\.[a-z0-9_]+(\.[a-z0-9_]+)+$/.test(id)) throw new Error('배경 ID는 bg.장소.계절_시간 모양(영문 소문자·숫자·_)이어야 합니다');
        if ((site.backgrounds || []).some(b => b.id === id)) throw new Error('이미 등록된 ID입니다. 다른 ID를 쓰세요');
        if (!labelKo) throw new Error('이름(한국어)을 적어 주세요');
        const rights = rf.read();
        const file = `uploads/${id}.jpg`;
        await store.files.put(file, blob);
        store.add({ op: 'art.uploadBackground', scene: s.sceneID, id, labelKo, file, rights });
        this.ctx.toast('새 배경을 변경에 넣었습니다.');
      } catch (err) { msg.textContent = err.message; msg.className = 'err'; }
    };

    // video
    pb.append(h(`<h3 class="sec">영상 칸</h3>`));
    const vid = s.art.video;
    const vbox = h(`<div>${vid ? `<video class="prev" src="${esc(vid.url || vid.path || '')}" controls muted playsinline></video>
      <p class="muted" style="margin:4px 0">${esc(vid.mode === 'cutin' ? '컷인' : '배경 영상')} · <span class="mono">${esc(vid.file || vid.path || '')}</span></p>` : '<p class="muted">영상 없음</p>'}
      <div class="drop"><p class="muted" style="margin:0 0 6px">.webm 또는 .mp4, 40MB 이하.</p>
      <input type="file" accept=".webm,.mp4,video/webm,video/mp4" data-vfile><div data-vprev></div>
      <label class="f">쓰는 방식</label><select class="inp" data-mode>${opt('background', '배경 영상 (배경 대신 재생)', vid?.mode !== 'cutin')}${opt('cutin', '컷인 (잠깐 덮어 재생)', vid?.mode === 'cutin')}</select></div></div>`);
    const vrf = rightsForm(site.allowed || {}, 'video');
    vbox.querySelector('.drop').append(vrf.el);
    const vgo = h(`<div class="inline" style="margin-top:8px"><button class="btn primary" type="button" data-vgo disabled>영상 제안</button>
      ${vid ? '<button class="btn" type="button" data-vrm>영상 빼기</button>' : ''}<span data-vmsg></span></div>`);
    vbox.querySelector('.drop').append(vgo);
    pb.append(vbox);
    let vfile = null;
    vbox.querySelector('[data-vfile]').onchange = e => {
      const f = e.target.files[0];
      const m = vgo.querySelector('[data-vmsg]');
      vfile = null; vgo.querySelector('[data-vgo]').disabled = true; m.textContent = '';
      if (!f) return;
      if (!/\.(webm|mp4)$/i.test(f.name)) { m.textContent = '.webm 또는 .mp4만 됩니다'; m.className = 'err'; return; }
      if (f.size > VIDEO_MAX) { m.textContent = `40MB를 넘습니다 (${fmtBytes(f.size)})`; m.className = 'err'; return; }
      vfile = f;
      vbox.querySelector('[data-vprev]').innerHTML = `<video class="prev" style="margin-top:8px" src="${URL.createObjectURL(f)}" controls muted playsinline></video>`;
      vgo.querySelector('[data-vgo]').disabled = false;
    };
    vgo.querySelector('[data-vgo]').onclick = async () => {
      const m = vgo.querySelector('[data-vmsg]');
      try {
        const rights = vrf.read();
        const ext = vfile.name.toLowerCase().endsWith('.mp4') ? 'mp4' : 'webm';
        const file = `uploads/${safeName(s.sceneID)}.video.${ext}`;
        await store.files.put(file, vfile);
        store.add({ op: 'art.video', scene: s.sceneID, file, mode: vbox.querySelector('[data-mode]').value, rights });
      } catch (err) { m.textContent = err.message; m.className = 'err'; }
    };
    const vrm = vgo.querySelector('[data-vrm]');
    if (vrm) vrm.onclick = () => store.add({ op: 'art.video', scene: s.sceneID, file: null, mode: vid?.mode || 'background', rights: null });

    // portraits
    pb.append(h(`<h3 class="sec">나오는 히로인 초상</h3>`));
    const casts = this.sceneCasts(s);
    if (!casts.length) pb.append(h('<p class="muted">이 장면에 나오는 히로인이 없습니다.</p>'));
    const wrap = h('<div class="portraits"></div>');
    for (const c of casts) {
      const fig = h(`<figure><img src="${esc(c.portrait || '')}" alt=""><figcaption>${esc(c.nameKo)}${c.pending ? ' · <b>바뀜(제안)</b>' : ''}</figcaption>
        <button class="btn small" type="button">초상 바꾸기</button></figure>`);
      fig.querySelector('button').onclick = () => this.portraitForm(pb, c);
      wrap.append(fig);
    }
    pb.append(wrap);
    pb.append(h('<div data-portrait-form></div>'));
  }

  portraitForm(pb, cast) {
    const holder = pb.querySelector('[data-portrait-form]');
    const base = (cast.portrait || '').split('/').pop();
    const name = /^M\d+-portrait\.png$/.test(base) ? base : `${safeName(cast.castID)}-portrait.png`;
    const box = h(`<div class="drop"><b>${esc(cast.nameKo)} 초상 바꾸기</b>
      <p class="muted" style="margin:2px 0 6px">PNG만. 816×1088보다 크면 비율을 지켜 줄입니다(PNG 유지). 모든 장면에 같이 바뀝니다.</p>
      <input type="file" accept="image/png" data-pfile><div data-pprev></div></div>`);
    const rf = rightsForm(this.site.allowed || {}, 'portrait');
    box.append(rf.el);
    const go = h(`<div class="inline" style="margin-top:8px"><button class="btn primary" type="button" disabled>초상 제안</button><button class="btn" type="button" data-cancel>그만두기</button><span data-msg></span></div>`);
    box.append(go);
    holder.replaceChildren(box);
    box.scrollIntoView({ block: 'nearest' });
    let blob = null;
    box.querySelector('[data-pfile]').onchange = async e => {
      const f = e.target.files[0];
      const m = go.querySelector('[data-msg]');
      blob = null; go.querySelector('.primary').disabled = true;
      if (!f) return;
      if (f.type !== 'image/png' && !/\.png$/i.test(f.name)) { m.textContent = 'PNG만 됩니다'; m.className = 'err'; return; }
      const img = await loadImageFile(f);
      const c = fitCanvas(img, 816, 1088);
      blob = (c.width === img.naturalWidth && c.height === img.naturalHeight) ? f : await toBlob(c, 'image/png');
      box.querySelector('[data-pprev]').innerHTML = `<img style="height:200px;margin-top:8px;border-radius:8px" src="${URL.createObjectURL(blob)}" alt="">
        <p class="muted" style="margin:2px 0 0">${img.naturalWidth}×${img.naturalHeight} → ${c.width}×${c.height} PNG ${fmtBytes(blob.size)}</p>`;
      go.querySelector('.primary').disabled = false;
    };
    go.querySelector('[data-cancel]').onclick = () => holder.replaceChildren();
    go.querySelector('.primary').onclick = async () => {
      const m = go.querySelector('[data-msg]');
      try {
        const rights = rf.read();
        const file = `uploads/${name}`;
        await this.store.files.put(file, blob);
        this.store.add({ op: 'art.portrait', castID: cast.castID, file, rights });
      } catch (err) { m.textContent = err.message; m.className = 'err'; }
    };
  }

  // ================================================================ 기획
  renderPlanning(pb, s) {
    const site = this.site, orig = site.scenes[s.sceneID];
    const p = s.planning || {};
    const op = orig.planning || {};
    const allowed = site.allowed || {};
    const set = (f, value, base) => this.store.add({ op: 'scene.set', scene: s.sceneID, field: f, value }, String(base ?? ''), { fromPanel: true });
    const presentSlots = (s.present || []).map(x => x.slot);
    pb.append(h(`<h3 class="sec">고정 정보 (여기서 바꾸지 않음)</h3>`));
    pb.append(h(`<dl class="kv"><dt>날짜</dt><dd>${esc(s.date || '')}</dd>
      <dt>장소</dt><dd>${esc(s.location?.nameKo || '')} <span class="mono muted">${esc(s.location?.id || '')}</span></dd>
      <dt>계절</dt><dd>${esc(SEASON_KO[s.season] || s.season || '')}</dd>
      <dt>나오는 사람</dt><dd>${(s.present || []).map(x => `${esc(x.slot)} ${esc(this.castName(x.castID) || (x.castID ? x.castID : '(같이 걷기로 한 사람)'))}`).join(', ') || '없음'}</dd>
      <dt>선택 축</dt><dd>${esc(this.axisText(p.choiceAxis || orig.choiceAxis))}</dd>
      <dt>게임 사건</dt><dd class="mono">${esc(s.gameEventID || '')}</dd></dl>`));
    pb.append(h(`<h3 class="sec">장면 기획</h3>`));
    const form = h('<div></div>');
    const inputs = [
      ['situationKo', '상황', 'textarea'], ['moodKo', '분위기', 'textarea'], ['spot', '자리(장소 안 구체적 위치)', 'text'],
    ];
    for (const [f, label, type] of inputs) {
      const changed = String(p[f] ?? '') !== String(op[f] ?? '');
      const el = type === 'textarea'
        ? h(`<div><label class="f">${label}</label><textarea class="inp${changed ? ' changed' : ''}" rows="3"></textarea></div>`)
        : h(`<div><label class="f">${label}</label><input class="inp${changed ? ' changed' : ''}"></div>`);
      const i = el.querySelector('textarea,input');
      i.value = p[f] ?? '';
      if (type === 'textarea') requestAnimationFrame(() => grow(i));
      i.addEventListener('input', () => { if (type === 'textarea') grow(i); set(f, i.value, op[f]); i.classList.toggle('changed', i.value !== String(op[f] ?? '')); });
      form.append(el);
    }
    const row = h(`<div class="inline" style="gap:14px;align-items:flex-end"></div>`);
    const clock = h(`<div><label class="f">시각</label><input class="inp" type="time" style="width:auto"></div>`);
    clock.querySelector('input').value = p.clock || s.clock || '';
    clock.querySelector('input').onchange = e => set('clock', e.target.value, op.clock ?? orig.clock);
    const weather = h(`<div><label class="f">날씨</label><select class="inp" style="width:auto">${(allowed.weather || Object.keys(WEATHER_KO)).map(w => opt(w, WEATHER_KO[w] || w, (p.weather || s.weather) === w)).join('')}</select></div>`);
    weather.querySelector('select').onchange = e => set('weather', e.target.value, op.weather ?? orig.weather);
    const tod = h(`<div><label class="f">때</label><select class="inp" style="width:auto">${(allowed.timeOfDay || Object.keys(TOD_KO)).map(w => opt(w, TOD_KO[w] || w, (p.timeOfDay || s.timeOfDay) === w)).join('')}</select></div>`);
    tod.querySelector('select').onchange = e => set('timeOfDay', e.target.value, op.timeOfDay ?? orig.timeOfDay);
    row.append(clock, weather, tod);
    form.append(row);
    if (presentSlots.length) {
      form.append(h(`<label class="f" style="margin-top:14px">자리별 역할 (나오는 자리만)</label>`));
      for (const slot of presentSlots) {
        const pres = (s.present || []).find(x => x.slot === slot);
        const el = h(`<div class="inline" style="margin:4px 0;flex-wrap:nowrap"><span class="mono" style="width:70px">${esc(slot)}</span><span style="width:52px">${esc(this.castName(pres?.castID) || '')}</span><input class="inp" style="flex:1"></div>`);
        const i = el.querySelector('input');
        const ob = (op.slotRoles || {})[slot] ?? '';
        i.value = (p.slotRoles || {})[slot] ?? '';
        if (i.value !== ob) i.classList.add('changed');
        i.addEventListener('input', () => { set('slotRoles.' + slot, i.value, ob); i.classList.toggle('changed', i.value !== ob); });
        form.append(el);
      }
    }
    pb.append(form);
    pb.append(h(`<h3 class="sec">사건 흐름</h3>`));
    pb.append(this.flowView(s.eventID || this.nodes.get(s.sceneID)?.parent, s.sceneID));
    pb.append(h(`<p class="note">구조 변경은 사건 설계 PR로. (비트 추가, 선택지 다시 잇기는 이 화면에서 하지 않습니다.)</p>`));
  }

  axisText(a) {
    if (!a) return '없음';
    const parts = [];
    if (a.kind) parts.push({ relationship: '관계', favor: '호감', personality: '성격' }[a.kind] || a.kind);
    if (a.axis) parts.push('축 ' + a.axis);
    if (a.situationTag) parts.push('상황 ' + a.situationTag);
    if (a.trapFor) parts.push('함정 ' + a.trapFor);
    if (a.stageBeat) parts.push('단계 비트');
    if (a.flow) parts.push('흐름 ' + a.flow);
    if (a.writes) parts.push('기억 ' + a.writes);
    return parts.join(' · ');
  }

  flowView(eventId, hereId) {
    const site = this.site;
    const nodes = site.graph?.nodes || [];
    const edges = site.graph?.edges || [];
    const kidsOf = id => nodes.filter(n => n.parent === id);
    const title = id => this.nodes.get(id)?.title || id;
    const scenes = kidsOf(eventId).filter(n => site.scenes?.[n.id] || n.kind === 'scene' || n.kind === 'ending');
    if (!scenes.length) return h('<p class="muted">이 사건에는 펼친 장면이 없습니다.</p>');
    const out = (id, kind = 'flow') => edges.filter(e => e.from === id && e.kind === kind);
    const ol = h('<ol class="flow"></ol>');
    for (const sc of scenes) {
      const choice = kidsOf(sc.id).find(n => n.kind === 'choice');
      const opts = choice ? kidsOf(choice.id).filter(n => n.kind === 'option') : [];
      let sub = '';
      if (opts.length) {
        sub = `<div class="muted">${esc(choice.title || '선택')}</div><ul>` + opts.map(o => {
          const to = out(o.id);
          return `<li>${esc(o.title)} → ${to.length ? to.map(e => `<a data-go="${esc(e.to)}">${esc(title(e.to))}</a>${e.label ? ` <span class="muted">(${esc(e.label)})</span>` : ''}`).join(', ') : '<span class="muted">끝</span>'}</li>`;
        }).join('') + '</ul>';
      } else {
        const to = out(sc.id);
        sub = to.length ? `<ul><li>→ ${to.map(e => `<a data-go="${esc(e.to)}">${esc(title(e.to))}</a>`).join(', ')}</li></ul>` : '';
      }
      const li = h(`<li class="${sc.id === hereId ? 'here' : ''}"><a data-go="${esc(sc.id)}"><b>${esc(sc.title || sc.id)}</b></a> <span class="mono muted">${esc(sc.id)}</span>${sub}</li>`);
      ol.append(li);
    }
    ol.querySelectorAll('[data-go]').forEach(a => a.onclick = () => this.ctx.focusNode(a.dataset.go));
    return ol;
  }

  // ================================================================ 소리
  normAudio(a) {
    a = a || {};
    const id = v => (v && typeof v === 'object') ? (v.audioID || v.id) : v;
    const bgm = !('bgm' in a) || a.bgm === undefined ? 'keep' : a.bgm === null ? 'stop' : id(a.bgm);
    const ambience = a.ambience == null ? 'none' : id(a.ambience);
    const vol = a.volume ?? (a.bgm && a.bgm.volume) ?? (a.ambience && a.ambience.volume) ?? 0.6;
    return { bgm, ambience, volume: Number(vol) };
  }

  renderSound(pb, s) {
    const cur = this.normAudio(s.audio);
    const orig = this.normAudio(this.site.scenes[s.sceneID].audio);
    const base = JSON.stringify([orig.bgm, orig.ambience, orig.volume]);
    const assets = this.store.audioAssets();
    const label = a => `${a.labelKo || a.id}${a.pending ? ' (새것)' : ''} · ${a.kind || ''}`;
    const box = h(`<div><h3 class="sec">이 장면의 소리</h3>
      <label class="f">배경음악</label><select class="inp" data-bgm>${opt('keep', '앞 장면 것 이어서 (keep)', cur.bgm === 'keep')}${opt('stop', '멈춤 (stop)', cur.bgm === 'stop')}
        ${assets.filter(a => a.kind !== 'sfx').map(a => opt(a.id, label(a), cur.bgm === a.id)).join('')}</select>
      <label class="f">환경음</label><select class="inp" data-amb>${opt('none', '없음', cur.ambience === 'none')}
        ${assets.filter(a => a.kind !== 'sfx').map(a => opt(a.id, label(a), cur.ambience === a.id)).join('')}</select>
      <label class="f">음량 <span data-vlbl>${cur.volume.toFixed(2)}</span></label><input type="range" min="0" max="1" step="0.05" data-vol style="width:100%">
      <div class="inline" style="margin-top:8px"><button class="btn" type="button" data-play>▶ 들어 보기</button><button class="btn" type="button" data-stop>■ 멈춤</button><span class="muted" data-pmsg></span></div></div>`);
    box.querySelector('[data-vol]').value = cur.volume;
    const read = () => ({ bgm: box.querySelector('[data-bgm]').value, ambience: box.querySelector('[data-amb]').value, volume: Number(box.querySelector('[data-vol]').value) });
    const commit = () => { const v = read(); this.store.add({ op: 'sound.scene', scene: s.sceneID, ...v }, base, { fromPanel: true }); };
    box.querySelector('[data-bgm]').onchange = commit;
    box.querySelector('[data-amb]').onchange = commit;
    box.querySelector('[data-vol]').oninput = e => { box.querySelector('[data-vlbl]').textContent = Number(e.target.value).toFixed(2); this.audio.volume = Number(e.target.value); };
    box.querySelector('[data-vol]').onchange = commit;
    box.querySelector('[data-play]').onclick = () => {
      const v = read();
      const id = v.bgm !== 'keep' && v.bgm !== 'stop' ? v.bgm : (v.ambience !== 'none' ? v.ambience : null);
      const a = assets.find(x => x.id === id);
      const m = box.querySelector('[data-pmsg]');
      if (!a || !a.path) { m.textContent = v.bgm === 'keep' ? '이어서 재생: 앞 장면 소리를 씁니다' : '들을 소리가 없습니다'; return; }
      this.audio.src = a.path; this.audio.volume = v.volume; this.audio.loop = true;
      this.audio.play().then(() => { m.textContent = '재생 중: ' + (a.labelKo || a.id); }).catch(err => { m.textContent = '재생 못 함: ' + err.message; });
    };
    box.querySelector('[data-stop]').onclick = () => { this.audio.pause(); box.querySelector('[data-pmsg]').textContent = ''; };
    pb.append(box);

    pb.append(h(`<h3 class="sec">새 소리 올리기</h3>`));
    const up = h(`<div class="drop"><p class="muted" style="margin:0 0 6px">.ogg 파일, 15MB 이하.</p>
      <input type="file" accept=".ogg,audio/ogg" data-afile><div data-aprev></div>
      <label class="f">종류</label><select class="inp" data-kind>${opt('bgm', '배경음악 (bgm)')}${opt('ambience', '환경음 (ambience)')}${opt('sfx', '효과음 (sfx)')}</select>
      <label class="f">소리 ID (<span class="mono">asset.audio.이름</span>)</label><input class="inp mono" data-aid placeholder="asset.audio.spring_evening">
      <label class="f">이름(한국어)</label><input class="inp" data-alabel></div>`);
    const rf = rightsForm(this.site.allowed || {}, 'audio');
    up.append(rf.el);
    const go = h(`<div class="inline" style="margin-top:8px"><button class="btn primary" type="button" disabled>소리 제안</button><span data-msg></span></div>`);
    up.append(go);
    pb.append(up);
    let file = null;
    up.querySelector('[data-afile]').onchange = e => {
      const f = e.target.files[0];
      const m = go.querySelector('[data-msg]');
      file = null; go.querySelector('button').disabled = true; m.textContent = '';
      if (!f) return;
      if (!/\.ogg$/i.test(f.name)) { m.textContent = '.ogg만 됩니다'; m.className = 'err'; return; }
      if (f.size > AUDIO_MAX) { m.textContent = `15MB를 넘습니다 (${fmtBytes(f.size)})`; m.className = 'err'; return; }
      file = f;
      const idIn = up.querySelector('[data-aid]');
      if (!idIn.value) idIn.value = 'asset.audio.' + safeName(f.name.replace(/\.ogg$/i, '')).replace(/[.-]/g, '_');
      up.querySelector('[data-aprev]').innerHTML = `<audio controls src="${URL.createObjectURL(f)}" style="width:100%;margin-top:6px"></audio>`;
      go.querySelector('button').disabled = false;
    };
    go.querySelector('button').onclick = async () => {
      const m = go.querySelector('[data-msg]');
      try {
        const id = up.querySelector('[data-aid]').value.trim();
        if (!/^asset\.audio\.[a-z0-9_]+$/.test(id)) throw new Error('소리 ID는 asset.audio.이름(영문 소문자·숫자·_) 모양이어야 합니다');
        if (this.store.audioAssets().some(a => a.id === id)) throw new Error('이미 있는 ID입니다');
        const labelKo = up.querySelector('[data-alabel]').value.trim();
        if (!labelKo) throw new Error('이름(한국어)을 적어 주세요');
        const rights = rf.read();
        const path = `uploads/${id.slice('asset.audio.'.length)}.ogg`;
        await this.store.files.put(path, file);
        this.store.add({ op: 'sound.upload', id, kind: up.querySelector('[data-kind]').value, labelKo, file: path, rights });
        this.ctx.toast('새 소리를 변경에 넣었습니다. 위 선택에서 고를 수 있습니다.');
      } catch (err) { m.textContent = err.message; m.className = 'err'; }
    };
  }

  // ================================================================ 미리보기
  castName(castID) {
    if (!castID) return '';
    const c = (this.site.casts || []).find(x => x.castID === castID);
    return c ? c.nameKo : '';
  }

  /** Casts drawn in the scene; a slot without a castID (@focus) resolves from the row or the stage ranges. */
  sceneCasts(s, row) {
    const casts = this.store.casts();
    const ids = [];
    for (const p of s.present || []) {
      if (p.castID) ids.push(p.castID);
      else {
        const m = row && row.path.match(/cast\.\d\d/);
        const spc = row && (this.site.speakers || []).find(x => x.id === row.speaker)?.castID;
        const focus = (m && m[0]) || spc || (s.stageRanges || [])[0]?.castID;
        if (!row) (s.stageRanges || []).forEach(r => ids.push(r.castID));
        else if (focus) ids.push(focus);
      }
    }
    return [...new Set(ids)].map(id => casts.find(c => c.castID === id)).filter(Boolean);
  }

  renderPreview(pb, s) {
    const rows = s.rows;
    const cur = this.curRow.get(s.sceneID) || (rows.find(r => r.speaker && r.speaker !== 'narrator') || rows[0])?.path;
    if (cur) this.curRow.set(s.sceneID, cur);
    const sel = h(`<div><label class="f">보여 줄 줄 (대사 탭에서 고른 줄을 따라갑니다)</label><select class="inp">${rows.map(r =>
      opt(r.path, `${r.group} · ${(this.site.speakers || []).find(x => x.id === r.speaker)?.nameKo || ''} ${r.text.slice(0, 40)}`, r.path === cur)).join('')}</select></div>`);
    sel.querySelector('select').onchange = e => { this.curRow.set(s.sceneID, e.target.value); this.drawStage(); };
    pb.append(sel);
    const cv = h('<canvas class="stage" width="1600" height="900" style="margin-top:10px" aria-label="장면 미리보기"></canvas>');
    pb.append(cv);
    pb.append(h(`<p class="muted" style="font-size:12px;margin:4px 0">그림 배치는 게임과 같은 1600×900 기준(초상 540×720, 위 y=240)입니다. 움직임·전환은 없습니다.</p>`));
    this.drawStage();

    // real game preview
    pb.append(h(`<h3 class="sec">실제 게임에서 보기</h3>`));
    if (!this.site.gamePreview) {
      pb.append(h(`<p class="note">이 사이트에는 게임 웹 빌드가 아직 없습니다. 위 그림 미리보기만 됩니다.</p>`));
      return;
    }
    const casts = this.sceneCasts(s);
    const box = h(`<div><p class="note">게임 미리보기는 마지막으로 만든(병합된) 판입니다. 아직 보내지 않은 변경은 들어 있지 않습니다.</p><div class="sliders"></div><div data-mem></div>
      <div class="inline" style="margin-top:10px"><button class="btn primary" type="button">실제 게임에서 보기</button></div></div>`);
    const sl = box.querySelector('.sliders');
    for (const c of casts) {
      const r = (s.stageRanges || []).find(x => x.castID === c.castID) || { min: 0, max: 100 };
      const key = s.sceneID + '|' + c.castID;
      const v = this.gameAff.get(key) ?? r.min ?? 0;
      sl.append(h(`<span>${esc(c.nameKo)} 호감</span>`));
      const input = h(`<input type="range" min="0" max="100" step="5" title="닿는 범위 ${r.min}~${r.max}">`);
      const out = h(`<b class="mono">${v}</b>`);
      input.value = v;
      input.oninput = () => { out.textContent = input.value; this.gameAff.set(key, Number(input.value)); };
      sl.append(input, out);
    }
    const mem = box.querySelector('[data-mem]');
    for (const m of MEMORIES) {
      const v = this.gameMem.get(m.id) || '';
      const el = h(`<div class="inline" style="margin-top:6px"><span style="width:110px">${esc(m.ko)}</span><span class="mono muted">${esc(m.id)}</span>
        <select class="inp" style="width:auto">${opt('', '없음', !v)}${(this.site.casts || []).map(c => opt(c.castID, c.nameKo, v === c.castID)).join('')}</select></div>`);
      el.querySelector('select').onchange = e => this.gameMem.set(m.id, e.target.value);
      mem.append(el);
    }
    box.querySelector('.primary').onclick = () => {
      const aff = casts.map(c => {
        const r = (s.stageRanges || []).find(x => x.castID === c.castID) || { min: 0 };
        return `${encodeURIComponent(c.castID)}:${this.gameAff.get(s.sceneID + '|' + c.castID) ?? r.min ?? 0}`;
      }).join(',');
      const memq = MEMORIES.filter(m => this.gameMem.get(m.id)).map(m => `${encodeURIComponent(m.id)}:${encodeURIComponent(this.gameMem.get(m.id))}`).join(',');
      const url = `${this.site.gamePreview}?scene=${encodeURIComponent(s.sceneID)}&aff=${aff}${memq ? '&mem=' + memq : ''}`;
      window.open(url, '_blank', 'noopener');
    };
    pb.append(box);
  }

  async drawStage() {
    const cv = this.root.querySelector('canvas.stage');
    if (!cv || !this.isScene(this.id)) return;
    const token = (this._drawToken = (this._drawToken || 0) + 1);
    const s = this.store.scene(this.id);
    const row = s.rows.find(r => r.path === this.curRow.get(s.sceneID)) || s.rows[0];
    const casts = this.sceneCasts(s, row);
    const vid = s.art.video;
    const [bgImg, frame, ...portraits] = await Promise.all([
      image(s.art.background?.path),
      vid && vid.mode === 'background' && (vid.url || vid.path) ? videoFrame(vid.url || vid.path) : Promise.resolve(null),
      ...casts.map(c => image(c.portrait)),
    ]);
    if (token !== this._drawToken) return;
    const g = cv.getContext('2d');
    g.clearRect(0, 0, 1600, 900);
    g.fillStyle = '#111'; g.fillRect(0, 0, 1600, 900);
    const cover = (src, w, hh, x, y, W, H, top) => {
      const sc = Math.max(W / w, H / hh);
      const dw = w * sc, dh = hh * sc;
      g.drawImage(src, x + (W - dw) / 2, top ? y : y + (H - dh) / 2, dw, dh);
    };
    if (frame) cover(frame, frame.videoWidth, frame.videoHeight, 0, 0, 1600, 900);
    else if (bgImg) cover(bgImg, bgImg.naturalWidth, bgImg.naturalHeight, 0, 0, 1600, 900);
    const speakerCast = (this.site.speakers || []).find(x => x.id === row?.speaker)?.castID;
    const centres = CENTRES[Math.min(casts.length, 3)] || [];
    casts.slice(0, 3).forEach((c, i) => {
      const img = portraits[i];
      if (!img) return;
      g.save();
      g.beginPath(); g.rect(centres[i] - 270, 240, 540, 720); g.clip();
      if (speakerCast && speakerCast !== c.castID) g.filter = 'brightness(0.78)';
      cover(img, img.naturalWidth, img.naturalHeight, centres[i] - 270, 240, 540, 720, true);
      g.restore();
    });
    if (vid && vid.mode === 'cutin') {
      g.fillStyle = 'rgba(0,0,0,.55)'; g.fillRect(1180, 40, 380, 60);
      g.fillStyle = '#fff'; g.font = '28px "Noto Sans KR", sans-serif'; g.fillText('컷인 영상 자리', 1210, 80);
    }
    if (!row) return;
    const slotCast = slot => (s.present || []).find(p => p.slot === slot)?.castID;
    const text = renderTokens(row.text, { castName: id => this.castName(id), slotCast });
    const om = row.path.match(OPTION_TEXT);
    const round = (x, y, w, hh, r) => { g.beginPath(); g.roundRect(x, y, w, hh, r); };
    if (om || row.path === '/prompt') {
      // choice menu: all options of the scene (focus variant when the row is one)
      const focus = om && om[3];
      const opts = s.rows.filter(r => { const m = r.path.match(OPTION_TEXT); return m && (focus ? m[3] === focus : !m[3]); });
      const prompt = s.rows.find(r => r.path === '/prompt');
      g.fillStyle = 'rgba(0,0,0,.35)'; g.fillRect(0, 0, 1600, 900);
      let y = 450 - opts.length * 50;
      if (prompt) { g.fillStyle = '#fff'; g.font = '600 40px "Noto Sans KR", sans-serif'; g.textAlign = 'center'; g.fillText(renderTokens(prompt.text, { castName: id => this.castName(id), slotCast }), 800, y - 40); }
      for (const o of opts) {
        const on = o.path === row.path;
        round(400, y, 800, 80, 20); g.fillStyle = on ? '#fff' : 'rgba(255,255,255,.82)'; g.fill();
        if (on) { g.lineWidth = 5; g.strokeStyle = '#b4546f'; g.stroke(); }
        g.fillStyle = '#1d2a3d'; g.font = '34px "Noto Sans KR", sans-serif'; g.textAlign = 'center';
        g.fillText(renderTokens(o.text, { castName: id => this.castName(id), slotCast }), 800, y + 52);
        y += 100;
      }
      g.textAlign = 'start';
      return;
    }
    round(100, 640, 1400, 230, 26); g.fillStyle = 'rgba(255,255,255,.94)'; g.fill();
    const sp = (this.site.speakers || []).find(x => x.id === row.speaker);
    if (sp && sp.id !== 'narrator') {
      g.font = '700 34px "Noto Sans KR", sans-serif';
      const w = g.measureText(sp.nameKo).width + 60;
      round(130, 600, w, 60, 18); g.fillStyle = sp.color || '#25364a'; g.fill();
      g.fillStyle = '#fff'; g.fillText(sp.nameKo, 160, 642);
    }
    g.fillStyle = sp && sp.id === 'narrator' ? '#4a4f5a' : '#1d2a3d';
    g.font = '38px "Noto Sans KR", sans-serif';
    const lines = [];
    let line = '';
    for (const ch of text) {
      if (g.measureText(line + ch).width > 1320) { lines.push(line); line = ''; }
      line += ch;
    }
    if (line) lines.push(line);
    lines.slice(0, 4).forEach((l, i) => g.fillText(l, 140, 715 + i * 50));
  }

  // ================================================================ 요약 (month, day, event, choice, option)
  renderSummary(pb, node) {
    const site = this.site;
    const nodes = site.graph?.nodes || [];
    const edges = site.graph?.edges || [];
    const desc = [];
    const walk = id => nodes.filter(n => n.parent === id).forEach(n => { desc.push(n); walk(n.id); });
    walk(node.id);
    const count = k => desc.filter(n => n.kind === k).length;
    const scenes = desc.filter(n => site.scenes?.[n.id]);
    const lines = scenes.reduce((a, n) => a + this.store.scene(n.id).rows.length, 0);
    const changed = this.store.changedScenes();
    const d = node.data || {};
    pb.append(h(`<dl class="kv"><dt>종류</dt><dd>${esc(KIND_KO[node.kind] || node.kind)}</dd>
      ${d.date || d.month ? `<dt>날짜</dt><dd>${esc(d.date || d.month)}${d.weekday ? ' (' + esc(d.weekday) + ')' : ''}</dd>` : ''}
      ${count('day') ? `<dt>날짜 수</dt><dd>${count('day')}</dd>` : ''}
      ${count('event') ? `<dt>사건</dt><dd>${count('event')}</dd>` : ''}
      ${scenes.length ? `<dt>장면</dt><dd>${scenes.length} (대사 ${lines}줄, 선택 ${count('choice')}, 선택지 ${count('option')})</dd>` : ''}
      ${scenes.some(n => changed.has(n.id)) ? `<dt>보내지 않은 변경</dt><dd>${scenes.filter(n => changed.has(n.id)).length}개 장면</dd>` : ''}</dl>`));
    const skip = new Set(['date', 'month', 'weekday', 'sceneIDs', 'gameEventIDs', 'background']);
    const extra = Object.entries(d).filter(([k, v]) => !skip.has(k) && v !== null && v !== '' && !(Array.isArray(v) && !v.length));
    if (extra.length) {
      pb.append(h(`<h3 class="sec">자료</h3>`));
      pb.append(h(`<dl class="kv">${extra.map(([k, v]) => `<dt class="mono">${esc(k)}</dt><dd>${Array.isArray(v) ? v.map(x => esc(typeof x === 'object' ? JSON.stringify(x) : x)).join('<br>')
        : typeof v === 'object' ? `<span class="mono">${esc(JSON.stringify(v))}</span>` : esc(v)}</dd>`).join('')}</dl>`));
    }
    const conn = edges.filter(e => e.kind !== 'contains' && (e.from === node.id || e.to === node.id));
    if (conn.length) {
      pb.append(h(`<h3 class="sec">이어진 선</h3>`));
      const ul = h('<ul class="flow"></ul>');
      for (const e of conn) {
        const other = e.from === node.id ? e.to : e.from;
        ul.append(h(`<li>${e.from === node.id ? '→' : '←'} <a data-go="${esc(other)}">${esc(this.nodes.get(other)?.title || other)}</a> <span class="muted">${esc({ flow: '흐름', next: '다음', opens: '열림' }[e.kind] || e.kind)}${e.label ? ' · ' + esc(e.label) : ''}</span></li>`));
      }
      ul.querySelectorAll('[data-go]').forEach(a => a.onclick = () => this.ctx.focusNode(a.dataset.go));
      pb.append(ul);
    }
    if (node.kind === 'event' && scenes.length) {
      pb.append(h(`<h3 class="sec">흐름</h3>`));
      pb.append(this.flowView(node.id, null));
    }
    if (node.kind === 'choice' || node.kind === 'option') {
      let sc = node.parent;
      while (sc && !site.scenes?.[sc]) sc = this.nodes.get(sc)?.parent;
      if (sc) {
        const b = h(`<button class="btn" type="button" style="margin-top:12px">이 선택이 있는 장면 열기 (${esc(sc)})</button>`);
        b.onclick = () => this.ctx.focusNode(sc);
        pb.append(b);
        pb.append(h(`<p class="note">선택지 글과 반응 대사는 장면의 대사 탭에서 고칩니다.</p>`));
      }
    }
    const kids = nodes.filter(n => n.parent === node.id);
    if (kids.length && node.kind !== 'event') {
      pb.append(h(`<h3 class="sec">안에 든 것</h3>`));
      const ul = h('<ul class="flow"></ul>');
      kids.forEach(k => ul.append(h(`<li><a data-go="${esc(k.id)}">${esc(k.title || k.id)}</a> <span class="muted">${esc(KIND_KO[k.kind] || k.kind)} · ${esc(k.sub || '')}</span></li>`)));
      ul.querySelectorAll('[data-go]').forEach(a => a.onclick = () => this.ctx.focusNode(a.dataset.go));
      pb.append(ul);
    }
  }
}
