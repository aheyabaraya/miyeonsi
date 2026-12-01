// Node graph view (Founder 2026-12-01, restoring the v1 graph of ADR-0003): months as columns, days and events
// inside, scene-fill events expanded into scenes -> choices -> options. Pure SVG drawn from site.json `nodeMap`
// (titles and links only). Ported from tools/collab-web/graph.js (commit 14e0605). The view owns layout, pan/zoom,
// selection and collapse state; badges and what a click opens come from app.js.

const NS = 'http://www.w3.org/2000/svg';
const NW = 236;                 // node width
const HEAD = 26;                // title bar height
const H = { month: 46, day: 50, event: 62, scene: 104, ending: 50, choice: 50, option: 50 };
const INDENT = 26, GAPY = 12, GAPX = 36, COLGAP = 90, PAD = 60;
export const KIND_LABEL = { month: '달', day: '날짜', event: '사건', scene: '장면', choice: '선택', option: '선택지', ending: '엔딩' };
const EDGE_LABEL = { flow: '흐름', next: '다음', opens: '열림', contains: '포함' };
const COLLAPSE_KEY = 'miyeonsi.collab.graph.collapsed.v1';

export function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

const measureCtx = document.createElement('canvas').getContext('2d');
const FONT = '"Noto Sans KR", "Apple SD Gothic Neo", system-ui, sans-serif';
const FONT_T = '600 13px ' + FONT;
const FONT_S = '11.5px ' + FONT;
function fit(text, max, font) {
  text = String(text ?? '').replace(/\s+/g, ' ');
  measureCtx.font = font;
  if (measureCtx.measureText(text).width <= max) return text;
  let lo = 0, hi = text.length;
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (measureCtx.measureText(text.slice(0, mid) + '…').width <= max) lo = mid; else hi = mid - 1;
  }
  return text.slice(0, lo) + '…';
}

function cssVar(el, name) { return getComputedStyle(el).getPropertyValue(name).trim(); }

export class GraphView {
  /**
   * @param {HTMLElement} host
   * @param {{onPick:(id:string)=>void, badge:(id:string)=>object|null}} opts
   */
  constructor(host, opts) {
    this.host = host;
    this.opts = opts;
    this.st = { k: 1, x: 0, y: 0 };
    this.nodes = new Map();
    this.kids = new Map();
    this.edges = [];
    this.pos = new Map();
    this.sel = null;
    this.collapsed = new Set();
    try { this.collapsed = new Set(JSON.parse(localStorage.getItem(COLLAPSE_KEY) || '[]')); } catch { /* storage blocked */ }
    host.innerHTML = `<svg aria-hidden="true"><g class="vp"><g class="el"></g><g class="ll"></g><g class="nl"></g></g></svg>
      <div class="legend"></div><canvas class="mini" width="440" height="300" aria-label="미니맵"></canvas><div class="zoomlbl"></div>`;
    this.vp = host.querySelector('.vp');
    this.el = host.querySelector('.el');
    this.ll = host.querySelector('.ll');
    this.nl = host.querySelector('.nl');
    this.mini = host.querySelector('.mini');
    this.zoomLbl = host.querySelector('.zoomlbl');
    this._legend();
    this._wire();
    // Place the first view once the host has a real size (the first layout pass can report 0 height).
    new ResizeObserver(() => { if (!this._fitted) this.home(); else this._apply(); }).observe(host);
  }

  _legend() {
    const kinds = ['month', 'day', 'event', 'scene', 'choice', 'option', 'ending']
      .map(k => `<span><i style="background:var(--k-${k})"></i>${KIND_LABEL[k]}</span>`).join('');
    const edges = ['flow', 'next', 'opens'].map(k => `<span><b style="border-color:var(--e-${k});${k === 'flow' ? '' : 'border-top-style:dashed'}"></b>${EDGE_LABEL[k]}</span>`).join('');
    this.host.querySelector('.legend').innerHTML = kinds + edges;
  }

