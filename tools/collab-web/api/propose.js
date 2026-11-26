'use strict';
/**
 * POST /api/propose — save a collaboration change set as a GitHub branch + pull request.
 *
 * Vercel Node.js (>= 20) serverless function, no npm dependencies (global fetch).
 * Request:  {"changeset": {collab.changeset.v1}, "files": {"uploads/<name>": "<base64>"}}  (total <= 45 MB)
 * Response: {"ok": true, "branch", "prUrl", "commit"}
 *        or {"ok": false, "code": "NO_TOKEN|TOO_LARGE|BAD_CHANGESET|GITHUB|...", "message": "<Korean>"}
 *
 * The branch collab/<part>/<id> is cut from GITHUB_BASE and gets one commit with
 * collab/inbox/<id>/changeset.json and collab/inbox/<id>/uploads/*. The repository workflow
 * (.github/workflows/collab-inbox.yml) applies it with `python3 -m db.tools.collab apply-changeset`.
 *
 * Environment (set in Vercel, never in code): GITHUB_TOKEN (fine-grained: contents + pull requests on
 * the repository), GITHUB_REPO (default aheyabaraya/miyeonsi), GITHUB_BASE (default main).
 *
 * Body size: this function accepts up to 45 MB, but the Vercel platform caps a function request body
 * at about 4.5 MB and answers larger requests itself (HTTP 413) before this code runs. Larger uploads
 * (video, long audio) must use the "변경 묶음 내려받기" zip path until a direct upload route exists.
 */

const MAX_BYTES = 45 * 1024 * 1024;
const SCHEMA = 'collab.changeset.v1';
const ID_RE = /^\d{8}T\d{6}-[0-9a-f]{6}$/;
const UPLOAD_RE = /^uploads\/[A-Za-z0-9][A-Za-z0-9._-]{0,120}$/;
const PARTS = ['writing', 'art', 'planning', 'sound', 'mixed'];
const RIGHTS_KEYS = ['creator', 'sourceKind', 'licenseTerms', 'licenseProof', 'attribution', 'rightsStatus'];
const RIGHTS_STATUS = ['unknown', 'private_only'];
const SOURCE_KINDS = ['generated', 'commissioned', 'procedural', 'member_reference', 'third_party'];
const MB = 1024 * 1024;
// [required keys, optional keys, part] per op; mirrors db/tools/collab CHANGESET_OPS.
const OPS = {
  'line.set': [['scene', 'path', 'value'], [], 'writing'],
  'line.insert': [['scene', 'path', 'speaker', 'text'], [], 'writing'],
  'line.delete': [['scene', 'path'], [], 'writing'],
  'line.voiceOff': [['scene', 'path', 'codes'], [], 'writing'],
  'scene.set': [['scene', 'field', 'value'], [], 'planning'],
  'art.background': [['scene', 'id'], [], 'art'],
  'art.uploadBackground': [['scene', 'id', 'labelKo', 'file', 'rights'], [], 'art'],
  'art.video': [['scene', 'file'], ['mode', 'rights'], 'art'],
  'art.portrait': [['castID', 'file', 'rights'], [], 'art'],
  'sound.scene': [['scene'], ['bgm', 'ambience', 'volume'], 'sound'],
  'sound.upload': [['id', 'kind', 'labelKo', 'file', 'rights'], [], 'sound'],
};
// Accepted upload extensions and their size limits.
const UPLOAD_LIMITS = { '.jpg': 8 * MB, '.jpeg': 8 * MB, '.png': 10 * MB, '.webm': 40 * MB, '.mp4': 40 * MB, '.ogg': 15 * MB };

class Refusal extends Error {
  constructor(status, code, message) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

function send(res, status, body) {
  res.statusCode = status;
  res.setHeader('Content-Type', 'application/json; charset=utf-8');
  res.setHeader('Cache-Control', 'no-store');
  res.end(JSON.stringify(body));
}

function sameOrigin(req) {
  // Same origin only: no CORS headers are ever sent; a browser cross-site request is refused.
  const site = req.headers['sec-fetch-site'];
  if (site && site !== 'same-origin' && site !== 'none') return false;
  const origin = req.headers.origin;
  if (!origin) return true;
  const host = req.headers['x-forwarded-host'] || req.headers.host;
  try {
    return new URL(origin).host === host;
  } catch (error) {
    return false;
  }
}

async function readBody(req) {
  if (req.readableEnded && req.body !== undefined) {
    // A runtime that already parsed the body (helpers on).
    const raw = typeof req.body === 'string' || Buffer.isBuffer(req.body) ? String(req.body) : JSON.stringify(req.body);
    if (Buffer.byteLength(raw) > MAX_BYTES) throw new Refusal(413, 'TOO_LARGE', '보낼 수 있는 크기(45MB)를 넘었습니다.');
    return raw;
  }
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > MAX_BYTES) throw new Refusal(413, 'TOO_LARGE', '보낼 수 있는 크기(45MB)를 넘었습니다.');
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString('utf8');
}

