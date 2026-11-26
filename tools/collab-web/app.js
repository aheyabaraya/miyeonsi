// Collaboration page entry: loads site.json, keeps pending change-set ops (collab.changeset.v1),
// wires the graph, the side panel, live voice checks and the save bar.
import { GraphView, esc } from './graph.js';
import { VoiceService, buildRequest } from './voice.js';
import { Panel } from './editors.js';

const $ = s => document.querySelector(s);
const PENDING_KEY = 'miyeonsi.collab.pending.v1';
const AUTHOR_KEY = 'miyeonsi.collab.author';
const PANEL_W_KEY = 'miyeonsi.collab.panelW';
const MAX_TOTAL = 45 * 1000 * 1000;
const PART_OF = { 'line.set': 'writing', 'line.insert': 'writing', 'line.delete': 'writing', 'line.voiceOff': 'writing',
  'scene.set': 'planning', 'art.background': 'art', 'art.uploadBackground': 'art', 'art.video': 'art', 'art.portrait': 'art',
  'sound.scene': 'sound', 'sound.upload': 'sound' };
const PART_KO = { writing: '대사', art: '그림', planning: '기획', sound: '소리' };
const VRANK = { none: -1, pass: 0, exception: 1, warn: 2, fail: 3 };

function lsGet(key, fallback) { try { const v = localStorage.getItem(key); return v == null ? fallback : JSON.parse(v); } catch { return fallback; } }
function lsSet(key, value) { try { localStorage.setItem(key, JSON.stringify(value)); return true; } catch { return false; } }

export function toast(msg, ms = 3200) {
  const t = document.createElement('div');
  t.className = 'toast'; t.textContent = msg;
  document.body.append(t);
  setTimeout(() => t.remove(), ms);
}

// ------------------------------------------------------------------ upload file store (IndexedDB, memory fallback)
const fileDb = {
  mem: new Map(), urls: new Map(), db: null,
  async open() {
    if (this.db !== null) return this.db;
    this.db = await new Promise(res => {
      try {
        const r = indexedDB.open('miyeonsi-collab', 1);
        r.onupgradeneeded = () => r.result.createObjectStore('files');
        r.onsuccess = () => res(r.result);
        r.onerror = () => res(false);
      } catch { res(false); }
    });
    return this.db;
  },
  async tx(mode, fn) {
    const db = await this.open();
    if (!db) return undefined;
    return new Promise(res => {
      try {
        const t = db.transaction('files', mode);
        const req = fn(t.objectStore('files'));
        t.oncomplete = () => res(req && req.result);
        t.onerror = () => res(undefined);
      } catch { res(undefined); }
    });
  },
  async put(name, blob) { this.mem.set(name, blob); this._dropUrl(name); await this.tx('readwrite', s => s.put(blob, name)); },
  async get(name) {
    if (this.mem.has(name)) return this.mem.get(name);
    const b = await this.tx('readonly', s => s.get(name));
    if (b) this.mem.set(name, b);
    return b || null;
  },
  async del(name) { this.mem.delete(name); this._dropUrl(name); await this.tx('readwrite', s => s.delete(name)); },
  async keys() { return (await this.tx('readonly', s => s.getAllKeys())) || [...this.mem.keys()]; },
  url(name) {
    if (this.urls.has(name)) return this.urls.get(name);
    const b = this.mem.get(name);
    if (!b) return null;
    const u = URL.createObjectURL(b);
    this.urls.set(name, u);
    return u;
  },
  _dropUrl(name) { const u = this.urls.get(name); if (u) { URL.revokeObjectURL(u); this.urls.delete(name); } },
};

// ------------------------------------------------------------------ pointer helpers for row ops
function splitIndex(path) {
  const i = path.lastIndexOf('/');
  return [path.slice(0, i), Number(path.slice(i + 1))];
}
function renumber(rows, arr, from, delta) {
  const re = new RegExp('^' + arr.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '/(\\d+)/');
  for (const r of rows) {
    for (const k of ['path', 'speakerPath']) {
      const v = r[k];
      if (!v) continue;
      const m = v.match(re);
      if (m && Number(m[1]) >= from) r[k] = `${arr}/${Number(m[1]) + delta}/` + v.slice(m[0].length);
    }
  }
}

// ------------------------------------------------------------------ store
class Store {
  constructor(site) {
    this.site = site;
    this.ops = [];
    this.version = 0;
    this.subs = new Set();
    this._cache = new Map();
    this._cacheVersion = -1;
    this.files = fileDb;
  }