  setData(map) {
    this.nodes.clear(); this.kids.clear();
    for (const n of map.nodes || []) this.nodes.set(n.id, n);
    for (const n of map.nodes || []) {
      const p = n.parent && this.nodes.has(n.parent) ? n.parent : null;
      if (!this.kids.has(p)) this.kids.set(p, []);
      this.kids.get(p).push(n.id);
    }
    this.edges = (map.edges || []).filter(e => this.nodes.has(e.from) && this.nodes.has(e.to));
    this.layout();
    this.render();
  }

  hasKids(id) { return (this.kids.get(id) || []).length > 0; }

  toggle(id, force) {
    const on = force ?? !this.collapsed.has(id);
    if (on) this.collapsed.add(id); else this.collapsed.delete(id);
    this._saveCollapse();
    this.layout(); this.render();
  }

  setCollapsedKinds(kind, on) {
    if (on) { for (const [id, n] of this.nodes) if (n.kind === kind && this.hasKids(id)) this.collapsed.add(id); }
    else this.collapsed.clear();
    this._saveCollapse();
    this.layout(); this.render(); this.fit();
  }

  _saveCollapse() {
    try { localStorage.setItem(COLLAPSE_KEY, JSON.stringify([...this.collapsed])); } catch { /* ignore */ }
  }

  // ---------------------------------------------------------------- layout
  _height(n) { return H[n.kind] || 50; }

  _block(id) {
    const n = this.nodes.get(id);
    const h0 = this._height(n);
    const kids = this.collapsed.has(id) ? [] : (this.kids.get(id) || []);
    const row = n.kind === 'event';      // an event lays its scenes out side by side
    const b = { id, w: NW, h: h0, kids: [], row };
    if (!kids.length) return b;
    const blocks = kids.map(k => this._block(k));
    if (row) {
      let x = INDENT; let mh = 0;
      for (const kb of blocks) { kb.dx = x; kb.dy = h0 + GAPY + 8; x += kb.w + GAPX; mh = Math.max(mh, kb.h); }
      b.w = Math.max(NW, x - GAPX); b.h = h0 + GAPY + 8 + mh;
    } else {
      let y = h0 + GAPY; let mw = NW;
      for (const kb of blocks) { kb.dx = INDENT; kb.dy = y; y += kb.h + GAPY; mw = Math.max(mw, INDENT + kb.w); }
      b.w = mw; b.h = y - GAPY;
    }
    b.kids = blocks;
    return b;
  }

  _place(b, x, y) {
    this.pos.set(b.id, { x, y, w: NW, h: this._height(this.nodes.get(b.id)), row: b.row });
    for (const kb of b.kids) this._place(kb, x + kb.dx, y + kb.dy);
  }

  layout() {
    this.pos.clear();
    const roots = this.kids.get(null) || [];
    const months = roots.filter(id => this.nodes.get(id).kind === 'month');
    const other = roots.filter(id => this.nodes.get(id).kind !== 'month');
    let x = PAD;
    for (const id of months) { const b = this._block(id); this._place(b, x, PAD); x += b.w + COLGAP; }
    let y = PAD;                          // endings and other unplaced nodes: one last column
    for (const id of other) { const b = this._block(id); this._place(b, x, y); y += b.h + GAPY * 2; }
    let w = 0, h = 0;
    for (const p of this.pos.values()) { w = Math.max(w, p.x + p.w); h = Math.max(h, p.y + p.h); }
    this.size = { w: w + PAD, h: h + PAD };
  }

  /** Nearest visible ancestor (itself when visible). */
  visibleOf(id) {
    let cur = id;
    while (cur && !this.pos.has(cur)) cur = this.nodes.get(cur)?.parent;
    return cur || null;
  }