function bad(message) {
  return new Refusal(400, 'BAD_CHANGESET', message);
}

function isString(value) {
  return typeof value === 'string';
}

function validateRights(rights, where) {
  if (!rights || typeof rights !== 'object' || Array.isArray(rights)) throw bad(where + ' 권리 칸이 없습니다.');
  const keys = Object.keys(rights).sort();
  if (keys.join(',') !== [...RIGHTS_KEYS].sort().join(',')) throw bad(where + ' 권리 칸은 ' + RIGHTS_KEYS.join(', ') + '만 있어야 합니다.');
  if (!RIGHTS_KEYS.every((key) => isString(rights[key]))) throw bad(where + ' 권리 칸 값은 글자여야 합니다.');
  if (!RIGHTS_STATUS.includes(rights.rightsStatus)) {
    throw bad(where + ' 권리 상태는 unknown 또는 private_only만 됩니다(cleared_for_release는 받지 않습니다).');
  }
  if (!SOURCE_KINDS.includes(rights.sourceKind)) throw bad(where + ' 출처 종류가 올바르지 않습니다.');
  if (!rights.creator.trim()) throw bad(where + ' 만든 사람을 적어 주세요.');
}

function decodedSize(base64) {
  const clean = base64.replace(/=+$/, '');
  return Math.floor((clean.length * 3) / 4);
}