  subscribe(fn) { this.subs.add(fn); return () => this.subs.delete(fn); }
  _emit(info) {
    this.version++;
    this._persist();
    for (const fn of this.subs) fn(info || {});
  }
  _persist() {
    const ok = lsSet(PENDING_KEY, { commit: this.site.builtFrom?.commit || null, ops: this.ops });
    if (!ok && !this._warned) { this._warned = true; toast('이 브라우저는 변경을 저장해 두지 못합니다(저장소 막힘). 새로고침하면 사라집니다.', 6000); }
  }
  restore() {
    const saved = lsGet(PENDING_KEY, null);
    if (!saved || !Array.isArray(saved.ops) || !saved.ops.length) return;
    this.ops = saved.ops;
    this.version++;
    const bad = this._derivedAll().bad;
    if (saved.commit && saved.commit !== (this.site.builtFrom?.commit || null)) {
      toast(`지난번 변경 ${this.ops.length}개를 되살렸습니다. 자료가 새로 만들어져서 맞지 않는 변경이 있을 수 있습니다.`, 7000);
    } else {
      toast(`저장해 둔 변경 ${this.ops.length}개를 되살렸습니다.`);
    }
    if (bad.length) toast(`맞지 않는 변경 ${bad.length}개는 목록에서 빨간색으로 표시됩니다.`, 7000);
  }

  partOf(op) { return PART_OF[op.op] || 'mixed'; }
  uid() { return Math.random().toString(36).slice(2, 10) + Date.now().toString(36).slice(-4); }

  _key(op) {
    switch (op.op) {
      case 'line.set': return `${op.op}|${op.scene}|${op.path}`;
      case 'line.voiceOff': return `${op.op}|${op.scene}|${op.path}`;
      case 'scene.set': return `${op.op}|${op.scene}|${op.field}`;
      case 'art.background': case 'art.uploadBackground': return `art.bg|${op.scene}`;
      case 'art.video': return `art.video|${op.scene}`;
      case 'art.portrait': return `art.portrait|${op.castID}`;
      case 'sound.scene': return `sound.scene|${op.scene}`;
      case 'sound.upload': return `sound.upload|${op.id}`;
      default: return null;
    }
  }

  /**
   * Add an op, merging with an earlier op of the same target when no structural op of that
   * scene came after it. `base` is the comparable value before the edit; an op that returns
   * to its base is dropped.
   */
  add(op, base, info) {
    const key = this._key(op);
    if (key) {
      for (let i = this.ops.length - 1; i >= 0; i--) {
        const o = this.ops[i];
        if (o.scene && o.scene === op.scene && (o.op === 'line.insert' || o.op === 'line.delete')) break;
        if (this._key(o) === key) {
          const merged = { ...op, _uid: o._uid, _base: o._base, _t: Date.now() };
          if (o._base !== undefined && o._base === this._cmp(merged)) this.ops.splice(i, 1);
          else this.ops[i] = merged;
          this._emit({ ...info, op: merged });
          return merged;
        }
      }
    }
    const full = { ...op, _uid: this.uid(), _t: Date.now() };
    if (base !== undefined) full._base = base;
    if (full._base !== undefined && full._base === this._cmp(full)) return null;
    this.ops.push(full);
    this._emit({ ...info, op: full });
    return full;
  }

  /** Comparable value of an op for the "back to base" rule. */
  _cmp(op) {
    switch (op.op) {
      case 'line.set': case 'scene.set': return String(op.value ?? '');
      case 'line.voiceOff': return [...op.codes].sort().join(',');
      case 'art.background': return op.id;
      case 'sound.scene': return JSON.stringify([op.bgm, op.ambience, op.volume]);
      default: return undefined;
    }
  }

  update(uid, patch, info) {
    const i = this.ops.findIndex(o => o._uid === uid);
    if (i < 0) return;
    this.ops[i] = { ...this.ops[i], ...patch, _t: Date.now() };
    this._emit({ ...info, op: this.ops[i] });
  }

  undo(uid) {
    const i = this.ops.findIndex(o => o._uid === uid);
    if (i < 0) return;
    this.ops.splice(i, 1);
    this.version++;
    // Ops that only made sense after the undone one (for example text typed into an inserted line) go too.
    const { bad } = this._derivedAll();
    if (bad.length) {
      this.ops = this.ops.filter(o => !bad.includes(o._uid));
      toast(`함께 취소된 변경 ${bad.length}개 (되돌린 변경에 기대던 것)`);
    }
    this._emit({ undo: true });
    this.gcFiles();
  }

  clear() { this.ops = []; this._emit({ cleared: true }); this.gcFiles(); }

  async gcFiles() {
    const used = new Set(this.ops.map(o => o.file).filter(Boolean));
    for (const k of await fileDb.keys()) if (!used.has(k)) await fileDb.del(k);
  }

  // ---------------------------------------------------------------- derived views
  _derivedAll() {
    if (this._cacheVersion !== this.version) {
      this._cache.clear();
      this._cacheVersion = this.version;
      const bad = [];
      for (const id of Object.keys(this.site.scenes || {})) this._cache.set(id, this._derive(id, bad));
      this._bad = bad;
    }
    return { scenes: this._cache, bad: this._bad };
  }

  scene(id) { return this._derivedAll().scenes.get(id) || null; }
  badOps() { return this._derivedAll().bad; }