  // ---------------------------------------------------------------- render
  render() {
    const edgeHtml = [], labelHtml = [];
    const seen = new Set();
    // contains edges come from the parent field
    for (const [id, p] of this.pos) {
      const parent = this.nodes.get(id).parent;
      const pp = parent && this.pos.get(parent);
      if (!pp) continue;
      const x0 = pp.x + 12, y0 = pp.y + pp.h;
      const d = pp.row ? `M${x0} ${y0} V${p.y - 8} H${p.x + 12} V${p.y}` : `M${x0} ${y0} V${p.y + p.h / 2} H${p.x}`;
      edgeHtml.push(`<path class="edge contains" d="${d}"/>`);
    }
    for (const e of this.edges) {
      const a = this.visibleOf(e.from), b = this.visibleOf(e.to);
      if (!a || !b || a === b) continue;
      const key = a + '>' + b + '>' + e.kind;
      if (seen.has(key)) continue;
      seen.add(key);
      const pa = this.pos.get(a), pb = this.pos.get(b);
      const x1 = pa.x + pa.w, y1 = pa.y + HEAD / 2, x2 = pb.x, y2 = pb.y + HEAD / 2;
      const dx = Math.max(50, Math.abs(x2 - x1) * 0.5);
      const d = x2 >= x1 - 10
        ? `M${x1} ${y1} C${x1 + dx} ${y1},${x2 - dx} ${y2},${x2} ${y2}`
        : `M${x1} ${y1} C${x1 + 80} ${y1},${x1 + 80} ${y2 - 60},${(x1 + x2) / 2} ${y2 - 60} S${x2 - 80} ${y2},${x2} ${y2}`;
      const dim = (a !== e.from || b !== e.to) ? ' dim' : '';
      edgeHtml.push(`<path class="edge ${esc(e.kind)}${dim}" d="${d}"><title>${esc(EDGE_LABEL[e.kind] || e.kind)}${e.label ? ': ' + esc(e.label) : ''}</title></path>`);
      if (e.label && !dim) labelHtml.push(`<text class="elabel" x="${(x1 + x2) / 2}" y="${(y1 + y2) / 2 - 8}" text-anchor="middle">${esc(fit(e.label, 160, FONT_S))}</text>`);
    }
    this.el.innerHTML = edgeHtml.join('');
    this.ll.innerHTML = labelHtml.join('');
    const parts = [];
    for (const id of this.pos.keys()) parts.push(this._nodeHtml(id));
    this.nl.innerHTML = parts.join('');
    this._apply();
  }

  _nodeHtml(id) {
    const n = this.nodes.get(id), p = this.pos.get(id);
    const color = `var(--k-${n.kind in H ? n.kind : 'day'})`;
    const badge = this.opts.badge ? this.opts.badge(id) : null;
    const cls = ['node', 'k-' + n.kind];
    if (n.chapter) cls.push('opens');
    if (this.sel === id) cls.push('sel');
    const canTog = this.hasKids(id) && n.kind !== 'month';
    const titleMax = NW - 20 - (canTog ? 26 : 0) - (badge && badge.changed ? 50 : 0);
    let s = `<g class="${cls.join(' ')}" data-id="${esc(id)}" transform="translate(${p.x},${p.y})">`;
    s += `<rect class="body" width="${p.w}" height="${p.h}" rx="8"/>`;
    s += `<path class="head" fill="${color}" d="M0 8 a8 8 0 0 1 8 -8 H${p.w - 8} a8 8 0 0 1 8 8 V${HEAD} H0 Z"/>`;
    s += `<text class="t" x="10" y="${HEAD / 2 + 1}">${esc(fit(n.title || id, titleMax, FONT_T))}</text>`;
    s += `<title>${esc(n.title || id)}${n.sub ? '\n' + esc(n.sub) : ''}${n.chapter ? '\n눌러서 편집기에서 열기' : ''}</title>`;
    const subW = n.kind === 'scene' && badge && badge.thumb ? NW - 116 : NW - 20;
    s += `<text class="s" x="10" y="${HEAD + 13}">${esc(fit(n.sub || KIND_LABEL[n.kind] || n.kind, subW, FONT_S))}</text>`;
    s += `<circle class="port" cx="0" cy="${HEAD / 2}" r="4.5" fill="${color}"/><circle class="port" cx="${p.w}" cy="${HEAD / 2}" r="4.5" fill="${color}"/>`;
    if (canTog) {
      const c = this.collapsed.has(id);
      s += `<g class="togg" data-tog="${esc(id)}"><rect class="togbg" x="${p.w - 26}" y="3" width="20" height="20" rx="5"/><text class="tog" x="${p.w - 16}" y="${HEAD / 2 + 1}" text-anchor="middle">${c ? '▸' : '▾'}</text><title>${c ? '펼치기' : '접기'}</title></g>`;
      if (c) s += `<text class="s" x="${p.w - 10}" y="${HEAD + 13}" text-anchor="end">+${this._count(id)}</text>`;
    }
    if (badge) s += this._badgeHtml(n, p, badge, canTog);
    s += '</g>';
    return s;
  }

