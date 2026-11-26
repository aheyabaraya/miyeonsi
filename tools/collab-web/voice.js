// Live voice check in the browser: the repository's own checker (db/tools/voice) runs in Pyodide.
// Loaded lazily on first use. If Pyodide cannot load, editing continues; the server check still runs on save.

const PYODIDE_URL = 'https://cdn.jsdelivr.net/pyodide/v0.28.3/full/pyodide.mjs';
const PYODIDE_INDEX = 'https://cdn.jsdelivr.net/pyodide/v0.28.3/full/';
const FALLBACK_PY = ['__init__.py', 'check.py', 'korean.py', 'profile.py'];
const FALLBACK_PROFILES = ['cast.cast.04.voice.json', 'player.voice.json', 'type.ENFP.voice.json',
  'type.INFP.voice.json', 'type.ISTP.voice.json', 'voice.global.json'];
// Same approximation scene_report.py uses when a scene has no calculator range (stageSource "어림").
const STAGE_RANGE = { '2024-03': [0, 20, 40, 60, 80], '2024-05': [20, 40, 60, 80], '2024-07': [40, 60, 80], '2024-10': [60, 80] };
const ALL_STAGES = [0, 20, 40, 60, 80];
const OPTION_TEXT = /^\/options\/\d+\/(text|textByFocus\/[^/]+)$/;

// Python side: mirrors scene_report.py (check_variants with the written speech tier, content to-dos split
// out) and applies the per-line `voiceOff` switches as author exceptions.
const SHIM = `
import sys, json
sys.path.insert(0, '/vroot')
from db.tools.voice.check import check_line, check_variants, RANK, CHECKER_VERSION
from db.tools.voice.profile import load_profile, PROFILES_DIR

_P = {}
TODO = ('VARIANT_MISSING', 'VARIANT_EXTRA')

def _prof(name):
    if name not in _P:
        _P[name] = load_profile(PROFILES_DIR / name)
    return _P[name]

def _mark(issues, off):
    out = []
    for i in issues:
        i = dict(i)
        sev = i.get('severity')
        i['todo'] = i['code'] in TODO
        i['exception'] = (i['code'] in off) or sev == 'author_exception' or bool(i.get('authorException'))
        if sev not in RANK:
            i['severity'] = 'warn' if sev != 'author_exception' else 'fail'
        out.append(i)
    return out

def _verdict(issues):
    real = [i['severity'] for i in issues if not i['todo'] and not i['exception']]
    v = max(real + ['pass'], key=lambda s: RANK[s])
    if v == 'pass' and any(i['exception'] for i in issues):
        return 'exception'
    return v

def _score(issues):
    real = [i for i in issues if not i['todo'] and not i['exception']]
    return (sum(1 for i in real if i['severity'] == 'fail'), sum(1 for i in real if i['severity'] == 'warn'))

def run(req_json):
    req = json.loads(req_json)
    prof = _prof(req['profile'])
    ctx = dict(req['ctx'])
    off = set(req.get('voiceOff') or ())
    ctx['voiceOff'] = sorted(off)
    catalog = req.get('catalog') or None
    tiers = req.get('tiers') or []
    best = None
    if tiers:
        for tier in tiers:
            res = check_variants({tier: req['text']}, prof, ctx, cast_catalog=catalog)
            line = res['tiers'].get(tier) or {'issues': [], 'verdictByStage': {}}
            issues = _mark(line['issues'] + res['issues'], off)
            cand = {'tier': tier, 'issues': issues, 'verdictByStage': line.get('verdictByStage', {})}
            if best is None or _score(issues) < _score(best['issues']):
                best = cand
    else:
        line = check_line(req['text'], prof, ctx, cast_catalog=catalog)
        best = {'tier': ctx.get('speechTier'), 'issues': _mark(line['issues'], off), 'verdictByStage': line.get('verdictByStage', {})}
    best['verdict'] = _verdict(best['issues'])
    best['checkerVersion'] = CHECKER_VERSION
    best['profileID'] = prof.get('profileID')
    return json.dumps(best, ensure_ascii=False, default=str)
`;

/**
 * Build the checker request for one row, or null when the row is not checked
 * (narrator, 나인기, prompts, conclusions have no voice profile).
 */