  _derive(id, bad) {
    const orig = this.site.scenes[id];
    const s = structuredClone(orig);
    s.rows = (s.rows || []).map(r => ({ ...r, voiceOff: [...(r.voiceOff || [])] }));
    s.planning = s.planning || {};
    s.planning.slotRoles = { ...(s.planning.slotRoles || {}) };
    s.art = s.art || { background: null, video: null };
    s.audio = s.audio || { bgm: 'keep', ambience: null };
    s._changed = false;
    s._changedPaths = new Set();
    for (const op of this.ops) {
      if (op.scene !== id) continue;
      try {
        this._apply(s, op);
        s._changed = true;
      } catch (e) {
        bad.push(op._uid);
        op._bad = e.message;
        continue;
      }
      delete op._bad;
    }
    return s;
  }

  _apply(s, op) {
    const rows = s.rows;
    switch (op.op) {
      case 'line.set': {
        if (op.path.endsWith('/speaker')) {
          const hit = rows.filter(r => r.speakerPath === op.path);
          if (!hit.length) throw new Error('없는 화자 위치');
          hit.forEach(r => { r.speaker = op.value; });
        } else {
          const r = rows.find(x => x.path === op.path);
          if (!r) throw new Error('없는 줄 위치');
          r.text = op.value;
        }
        s._changedPaths.add(op.path.replace(/\/speaker$/, '/text'));
        return;
      }
      case 'line.insert': {
        const [arr, idx] = splitIndex(op.path);
        const sib = rows.filter(r => r.lineArray === arr);
        if (!sib.length || !(idx >= 0 && idx <= sib.length)) throw new Error('줄을 넣을 위치가 맞지 않음');
        renumber(rows, arr, idx, +1);
        const row = { path: `${arr}/${idx}/text`, group: sib[0].group, speaker: op.speaker, speakerPath: `${arr}/${idx}/speaker`,
          text: op.text ?? '', lineArray: arr, voiceOff: [], _ins: op._uid };
        const after = idx === 0 ? rows.indexOf(sib[0]) : rows.indexOf(rows.find(r => r.path === `${arr}/${idx - 1}/text`)) + 1;
        rows.splice(after, 0, row);
        s._changedPaths.add(row.path);
        return;
      }
      case 'line.delete': {
        const [arr, idx] = splitIndex(op.path);
        const pre = `${arr}/${idx}/`;
        const gone = rows.filter(r => r.lineArray === arr && r.path.startsWith(pre));
        if (!gone.length) throw new Error('지울 줄이 없음');
        s.rows = rows.filter(r => !gone.includes(r));
        renumber(s.rows, arr, idx + 1, -1);
        return;
      }
      case 'line.voiceOff': {
        const hit = rows.filter(r => r.lineArray && r.path.startsWith(op.path + '/'));
        if (!hit.length) throw new Error('없는 줄 위치');
        hit.forEach(r => { r.voiceOff = [...op.codes]; });
        s._changedPaths.add(op.path + '/text');
        return;
      }
      case 'scene.set': {
        if (op.field.startsWith('slotRoles.')) s.planning.slotRoles[op.field.slice(10)] = op.value;
        else {
          s.planning[op.field] = op.value;
          if (['clock', 'weather', 'timeOfDay'].includes(op.field)) s[op.field] = op.value;
          if (op.field === 'spot' && s.location) s.location = { ...s.location, spot: op.value };
        }
        return;
      }
      case 'art.background': {
        const bg = this.backgrounds().find(b => b.id === op.id);
        if (!bg) throw new Error('없는 배경 ' + op.id);
        s.art.background = { id: bg.id, path: bg.path, labelKo: bg.labelKo, pending: !!bg.pending };
        return;
      }
      case 'art.uploadBackground':
        s.art.background = { id: op.id, path: fileDb.url(op.file), labelKo: op.labelKo, pending: true };
        return;
      case 'art.video':
        s.art.video = op.file ? { file: op.file, mode: op.mode, url: fileDb.url(op.file), pending: true } : null;
        return;
      case 'sound.scene':
        s.audio = { bgm: op.bgm, ambience: op.ambience === 'none' ? null : op.ambience, volume: op.volume };
        return;
      default:
        throw new Error('모르는 변경 ' + op.op);
    }
  }

  backgrounds() {
    const list = (this.site.backgrounds || []).map(b => ({ ...b }));
    for (const op of this.ops) if (op.op === 'art.uploadBackground' && !list.some(b => b.id === op.id)) {
      list.push({ id: op.id, labelKo: op.labelKo, path: fileDb.url(op.file), pending: true });
    }
    return list;
  }

  audioAssets() {
    const list = (this.site.audioAssets || []).map(a => ({ ...a }));
    for (const op of this.ops) if (op.op === 'sound.upload' && !list.some(a => a.id === op.id)) {
      list.push({ id: op.id, labelKo: op.labelKo, path: fileDb.url(op.file), kind: op.kind, pending: true });
    }
    return list;
  }