  _count(id) {
    let c = 0;
    for (const k of this.kids.get(id) || []) c += 1 + this._count(k);
    return c;
  }

  _badgeHtml(n, p, b, canTog) {
    let s = '';
    if (b.changed) {
      const x = p.w - (canTog ? 30 : 6) - 44;
      s += `<rect class="chg" x="${x}" y="5" width="44" height="16" rx="8"/><text class="chgt" x="${x + 22}" y="${13.5}" text-anchor="middle">변경됨</text>`;
    }
    if (n.kind === 'scene') {
      if (b.thumb) s += `<image href="${esc(b.thumb)}" x="${p.w - 104}" y="${HEAD + 6}" width="96" height="54" preserveAspectRatio="xMidYMid slice" style="clip-path:inset(0 round 5px)"/>`;
      if (b.extra) s += `<text class="b" x="10" y="${p.h - 14}">${esc(fit(b.extra, NW - 120, FONT_S))}</text>`;
    } else if (b.extra) {
      s += `<text class="b" x="10" y="${p.h - 12}">${esc(fit(b.extra, NW - 20, FONT_S))}</text>`;
    }
    return s;
  }

  /** Re-render nodes whose badges changed (all visible nodes when no ids). */
  refresh(ids) {
    for (const id of ids || [...this.pos.keys()]) {
      if (!this.pos.has(id)) continue;
      const g = this.nl.querySelector(`g.node[data-id="${CSS.escape(id)}"]`);
      if (!g) continue;
      const tmp = document.createElementNS(NS, 'g');
      tmp.innerHTML = this._nodeHtml(id);
      g.replaceWith(tmp.firstElementChild);
    }
  }

  select(id) {
    this.sel = id;
    this.nl.querySelectorAll('g.node.sel').forEach(g => g.classList.remove('sel'));
    if (id) this.nl.querySelector(`g.node[data-id="${CSS.escape(id)}"]`)?.classList.add('sel');
  }

  // ---------------------------------------------------------------- view transform
  _apply() {
    const { k, x, y } = this.st;
    this.vp.setAttribute('transform', `translate(${x},${y}) scale(${k})`);
    const g = 22 * k;
    this.host.style.backgroundSize = `${g}px ${g}px`;
    this.host.style.backgroundPosition = `${x}px ${y}px`;
    this.zoomLbl.textContent = Math.round(k * 100) + '%';
    this._drawMini();
  }

  fit() {
    const r = this.host.getBoundingClientRect();
    if (!this.size || r.width < 50 || r.height < 50) return;
    this._fitted = true;
    const k = Math.min(r.width / this.size.w, r.height / this.size.h, 1.2);
    this.st.k = Math.max(0.05, k);
    this.st.x = (r.width - this.size.w * this.st.k) / 2;
    this.st.y = (r.height - this.size.h * this.st.k) / 2;
    this._apply();
  }