/** Validate the request body. Returns {changeset, files: [[path, base64]]}; throws Refusal. */
function validateRequest(body) {
  if (!body || typeof body !== 'object' || Array.isArray(body)) throw bad('요청 형식이 다릅니다.');
  const extraTop = Object.keys(body).filter((key) => key !== 'changeset' && key !== 'files');
  if (extraTop.length) throw bad('알 수 없는 칸: ' + extraTop.join(', '));
  const changeset = body.changeset;
  const files = body.files === undefined ? {} : body.files;
  if (!changeset || typeof changeset !== 'object' || changeset.schema !== SCHEMA) throw bad('변경 묶음 형식(schema)이 ' + SCHEMA + '가 아닙니다.');
  const extra = Object.keys(changeset).filter((key) => !['schema', 'id', 'part', 'author', 'note', 'ops'].includes(key));
  if (extra.length) throw bad('알 수 없는 칸: ' + extra.join(', '));
  if (!isString(changeset.id) || !ID_RE.test(changeset.id)) throw bad('변경 묶음 ID 형식이 다릅니다(yyyymmddThhmmss-6자리).');
  if (!PARTS.includes(changeset.part)) throw bad('파트가 올바르지 않습니다.');
  if (!isString(changeset.author) || !changeset.author.trim() || changeset.author.length > 80) throw bad('이름(author)은 1~80자로 적어 주세요.');
  if (!isString(changeset.note) || changeset.note.length > 2000) throw bad('메모(note)는 2000자 이하 글자여야 합니다.');
  if (!Array.isArray(changeset.ops) || changeset.ops.length === 0 || changeset.ops.length > 500) throw bad('ops는 1~500개 연산 배열이어야 합니다.');
  if (!files || typeof files !== 'object' || Array.isArray(files)) throw bad('files 형식이 다릅니다.');
  const referenced = new Set();
  changeset.ops.forEach((op, index) => {
    const where = 'ops[' + index + ']';
    if (!op || typeof op !== 'object' || !OPS[op.op]) throw bad(where + ' 지원하지 않는 연산입니다.');
    const [required, optional, part] = OPS[op.op];
    const keys = Object.keys(op).filter((key) => key !== 'op');
    if (!required.every((key) => keys.includes(key)) || keys.some((key) => !required.includes(key) && !optional.includes(key))) {
      throw bad(where + ' ' + op.op + '의 칸이 맞지 않습니다: 필요 ' + required.join(', '));
    }
    if (changeset.part !== 'mixed' && part !== changeset.part) throw bad(where + ' ' + op.op + '은 ' + changeset.part + ' 묶음에 넣을 수 없습니다(mixed 사용).');
    if ('scene' in op && !isString(op.scene)) throw bad(where + ' scene은 장면 ID 글자여야 합니다.');
    if ('path' in op && (!isString(op.path) || !op.path.startsWith('/'))) throw bad(where + ' path는 JSON pointer입니다.');
    if (op.op === 'art.video' && op.file === null) {
      if (op.rights !== undefined && op.rights !== null) throw bad(where + ' 영상 지우기에는 권리 칸을 넣지 않습니다(null).');
    } else if ('rights' in op) {
      validateRights(op.rights, where);
    }
    if (op.op === 'art.video' && op.file !== null && (!['background', 'cutin'].includes(op.mode) || !('rights' in op))) {
      throw bad(where + ' 영상에는 mode(background|cutin)와 권리 칸이 필요합니다.');
    }
    if ('file' in op && op.file !== null) {
      if (!isString(op.file) || !UPLOAD_RE.test(op.file)) throw bad(where + ' 파일 경로는 uploads/<이름>이어야 합니다.');
      if (referenced.has(op.file)) throw bad(where + ' 같은 파일을 두 번 쓸 수 없습니다.');
      if (!isString(files[op.file])) throw bad(where + ' 올린 파일이 요청에 없습니다: ' + op.file);
      referenced.add(op.file);
    } else if (['art.uploadBackground', 'art.portrait', 'sound.upload'].includes(op.op)) {
      throw bad(where + ' 올린 파일(file)이 필요합니다.');
    }
  });
  const fileList = [];
  for (const [path, data] of Object.entries(files)) {
    if (!UPLOAD_RE.test(path)) throw bad('파일 경로는 uploads/<이름>이어야 합니다: ' + path);
    if (!referenced.has(path)) throw bad('어느 연산도 쓰지 않는 파일입니다: ' + path);
    if (!isString(data) || !/^[A-Za-z0-9+/]*={0,2}$/.test(data)) throw bad('파일 내용은 base64여야 합니다: ' + path);
    const ext = (path.match(/\.[A-Za-z0-9]+$/) || [''])[0].toLowerCase();
    const limit = UPLOAD_LIMITS[ext];
    if (!limit) throw bad('받지 않는 파일 형식입니다: ' + path);
    if (decodedSize(data) > limit) throw new Refusal(413, 'TOO_LARGE', '파일이 너무 큽니다(' + limit / MB + 'MB 이하): ' + path);
    fileList.push([path, data]);
  }
  return { changeset, files: fileList };
}

