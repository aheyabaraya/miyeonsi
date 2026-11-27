"""One model run through the HQ route (bin/loom-agent), or an offline replay of a recorded run.

Live: write the prompt under <HQ>/.work/miyeonsi-agentq/prompts/ (loom-agent requires prompts inside the HQ
repository), then `loom-agent run --profile <provider> --model <m> --effort <e> --workdir <scratch>
--read-only-root <repo> --prompt-file <prompt>`. The binding (provider, model, effort) is the bundle's
execution block from db/agent_registry.json; nothing is substituted. loom-agent writes
<runs-dir>/<run_id>/{receipt.json,events.jsonl}; ingest reads them.

Canned: `--canned DIR` replays DIR/<key>/{receipt.json,events.jsonl} (key = the input hash of the packet), copying
them into the runs directory under the recorded run ID. A key with no recording is an error (G001), so a changed
input never replays an old answer. `--record DIR` stores a trimmed copy of a live run there (receipt fields
below and only the agent text events; no handshake metadata), which is what tests and offline demos replay.
"""
import json, pathlib, re, shutil, subprocess
from .hashing import AgentqError, canonical, sha256_text

HQ_ROOT = pathlib.Path('/Users/yuminseog/loom_hq')
LOOM_AGENT = HQ_ROOT / 'bin' / 'loom-agent'
WORK = HQ_ROOT / '.work' / 'miyeonsi-agentq'
RUN_ID_RE = re.compile(r'run_id=([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})')
RECEIPT_KEYS = ('run_id', 'provider', 'profile', 'model', 'requested_model', 'effort', 'reported_model_ids',
                'exact_model_match', 'model_identity', 'execution_status', 'status', 'exit_code',
                'provider_completion', 'stop_reason', 'native_session_id', 'started_at', 'ended_at',
                'elapsed_seconds', 'prompt_sha256')


def trimmed_events(provider, events_text):
    """Only the agent text: grok text chunks joined into one event (same concatenation ingest does)."""
    keep, grok = [], []
    for line in events_text.splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if provider == 'grok' and isinstance(ev, dict) and ev.get('type') == 'text' and isinstance(ev.get('data'), str):
            grok.append(ev['data'])
        elif provider == 'codex' and isinstance(ev, dict) and ev.get('type') == 'item.completed':
            item = ev.get('item')
            if isinstance(item, dict) and item.get('type') == 'agent_message':
                keep.append(canonical({'type': 'item.completed', 'item': {'type': 'agent_message', 'text': item.get('text')}}))
    if grok:
        keep.append(canonical({'type': 'text', 'data': ''.join(grok)}))
    return ''.join(k + '\n' for k in keep)


def record(record_dir, key, runs_dir, run_id, extra=None):
    src = pathlib.Path(runs_dir) / run_id
    receipt = json.loads((src / 'receipt.json').read_text(encoding='utf-8'))
    dest = pathlib.Path(record_dir) / key
    dest.mkdir(parents=True, exist_ok=True)
    trimmed = {k: receipt.get(k) for k in RECEIPT_KEYS}
    (dest / 'receipt.json').write_text(json.dumps(trimmed, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    events = trimmed_events(receipt.get('provider'), (src / 'events.jsonl').read_text(encoding='utf-8'))
    (dest / 'events.jsonl').write_text(events, encoding='utf-8')
    meta = {'key': key, 'recordedFrom': str(src), 'outputSha256': sha256_text(events)}
    meta.update(extra or {})
    (dest / 'meta.json').write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    return dest


def replay(canned_dir, key, runs_dir, label):
    src = pathlib.Path(canned_dir) / key
    if not (src / 'receipt.json').is_file():
        raise AgentqError('G001', f'no canned output for {label} (input hash {key}); run live with --record')
    receipt = json.loads((src / 'receipt.json').read_text(encoding='utf-8'))
    run_id = receipt['run_id']
    dest = pathlib.Path(runs_dir) / run_id
    if not dest.exists():
        dest.mkdir(parents=True)
        shutil.copy2(src / 'receipt.json', dest / 'receipt.json')
        shutil.copy2(src / 'events.jsonl', dest / 'events.jsonl')
    return run_id, receipt


def live(prompt_text, key, label, execution, repo_root, runs_dir, timeout=None):
    prompts = WORK / 'prompts'
    prompts.mkdir(parents=True, exist_ok=True)
    (WORK / 'work').mkdir(parents=True, exist_ok=True)
    prompt_path = prompts / f'{label}.{key[:12]}.md'
    prompt_path.write_text(prompt_text, encoding='utf-8')
    cmd = [str(LOOM_AGENT), 'run', '--profile', execution['provider'], '--model', execution['model'],
           '--effort', execution['effort'], '--workdir', str(WORK / 'work'),
           '--read-only-root', str(pathlib.Path(repo_root).resolve()), '--prompt-file', str(prompt_path)]
    if timeout:
        cmd += ['--timeout-seconds', str(int(timeout))]
    proc = subprocess.run(cmd, cwd=str(HQ_ROOT), capture_output=True, text=True)
    found = RUN_ID_RE.findall(proc.stdout + '\n' + proc.stderr)
    if not found:
        raise AgentqError('G002', f'loom-agent gave no run id (exit {proc.returncode}): {proc.stderr.strip()[-400:]}')
    run_id = found[-1]
    receipt_path = pathlib.Path(runs_dir) / run_id / 'receipt.json'
    if not receipt_path.is_file():
        raise AgentqError('G003', f'run {run_id} wrote no receipt under {runs_dir}')
    return run_id, json.loads(receipt_path.read_text(encoding='utf-8'))


def run(prompt_text, key, label, execution, repo_root, runs_dir, canned=None, record_dir=None, timeout=None,
        meta=None):
    if canned:
        run_id, receipt = replay(canned, key, runs_dir, label)
        mode = 'canned'
    else:
        run_id, receipt = live(prompt_text, key, label, execution, repo_root, runs_dir, timeout)
        mode = 'live'
        if record_dir and receipt.get('status') == 'provider_completed' and receipt.get('exit_code') == 0:
            record(record_dir, key, runs_dir, run_id, meta)
    print(f'RUN {run_id} mode={mode} provider={receipt.get("provider")} model={receipt.get("model")} '
          f'effort={receipt.get("effort")} status={receipt.get("status")} exit={receipt.get("exit_code")} '
          f'reported={",".join(receipt.get("reported_model_ids") or []) or "-"} '
          f'elapsed={receipt.get("elapsed_seconds")}')
    if mode == 'live' and receipt.get('status') != 'provider_completed':
        err = pathlib.Path(runs_dir) / run_id / 'stderr.log'
        found = re.findall(r'API error[^"\n]*', err.read_text(encoding='utf-8', errors='replace')) if err.exists() else []
        print(f'ROUTE_ERROR {run_id} {found[-1] if found else receipt.get("stop_reason")} '
              f'(route hold: nothing is substituted; see {err})')
    return run_id, receipt


def agent_text(runs_dir, run_id, provider):
    from .output import extract_agent_text
    return extract_agent_text(provider, pathlib.Path(runs_dir) / run_id / 'events.jsonl')