  /** First view: the start of the year at a readable size (the whole year is very wide; `fit` shows all of it). */
  home() {
    const r = this.host.getBoundingClientRect();
    if (!this.size || r.width < 50 || r.height < 50) return;
    const k = Math.min(r.width / this.size.w, r.height / this.size.h, 1.2);
    if (k >= 0.45) { this.fit(); return; }
    this._fitted = true;
    this.st.k = Math.min(1, Math.max(0.45, r.height / this.size.h));
    this.st.x = 0;
    this.st.y = Math.max(0, (r.height - this.size.h * this.st.k) / 2);
    this._apply();
  }

  zoom(f, cx, cy) {
    const r = this.host.getBoundingClientRect();
    cx = cx ?? r.width / 2; cy = cy ?? r.height / 2;
    const nk = Math.max(0.05, Math.min(3, this.st.k * f));
    this.st.x = cx - (cx - this.st.x) * nk / this.st.k;
    this.st.y = cy - (cy - this.st.y) * nk / this.st.k;
    this.st.k = nk;
    this._apply();
  }

  /** Expand ancestors, centre the node and flash it. */
  focus(id, { flash = true } = {}) {
    let cur = this.nodes.get(id)?.parent, changed = false;
    while (cur) { if (this.collapsed.delete(cur)) changed = true; cur = this.nodes.get(cur)?.parent; }
    if (changed) { this._saveCollapse(); this.layout(); this.render(); }
    const p = this.pos.get(id);
    if (!p) return;
    const r = this.host.getBoundingClientRect();
    this.st.k = Math.max(this.st.k, 0.85);
    this.st.x = r.width / 2 - (p.x + p.w / 2) * this.st.k;
    this.st.y = r.height / 2 - (p.y + p.h / 2) * this.st.k;
    this._apply();
    if (flash) {
      const g = this.nl.querySelector(`g.node[data-id="${CSS.escape(id)}"]`);
      if (g) { g.classList.remove('hit'); void g.getBBox(); g.classList.add('hit'); setTimeout(() => g.classList.remove('hit'), 2600); }
    }
  }

  // ---------------------------------------------------------------- minimap
  _drawMini() {
    const c = this.mini, ctx = c.getContext('2d');
    if (!this.size || c.offsetParent === null) return;
    const W = c.width, Hh = c.height;
    ctx.clearRect(0, 0, W, Hh);
    const s = Math.min(W / this.size.w, Hh / this.size.h);
    this._mini = { s, ox: (W - this.size.w * s) / 2, oy: (Hh - this.size.h * s) / 2 };
    const { ox, oy } = this._mini;
    const colors = {};
    for (const k of Object.keys(H)) colors[k] = cssVar(this.host, '--k-' + k) || '#888';
    for (const [id, p] of this.pos) {
      ctx.fillStyle = colors[this.nodes.get(id).kind] || '#888';
      ctx.fillRect(ox + p.x * s, oy + p.y * s, Math.max(1.5, p.w * s), Math.max(1.5, p.h * s));
    }
    const r = this.host.getBoundingClientRect();
    const { k, x, y } = this.st;
    ctx.strokeStyle = '#ffd166'; ctx.lineWidth = 2;
    ctx.strokeRect(ox + (-x / k) * s, oy + (-y / k) * s, (r.width / k) * s, (r.height / k) * s);
  }

  _miniJump(e) {
    if (!this._mini) return;
    const rc = this.mini.getBoundingClientRect();
    const sx = (e.clientX - rc.left) * (this.mini.width / rc.width), sy = (e.clientY - rc.top) * (this.mini.height / rc.height);
    const wx = (sx - this._mini.ox) / this._mini.s, wy = (sy - this._mini.oy) / this._mini.s;
    const r = this.host.getBoundingClientRect();
    this.st.x = r.width / 2 - wx * this.st.k;
    this.st.y = r.height / 2 - wy * this.st.k;
    this._apply();
  }