  casts() {
    return (this.site.casts || []).map(c => {
      const op = [...this.ops].reverse().find(o => o.op === 'art.portrait' && o.castID === c.castID);
      return op ? { ...c, portrait: fileDb.url(op.file) || c.portrait, pending: true } : c;
    });
  }

  changedScenes() {
    const set = new Set();
    for (const op of this.ops) if (op.scene) set.add(op.scene);
    return set;
  }

  countsByPart() {
    const c = {};
    for (const op of this.ops) { const p = this.partOf(op); c[p] = (c[p] || 0) + 1; }
    return c;
  }

  /** collab.changeset.v1 body (local "_" fields stripped). */
  changeset(author, note) {
    const parts = new Set(this.ops.map(o => this.partOf(o)));
    const now = new Date();
    const ts = now.toISOString().replace(/[-:]/g, '').slice(0, 15);
    const hex = [...crypto.getRandomValues(new Uint8Array(3))].map(b => b.toString(16).padStart(2, '0')).join('');
    return {
      schema: 'collab.changeset.v1',
      id: `${ts}-${hex}`,
      part: parts.size === 1 ? [...parts][0] : 'mixed',
      author: author || '',
      note: note || '',
      ops: this.ops.map(o => Object.fromEntries(Object.entries(o).filter(([k]) => !k.startsWith('_')))),
    };
  }
}

// ------------------------------------------------------------------ zip (store-only, CRC32)
const CRC_TABLE = (() => {
  const t = new Uint32Array(256);
  for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; }
  return t;
})();
export function crc32(bytes) {
  let c = 0xFFFFFFFF;
  for (let i = 0; i < bytes.length; i++) c = CRC_TABLE[(c ^ bytes[i]) & 0xFF] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}
/** @param {{name:string, data:Uint8Array}[]} files */
export function makeZip(files, date = new Date()) {
  const enc = new TextEncoder();
  const dosTime = (date.getHours() << 11) | (date.getMinutes() << 5) | (date.getSeconds() >> 1);
  const dosDate = ((date.getFullYear() - 1980) << 9) | ((date.getMonth() + 1) << 5) | date.getDate();
  const chunks = [], central = [];
  let offset = 0;
  for (const f of files) {
    const name = enc.encode(f.name);
    const crc = crc32(f.data), size = f.data.length;
    const h = new DataView(new ArrayBuffer(30));
    h.setUint32(0, 0x04034b50, true); h.setUint16(4, 20, true); h.setUint16(6, 0x0800, true); h.setUint16(8, 0, true);
    h.setUint16(10, dosTime, true); h.setUint16(12, dosDate, true); h.setUint32(14, crc, true);
    h.setUint32(18, size, true); h.setUint32(22, size, true); h.setUint16(26, name.length, true); h.setUint16(28, 0, true);
    chunks.push(new Uint8Array(h.buffer), name, f.data);
    const c = new DataView(new ArrayBuffer(46));
    c.setUint32(0, 0x02014b50, true); c.setUint16(4, 20, true); c.setUint16(6, 20, true); c.setUint16(8, 0x0800, true);
    c.setUint16(10, 0, true); c.setUint16(12, dosTime, true); c.setUint16(14, dosDate, true); c.setUint32(16, crc, true);
    c.setUint32(20, size, true); c.setUint32(24, size, true); c.setUint16(28, name.length, true);
    c.setUint32(42, offset, true);
    central.push(new Uint8Array(c.buffer), name);
    offset += 30 + name.length + size;
  }
  const cdSize = central.reduce((n, a) => n + a.length, 0);
  const e = new DataView(new ArrayBuffer(22));
  e.setUint32(0, 0x06054b50, true); e.setUint16(8, files.length, true); e.setUint16(10, files.length, true);
  e.setUint32(12, cdSize, true); e.setUint32(16, offset, true);
  return new Blob([...chunks, ...central, new Uint8Array(e.buffer)], { type: 'application/zip' });
}