async function github(method, path, token, body) {
  const repo = process.env.GITHUB_REPO || 'aheyabaraya/miyeonsi';
  const response = await fetch('https://api.github.com/repos/' + repo + path, {
    method,
    headers: {
      Accept: 'application/vnd.github+json',
      Authorization: 'Bearer ' + token,
      'X-GitHub-Api-Version': '2022-11-28',
      'User-Agent': 'miyeonsi-collab-web',
      ...(body ? { 'Content-Type': 'application/json' } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const text = await response.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch (error) {
    data = null;
  }
  if (!response.ok) {
    const error = new Refusal(502, 'GITHUB', 'GitHub 요청 실패(' + response.status + ' ' + method + ' ' + path.split('?')[0] + '): ' +
      ((data && data.message) || text.slice(0, 200)));
    error.httpStatus = response.status;
    throw error;
  }
  return data;
}

function plain(text, limit) {
  // One line, no control characters, and no @mentions that would notify GitHub users.
  return String(text).replace(/[\u0000-\u001f\u007f]+/g, ' ').replace(/@/g, '@​').trim().slice(0, limit);
}

function prBody(changeset, files) {
  const counts = {};
  const scenes = new Set();
  for (const op of changeset.ops) {
    counts[op.op] = (counts[op.op] || 0) + 1;
    if (op.scene) scenes.add(op.scene);
  }
  const lines = [
    '협업 도구(웹)에서 보낸 변경 묶음입니다. 저장소 작업 흐름이 `python3 -m db.tools.collab apply-changeset`로 검사하고 반영한 뒤 결과를 댓글로 남깁니다.',
    '',
    '- 묶음 ID: `' + changeset.id + '`',
    '- 파트: `' + changeset.part + '`',
    '- 보낸 사람(계정 없음, 직접 입력): ' + plain(changeset.author, 80),
    '- 장면: ' + ([...scenes].map((s) => '`' + plain(s, 80) + '`').join(', ') || '없음'),
    '- 올린 파일: ' + (files.length ? files.map(([path]) => '`' + path + '`').join(', ') : '없음'),
    '',
    '연산 요약:',
    '',
    '| 연산 | 개수 |',
    '|---|---:|',
    ...Object.entries(counts).map(([name, count]) => '| `' + name + '` | ' + count + ' |'),
    '',
    '메모:',
    '',
    ...(changeset.note.trim() ? changeset.note.split(/\r?\n/).map((line) => '> ' + plain(line, 500)) : ['> (없음)']),
    '',
    '권리 상태는 `unknown`/`private_only`만 받습니다. 이 PR을 병합해도 공개 배포 허가가 생기지 않습니다.',
  ];
  return lines.join('\n');
}

async function propose(changeset, files, token) {
  const base = process.env.GITHUB_BASE || 'main';
  const branch = 'collab/' + changeset.part + '/' + changeset.id;
  const inbox = 'collab/inbox/' + changeset.id + '/';
  const ref = await github('GET', '/git/ref/heads/' + encodeURIComponent(base), token);
  const baseSha = ref.object.sha;
  const baseCommit = await github('GET', '/git/commits/' + baseSha, token);
  const entries = [[inbox + 'changeset.json', Buffer.from(JSON.stringify(changeset, null, 2) + '\n', 'utf8').toString('base64')]];
  for (const [path, data] of files) entries.push([inbox + path, data]);
  const tree = [];
  for (const [path, content] of entries) {
    const blob = await github('POST', '/git/blobs', token, { content, encoding: 'base64' });
    tree.push({ path, mode: '100644', type: 'blob', sha: blob.sha });
  }
  const newTree = await github('POST', '/git/trees', token, { base_tree: baseCommit.tree.sha, tree });
  const title = '협업 도구: ' + changeset.part + ' · ' + plain(changeset.author, 80) + ' · ' + changeset.id;
  const commit = await github('POST', '/git/commits', token, { message: title, tree: newTree.sha, parents: [baseSha] });
  try {
    await github('POST', '/git/refs', token, { ref: 'refs/heads/' + branch, sha: commit.sha });
  } catch (error) {
    if (error.httpStatus === 422) throw new Refusal(409, 'GITHUB', '같은 ID의 변경 묶음 가지가 이미 있습니다: ' + branch);
    throw error;
  }
  const pr = await github('POST', '/pulls', token, { title, head: branch, base, body: prBody(changeset, files) });
  try {
    await github('GET', '/labels/collab', token);
    await github('POST', '/issues/' + pr.number + '/labels', token, { labels: ['collab'] });
  } catch (error) {
    // The label is optional: missing label or label permission does not fail the save.
  }
  return { ok: true, branch, prUrl: pr.html_url, commit: commit.sha };
}

async function handler(req, res) {
  try {
    if (req.method !== 'POST') {
      res.setHeader('Allow', 'POST');
      throw new Refusal(405, 'METHOD', 'POST만 받습니다.');
    }
    if (!sameOrigin(req)) throw new Refusal(403, 'ORIGIN', '이 사이트 안에서만 보낼 수 있습니다.');
    const token = process.env.GITHUB_TOKEN;
    if (!token) {
      throw new Refusal(503, 'NO_TOKEN', '서버에 저장 열쇠가 설정되지 않았습니다. "변경 묶음 내려받기"로 받은 파일을 관리자에게 보내 주세요.');
    }
    const raw = await readBody(req);
    let body;
    try {
      body = JSON.parse(raw);
    } catch (error) {
      throw bad('JSON을 읽을 수 없습니다.');
    }
    const { changeset, files } = validateRequest(body);
    send(res, 200, await propose(changeset, files, token));
  } catch (error) {
    if (error instanceof Refusal) {
      send(res, error.status, { ok: false, code: error.code, message: error.message });
    } else {
      send(res, 500, { ok: false, code: 'GITHUB', message: '저장 중 오류가 났습니다: ' + String(error && error.message ? error.message : error).slice(0, 300) });
    }
  }
}

module.exports = handler;
module.exports.validateRequest = validateRequest;
module.exports.Refusal = Refusal;