  // ---------------------------------------------------------------- input
  _wire() {
    const host = this.host;
    let drag = null, space = false;
    const pointers = new Map();
    let pinch = null;
    const local = e => { const r = host.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };

    addEventListener('keydown', e => { if (e.code === 'Space' && host.matches(':hover') && !/INPUT|TEXTAREA|SELECT|BUTTON/.test(document.activeElement?.tagName || '')) { space = true; host.style.cursor = 'grab'; e.preventDefault(); } });
    addEventListener('keyup', e => { if (e.code === 'Space') { space = false; host.style.cursor = ''; } });

    this.mini.addEventListener('pointerdown', e => {
      e.stopPropagation();
      this.mini.setPointerCapture(e.pointerId);
      this._miniJump(e);
      const move = ev => this._miniJump(ev);
      const up = () => { this.mini.removeEventListener('pointermove', move); this.mini.removeEventListener('pointerup', up); };
      this.mini.addEventListener('pointermove', move);
      this.mini.addEventListener('pointerup', up);
    });

    host.addEventListener('pointerdown', e => {
      if (e.button !== 0 && e.pointerType === 'mouse') return;
      pointers.set(e.pointerId, local(e));
      if (pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        pinch = { d: Math.hypot(a[0] - b[0], a[1] - b[1]), k: this.st.k };
        drag = null;
        return;
      }
      const [x, y] = local(e);
      const nodeEl = space ? null : e.target.closest('g.node');
      const tog = space ? null : e.target.closest('[data-tog]');
      drag = { x, y, ox: this.st.x, oy: this.st.y, moved: false, node: nodeEl?.dataset.id, tog: tog?.dataset.tog };
      host.setPointerCapture(e.pointerId);
    });
    host.addEventListener('pointermove', e => {
      if (!pointers.has(e.pointerId)) return;
      pointers.set(e.pointerId, local(e));
      if (pinch && pointers.size === 2) {
        const [a, b] = [...pointers.values()];
        const d = Math.hypot(a[0] - b[0], a[1] - b[1]);
        this.zoom((pinch.k * d / pinch.d) / this.st.k, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2);
        return;
      }
      if (!drag) return;
      const [x, y] = local(e);
      const dx = x - drag.x, dy = y - drag.y;
      if (!drag.moved && Math.abs(dx) + Math.abs(dy) > 4) { drag.moved = true; host.classList.add('panning'); }
      if (drag.moved) { this.st.x = drag.ox + dx; this.st.y = drag.oy + dy; this._apply(); }
    });
    const end = e => {
      pointers.delete(e.pointerId);
      if (pointers.size < 2) pinch = null;
      if (!drag) return;
      host.classList.remove('panning');
      if (!drag.moved) {
        if (drag.tog) this.toggle(drag.tog);
        else if (drag.node) this.opts.onPick(drag.node);
      }
      drag = null;
    };
    host.addEventListener('pointerup', end);
    host.addEventListener('pointercancel', end);
    host.addEventListener('dblclick', e => {
      const n = e.target.closest('g.node');
      if (n && this.hasKids(n.dataset.id)) this.toggle(n.dataset.id);
    });
    host.addEventListener('wheel', e => {
      e.preventDefault();
      const [x, y] = local(e);
      // Mouse wheel and trackpad pinch (ctrlKey) zoom; a plain two-finger trackpad scroll pans.
      const trackpadPan = !e.ctrlKey && e.deltaMode === 0 && (Math.abs(e.deltaX) > 0.5 || (Math.abs(e.deltaY) < 40 && !Number.isInteger(e.deltaY)));
      if (trackpadPan) { this.st.x -= e.deltaX; this.st.y -= e.deltaY; this._apply(); return; }
      const f = Math.exp(-(e.deltaMode === 1 ? e.deltaY * 33 : e.deltaY) * (e.ctrlKey ? 0.01 : 0.0015));
      this.zoom(f, x, y);
    }, { passive: false });
    // Safari trackpad pinch
    let gs = 1;
    host.addEventListener('gesturestart', e => { e.preventDefault(); gs = 1; });
    host.addEventListener('gesturechange', e => { e.preventDefault(); const [x, y] = local(e); this.zoom(e.scale / gs, x, y); gs = e.scale; });
  }
}