export function buildRequest(site, scene, row) {
  const text = row.text;
  const month = (scene.date || '').slice(0, 7);
  const vctxAll = scene.voiceCtx || {};
  const catalog = {};
  for (const c of site.casts || []) catalog[c.castID] = { name: c.nameKo };
  const base = { lineID: `${scene.sceneID}#${row.path}`, addressee: 'player', voiced: false };
  if (OPTION_TEXT.test(row.path) || row.speaker === 'player') {
    const pc = vctxAll.player || {};
    const choice = OPTION_TEXT.test(row.path);
    return {
      kind: choice ? 'choice' : 'player', text, profile: pc.profile || 'player.voice.json', catalog, voiceOff: row.voiceOff || [],
      ctx: { ...base, speakerID: 'player', month: pc.month || month, channel: choice ? 'choice' : (pc.channel || 'spoken') },
    };
  }
  const sp = (site.speakers || []).find(s => s.id === row.speaker);
  const castID = sp && sp.castID;
  if (!castID) return null;
  const cast = (site.casts || []).find(c => c.castID === castID) || {};
  const vctx = vctxAll[castID] || null;
  const profile = (vctx && vctx.profile) || cast.voiceProfile;
  if (!profile) return null;
  const range = (scene.stageRanges || []).find(r => r.castID === castID);
  let stages = range && Array.isArray(range.stages) && range.stages.length ? range.stages : null;
  let stageSource = 'range';
  if (!stages) { stages = STAGE_RANGE[month] || ALL_STAGES; stageSource = '어림'; }
  const written = (vctx && (vctx.speechTier || vctx.register)) || null;
  const tiers = written ? [written] : (range && range.speechTiers && range.speechTiers.length ? range.speechTiers : []);
  return {
    kind: 'heroine', castID, text, profile, catalog, voiceOff: row.voiceOff || [], tiers, stageSource,
    ctx: {
      ...base, speakerID: row.speaker, month: (vctx && vctx.month) || month, channel: (vctx && vctx.channel) || 'spoken',
      lineKind: /\/reactions(ByFocus)?\//.test(row.path) ? 'response' : 'beat_body',
      roleMBTI: (vctx && vctx.mbti) || cast.mbti || undefined, relation: (vctx && vctx.relation) || 'peer',
      affectionStage: stages, beforeFirstMeeting: !!(vctx && vctx.beforeFirstMeeting),
    },
  };
}

export class VoiceService {
  /**
   * @param {{pyBase:string, devSources?:{py:string, profiles:string}|null, onState?:(s:string, msg?:string)=>void}} opts
   */
  constructor(opts) {
    this.opts = opts;
    this.state = 'idle';
    this.error = null;
    this._ready = null;
    this._cache = new Map();
    this._chain = Promise.resolve();
  }

  _set(state, msg) {
    this.state = state;
    if (this.opts.onState) this.opts.onState(state, msg);
  }

  ensure() {
    if (!this._ready) {
      this._ready = this._load().catch(err => {
        this.error = err;
        this._set('failed', String(err && err.message || err));
        throw err;
      });
    }
    return this._ready;
  }

  async _fileList() {
    const base = this.opts.pyBase;
    try {
      const r = await fetch(base + 'manifest.json', { cache: 'no-cache' });
      if (r.ok) {
        const m = await r.json();
        const list = (Array.isArray(m) ? m : (m.files || [])).map(x => typeof x === 'string' ? x : (x.path || x.name)).filter(Boolean);
        if (list.length) return list.map(p => ({ url: base + p, name: p.split('/').pop() }));
      }
    } catch { /* fall through */ }
    const dev = this.opts.devSources;
    if (dev) {
      return FALLBACK_PY.map(n => ({ url: dev.py + n, name: n })).concat(FALLBACK_PROFILES.map(n => ({ url: dev.profiles + n, name: n })));
    }
    return FALLBACK_PY.concat(FALLBACK_PROFILES).map(n => ({ url: base + n, name: n }));
  }

  async _load() {
    this._set('loading', '말투 검사기(Pyodide) 불러오는 중…');
    const files = await this._fileList();
    const texts = await Promise.all(files.map(async f => {
      const r = await fetch(f.url, { cache: 'no-cache' });
      if (!r.ok) throw new Error(`${f.url}: ${r.status}`);
      return { name: f.name, text: await r.text() };
    }));
    const mod = await import(PYODIDE_URL);
    const py = await mod.loadPyodide({ indexURL: PYODIDE_INDEX });
    const FS = py.FS;
    FS.mkdirTree('/vroot/db/tools/voice');
    FS.mkdirTree('/vroot/db/voice/profiles');
    FS.writeFile('/vroot/db/__init__.py', '');
    FS.writeFile('/vroot/db/tools/__init__.py', '');
    let havePy = 0;
    for (const f of texts) {
      if (f.name.endsWith('.py')) { FS.writeFile('/vroot/db/tools/voice/' + f.name, f.text); havePy++; }
      else if (f.name.endsWith('.json') && f.name !== 'manifest.json') FS.writeFile('/vroot/db/voice/profiles/' + f.name, f.text);
    }
    if (!havePy) throw new Error('검사기 파일(py/*.py)이 없습니다');
    py.runPython(SHIM);
    this._run = py.globals.get('run');
    this._set('ready', '말투 검사 준비됨');
  }

  /** Check one request; results are cached by content. */
  check(req) {
    const key = JSON.stringify([req.text, req.profile, req.ctx, req.tiers, [...(req.voiceOff || [])].sort()]);
    if (this._cache.has(key)) return Promise.resolve(this._cache.get(key));
    const job = this._chain.then(async () => {
      await this.ensure();
      const out = JSON.parse(this._run(JSON.stringify({ text: req.text, profile: req.profile, ctx: req.ctx, tiers: req.tiers || [],
        voiceOff: req.voiceOff || [], catalog: req.catalog })));
      out.stageSource = req.stageSource || null;
      out.kind = req.kind;
      this._cache.set(key, out);
      return out;
    });
    this._chain = job.catch(() => {});
    return job;
  }
}