async function blobToBase64(blob) {
  const bytes = new Uint8Array(await blob.arrayBuffer());
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

// ------------------------------------------------------------------ boot
async function loadSite() {
  try {
    const r = await fetch('data/site.json', { cache: 'no-cache' });
    if (r.ok) return { site: await r.json(), dev: false, from: 'data/site.json' };
    if (r.status !== 404) throw new Error(`data/site.json: ${r.status}`);
  } catch (e) {
    if (!(e instanceof TypeError)) console.warn(e);
  }
  const r = await fetch('dev/site.sample.json', { cache: 'no-cache' });
  if (!r.ok) throw new Error('data/site.json도 dev/site.sample.json도 읽지 못했습니다');
  return { site: await r.json(), dev: true, from: 'dev/site.sample.json' };
}

async function main() {
  let loaded;
  try { loaded = await loadSite(); } catch (e) {
    $('#graph').innerHTML = `<p class="empty err">자료를 읽지 못했습니다: ${esc(e.message)}</p>`;
    $('#source').textContent = '자료 없음';
    return;
  }
  const { site, dev, from } = loaded;
  if (site.schema !== 'collab.site.v1') toast(`알 수 없는 자료 형식: ${site.schema}`, 6000);
  const commit = site.builtFrom?.commit;
  $('#source').textContent = dev ? '견본 자료 (dev)' : '자료 ' + (commit ? commit.slice(0, 7) : '');
  $('#source').title = from + (site.builtFrom?.builtAt ? ' · ' + site.builtFrom.builtAt : '');
  if (dev) $('#source').classList.add('warn');
  $('#built').textContent = `기준 ${site.repo ? site.repo.owner + '/' + site.repo.name + ' ' + site.repo.base : ''} ${commit ? commit.slice(0, 7) : ''}`;

  const store = new Store(site);
  // Pending upload blobs live in IndexedDB; load them before restoring ops so previews resolve.
  for (const k of await fileDb.keys()) await fileDb.get(k);
  store.restore();

  // ---------------- voice status per scene (row path -> verdict)
  const voiceRows = new Map();
  const hiddenFamilies = new Set();
  const sceneVoice = id => {
    const m = voiceRows.get(id);
    if (!m || !m.size) return 'none';
    let worst = 'pass';
    for (const v of m.values()) if (VRANK[v] > VRANK[worst]) worst = v;
    return worst;
  };
  let refreshTimer = null;
  const pendingRefresh = new Set();
  const refreshNodes = ids => {
    ids.forEach(i => pendingRefresh.add(i));
    clearTimeout(refreshTimer);
    refreshTimer = setTimeout(() => { graph.refresh([...pendingRefresh, ...ancestorsOf([...pendingRefresh])]); pendingRefresh.clear(); }, 120);
  };

  const voice = new VoiceService({
    pyBase: 'py/',
    devSources: dev ? { py: '../../db/tools/voice/', profiles: '../../db/voice/profiles/' } : null,
    onState: (state, msg) => { panel.voiceState(state, msg); updateCheckAllBtn(); },
  });

  const nodesById = new Map((site.graph?.nodes || []).map(n => [n.id, n]));
  const ancestorsOf = ids => {
    const out = new Set();
    for (const id of ids) { let p = nodesById.get(id)?.parent; while (p) { out.add(p); p = nodesById.get(p)?.parent; } }
    return [...out];
  };
  const descScenes = id => {
    const out = [];
    const walk = x => { for (const n of site.graph.nodes) if (n.parent === x) { if (site.scenes[n.id]) out.push(n.id); walk(n.id); } };
    walk(id);
    return out;
  };

  const graph = new GraphView($('#graph'), {
    onPick: id => { panel.open(id); graph.select(id); },
    badge: id => {
      const n = nodesById.get(id);
      const changed = store.changedScenes();
      if (site.scenes[id]) {
        const s = store.scene(id);
        return { thumb: s.art?.background?.path || n.data?.background || null, lines: s.rows.length, voice: sceneVoice(id), changed: changed.has(id) };
      }
      if (!n) return null;
      const scenes = descScenes(id);
      const anyChanged = scenes.some(x => changed.has(x));
      if (n.kind === 'event') {
        const extra = scenes.length ? `장면 ${scenes.length}개 · 대사 ${scenes.reduce((a, x) => a + store.scene(x).rows.length, 0)}줄` : (n.data?.type || '');
        return { changed: anyChanged, extra };
      }
      if (n.kind === 'day') { const ev = site.graph.nodes.filter(x => x.parent === id).length; return { changed: anyChanged, extra: `사건 ${ev}개` }; }
      return anyChanged ? { changed: true } : null;
    },
  });

  const panel = new Panel($('#panelBody'), {
    site, store, voice, graph, buildRequest, hiddenFamilies, dev,
    onVoice: (sceneID, path, verdict) => {
      if (!voiceRows.has(sceneID)) voiceRows.set(sceneID, new Map());
      const m = voiceRows.get(sceneID);
      if (verdict == null) m.delete(path); else m.set(path, verdict);
      refreshNodes([sceneID]);
    },
    // Open the panel first so the graph centres the node in the narrowed canvas.
    focusNode: id => { panel.open(id); graph.select(id); requestAnimationFrame(() => graph.focus(id)); },
    toast,
    onClose: () => { $('#panel').hidden = true; graph.select(null); },
    onOpen: () => { $('#panel').hidden = false; },
  });

  graph.setData(site.graph || { nodes: [], edges: [] });
  requestAnimationFrame(() => graph.fit());

  // ---------------- store -> UI
  store.subscribe(info => {
    if (info.op?.scene) refreshNodes([info.op.scene]);
    else refreshNodes([...Object.keys(site.scenes)]);
    renderSaveBar();
    if (!info.fromPanel) panel.refresh();
    else panel.softRefresh();
  });

  // ---------------- toolbar
  $('#fit').onclick = () => graph.fit();
  $('#zin').onclick = () => graph.zoom(1.25);
  $('#zout').onclick = () => graph.zoom(0.8);
  $('#collapseAll').onclick = () => graph.setCollapsedKinds('event', true);
  $('#expandAll').onclick = () => graph.setCollapsedKinds('event', false);

  // search
  let matches = [], mi = -1, lastQ = '';
  const computeMatches = q => {
    q = q.trim().toLowerCase();
    if (!q) return [];
    const out = [];
    for (const n of site.graph.nodes) {
      if ([n.id, n.title, n.sub].some(v => v && String(v).toLowerCase().includes(q))) out.push({ id: n.id });
      else if (site.scenes[n.id]) {
        const row = store.scene(n.id).rows.find(r => r.text.toLowerCase().includes(q));
        if (row) out.push({ id: n.id, row: row.path });
      }
    }
    return out;
  };
  const showHits = () => { $('#qhits').textContent = matches.length ? `${mi + 1}/${matches.length}` : (lastQ ? '0' : ''); };
  $('#q').addEventListener('input', e => { lastQ = e.target.value; matches = computeMatches(lastQ); mi = -1; showHits(); });
  $('#q').addEventListener('keydown', e => {
    if (e.key === 'Escape') { e.target.value = ''; lastQ = ''; matches = []; showHits(); return; }
    if (e.key !== 'Enter' || !matches.length) return;
    e.preventDefault();
    mi = (mi + (e.shiftKey ? -1 : 1) + matches.length) % matches.length;
    const m = matches[mi];
    panel.open(m.id, m.row ? { tab: '대사', row: m.row } : undefined);
    graph.select(m.id);
    requestAnimationFrame(() => graph.focus(m.id));
    showHits();
  });
  addEventListener('keydown', e => {
    if ((e.metaKey || e.ctrlKey) && e.key === 'f') { e.preventDefault(); $('#q').focus(); $('#q').select(); }
  });

  // check all scenes
  let checkingAll = false;
  const updateCheckAllBtn = () => {
    const b = $('#checkAll');
    b.disabled = checkingAll || voice.state === 'loading';
    if (voice.state === 'failed') b.title = '말투 검사기를 불러오지 못했습니다';
  };
  $('#checkAll').onclick = async () => {
    checkingAll = true; updateCheckAllBtn();
    const ids = Object.keys(site.scenes);
    let done = 0, total = 0;
    try {
      await voice.ensure();
      for (const id of ids) {
        const s = store.scene(id);
        for (const row of s.rows) {
          const req = buildRequest(site, s, row);
          if (!req) continue;
          total++;
          const res = await voice.check(req);
          panel.ctx.onVoice(id, row.path, res.verdict);
          if (++done % 10 === 0) $('#checkAll').textContent = `검사 중 ${done}줄…`;
        }
      }
      toast(`말투 검사 끝: ${total}줄`);
    } catch (e) {
      toast('말투 검사기를 불러오지 못했습니다: ' + (e.message || e), 6000);
    } finally {
      checkingAll = false; $('#checkAll').textContent = '전체 말투 검사'; updateCheckAllBtn();
    }
  };

  // rule families (view only)
  const renderRules = () => {
    const fam = new Map();
    for (const r of site.voiceRules || []) { if (!fam.has(r.family)) fam.set(r.family, []); fam.get(r.family).push(r); }
    $('#rules').innerHTML = `<h3>공통 말투 규칙</h3>
      <p class="note">여기서 끄면 <b>화면에서만</b> 그 묶음의 지적을 숨깁니다. 저장되지 않고, 검사 결과와 서버 검사는 그대로입니다.
      한 줄에서 규칙을 실제로 끄려면 대사 탭의 「이 줄에서 끄기」를 쓰세요(그건 변경으로 저장됩니다).</p>
      ${[...fam].map(([f, rules]) => `<label class="fam"><input type="checkbox" data-fam="${esc(f)}" ${hiddenFamilies.has(f) ? '' : 'checked'}>
        <span>${esc(f)}</span><small title="${esc(rules.map(r => r.code + ' ' + r.labelKo).join('\n'))}">${rules.length}개 규칙</small></label>`).join('')}
      <div class="inline" style="margin-top:8px"><button class="btn small" id="rulesClose" type="button">닫기</button></div>`;
    $('#rules').querySelectorAll('[data-fam]').forEach(cb => cb.onchange = () => {
      if (cb.checked) hiddenFamilies.delete(cb.dataset.fam); else hiddenFamilies.add(cb.dataset.fam);
      panel.refresh();
    });
    $('#rulesClose').onclick = () => toggleRules(false);
  };
  const toggleRules = on => {
    on = on ?? $('#rules').hidden;
    if (on) renderRules();
    $('#rules').hidden = !on;
    $('#rulesBtn').setAttribute('aria-expanded', String(on));
    $('#rulesBtn').classList.toggle('on', on);
  };
  $('#rulesBtn').onclick = () => toggleRules();

  // panel resize
  const grip = $('#grip');
  const setW = w => { document.documentElement.style.setProperty('--panel-w', Math.round(w) + 'px'); };
  setW(lsGet(PANEL_W_KEY, 520));
  grip.addEventListener('pointerdown', e => {
    grip.setPointerCapture(e.pointerId); grip.classList.add('on');
    const startX = e.clientX, startW = $('#panel').getBoundingClientRect().width;
    const move = ev => setW(Math.max(340, Math.min(innerWidth * 0.8, startW + (startX - ev.clientX))));
    const up = () => { grip.classList.remove('on'); grip.removeEventListener('pointermove', move); grip.removeEventListener('pointerup', up); lsSet(PANEL_W_KEY, $('#panel').getBoundingClientRect().width); };
    grip.addEventListener('pointermove', move); grip.addEventListener('pointerup', up);
  });

  // ---------------- save bar
  $('#author').value = lsGet(AUTHOR_KEY, '') || '';
  $('#author').addEventListener('input', e => lsSet(AUTHOR_KEY, e.target.value));
  const status = (html, cls) => { $('#status').innerHTML = html; $('#status').className = 'status ' + (cls || ''); };

  function describe(op) {
    const sc = op.scene ? `<span class="mono">${esc(op.scene)}</span> ` : '';
    const short = t => esc(String(t ?? '').length > 60 ? String(t).slice(0, 60) + '…' : String(t ?? ''));
    switch (op.op) {
      case 'line.set': return op.path.endsWith('/speaker') ? `${sc}화자 → ${esc(op.value)} <span class="mono">${esc(op.path)}</span>` : `${sc}대사 고침 「${short(op.value)}」`;
      case 'line.insert': return `${sc}줄 추가 (${esc(op.speaker)}) 「${short(op.text)}」`;
      case 'line.delete': return `${sc}줄 삭제 <span class="mono">${esc(op.path)}</span>`;
      case 'line.voiceOff': return `${sc}이 줄에서 끈 규칙: ${esc(op.codes.join(', ') || '없음')}`;
      case 'scene.set': return `${sc}기획 ${esc(op.field)} → 「${short(op.value)}」`;
      case 'art.background': return `${sc}배경 → ${esc(op.id)}`;
      case 'art.uploadBackground': return `${sc}새 배경 올림 ${esc(op.id)}`;
      case 'art.video': return `${sc}${op.file ? '영상 ' + esc(op.mode) : '영상 빼기'}`;
      case 'art.portrait': return `초상 바꾸기 ${esc(op.castID)}`;
      case 'sound.scene': return `${sc}소리: 배경음 ${esc(op.bgm)} · 환경음 ${esc(op.ambience)} · 음량 ${op.volume}`;
      case 'sound.upload': return `새 소리 올림 ${esc(op.id)} (${esc(op.kind)})`;
      default: return esc(op.op);
    }
  }

  function renderSaveBar() {
    const n = store.ops.length;
    $('#opsBtn').textContent = `변경 ${n}개`;
    $('#send').disabled = !n;
    const c = store.countsByPart();
    $('#counts').innerHTML = Object.entries(c).map(([p, k]) => `<span class="pill">${esc(PART_KO[p] || p)} ${k}</span>`).join('');
    const bad = new Set(store.badOps());
    $('#oplist').innerHTML = n ? `<div class="inline" style="justify-content:space-between"><b>보내지 않은 변경</b>
        <button class="btn small" id="clearAll" type="button">모두 취소</button></div>` + store.ops.map(o => `
      <div class="op"><span class="pill">${esc(PART_KO[store.partOf(o)] || '')}</span>
        <span class="what">${describe(o)}${bad.has(o._uid) ? `<br><span class="bad">적용 안 됨: ${esc(o._bad || '')}</span>` : ''}</span>
        ${o.scene ? `<button class="btn small" data-go="${esc(o.scene)}" type="button">보기</button>` : ''}
        <button class="btn small" data-undo="${esc(o._uid)}" type="button">되돌리기</button></div>`).join('')
      : '<p class="muted" style="margin:0">보내지 않은 변경이 없습니다.</p>';
    $('#oplist').querySelectorAll('[data-undo]').forEach(b => b.onclick = () => store.undo(b.dataset.undo));
    $('#oplist').querySelectorAll('[data-go]').forEach(b => b.onclick = () => panel.ctx.focusNode(b.dataset.go));
    const ca = $('#clearAll');
    if (ca) ca.onclick = () => { if (confirm(`보내지 않은 변경 ${n}개를 모두 취소할까요?`)) store.clear(); };
  }
  $('#opsBtn').onclick = () => {
    const on = $('#oplist').hidden;
    $('#oplist').hidden = !on;
    $('#opsBtn').setAttribute('aria-expanded', String(on));
  };

  let lastBundle = null;
  async function bundle() {
    const cs = store.changeset($('#author').value.trim(), $('#note').value.trim());
    const files = {};
    const missing = [];
    for (const op of store.ops) {
      if (!op.file) continue;
      const blob = await fileDb.get(op.file);
      if (!blob) { missing.push(op.file); continue; }
      files[op.file] = blob;
    }
    return { cs, files, missing };
  }

  $('#send').onclick = async () => {
    if (store.badOps().length) { status('적용되지 않는 변경이 있습니다. 변경 목록에서 빨간 줄을 되돌린 뒤 보내 주세요.', 'err'); $('#oplist').hidden = false; return; }
    if (!$('#author').value.trim()) { status('이름(작업자)을 적어 주세요. 계정은 없고, PR에 이 이름이 남습니다.', 'err'); $('#author').focus(); return; }
    $('#send').disabled = true;
    status('보내는 중…');
    let b;
    try {
      b = await bundle();
      if (b.missing.length) { status(`올린 파일을 찾지 못했습니다(새로고침으로 사라졌을 수 있음): ${esc(b.missing.join(', '))}. 그 변경을 되돌리고 다시 올려 주세요.`, 'err'); return; }
      lastBundle = b;
      const files64 = {};
      let total = 0;
      for (const [k, blob] of Object.entries(b.files)) { files64[k] = await blobToBase64(blob); total += files64[k].length; }
      const body = JSON.stringify({ changeset: b.cs, files: files64 });
      total = body.length;
      if (total > MAX_TOTAL) { status(`보낼 크기가 ${(total / 1e6).toFixed(1)}MB로 45MB를 넘습니다. 큰 파일을 나눠 보내거나 변경 묶음을 내려받아 주세요.`, 'err'); $('#zipBtn').hidden = false; return; }
      let res, data = null;
      try {
        res = await fetch('/api/propose', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body });
        data = await res.json().catch(() => null);
      } catch {
        status('저장 서버에 닿지 못했습니다. 「변경 묶음 내려받기」로 파일을 받아 관리자에게 전해 주세요.', 'err');
        $('#zipBtn').hidden = false; return;
      }
      if (data && data.ok) {
        status(`제안을 보냈습니다. <a href="${esc(data.prUrl)}" target="_blank" rel="noopener">PR 열기</a> · 브랜치 <span class="mono">${esc(data.branch || '')}</span>. Founder가 병합하면 게임에 들어갑니다.`);
        store.clear();
        $('#zipBtn').hidden = true;
        return;
      }
      if (!data) { status(`저장 서버가 없습니다(${res.status}). 「변경 묶음 내려받기」로 파일을 받아 관리자에게 전해 주세요.`, 'err'); $('#zipBtn').hidden = false; return; }
      const msg = esc(data.message || data.code || '알 수 없는 오류');
      if (data.code === 'NO_TOKEN') { status(`서버에 GitHub 토큰이 없어 PR을 만들 수 없습니다. ${msg} 「변경 묶음 내려받기」로 받아 관리자에게 전해 주세요.`, 'err'); $('#zipBtn').hidden = false; }
      else if (data.code === 'TOO_LARGE') { status('너무 큽니다: ' + msg, 'err'); $('#zipBtn').hidden = false; }
      else if (data.code === 'BAD_CHANGESET') status('검사에서 막혔습니다: ' + msg, 'err');
      else { status('GitHub에 올리지 못했습니다: ' + msg, 'err'); $('#zipBtn').hidden = false; }
    } catch (e) {
      status('보내지 못했습니다: ' + esc(e.message || e), 'err');
      $('#zipBtn').hidden = false;
    } finally {
      $('#send').disabled = !store.ops.length;
    }
  };

  $('#zipBtn').onclick = async () => {
    const b = store.ops.length ? await bundle() : lastBundle;
    if (!b) return;
    const enc = new TextEncoder();
    const entries = [{ name: 'changeset.json', data: enc.encode(JSON.stringify(b.cs, null, 2) + '\n') }];
    for (const [k, blob] of Object.entries(b.files)) entries.push({ name: k, data: new Uint8Array(await blob.arrayBuffer()) });
    const zip = makeZip(entries);
    const a = document.createElement('a');
    a.href = URL.createObjectURL(zip);
    a.download = `miyeonsi-changeset-${b.cs.id}.zip`;
    document.body.append(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    status(`변경 묶음을 내려받았습니다 (<span class="mono">${esc(a.download)}</span>). 관리자는 압축을 풀고 <span class="mono">python3 -m db.tools.collab apply-changeset --dir &lt;폴더&gt;</span>로 적용합니다. 화면의 변경은 그대로 남아 있습니다.`);
  };

  renderSaveBar();
  if (dev) status('견본 자료로 열었습니다(dev/site.sample.json). 실제 사이트에서는 data/site.json을 읽습니다.');
}

main();
