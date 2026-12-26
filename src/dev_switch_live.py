"""Read-only live viewer for dev_switch V2. Python 3.11+, no dependencies."""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path


def clean(value, limit=4000):
    # Prevent terminal escape/control injection from agent/tool output.
    s = str(value)
    s = re.sub(r'[\x00-\x08\x0b-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069]', '', s)
    return s[:limit] + (' … [truncated]' if len(s) > limit else '')


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return {}


def render(event):
    if not isinstance(event, dict):
        return []
    part = event.get('part')
    if not isinstance(part, dict):
        part = {}
    kind = event.get('type')
    if kind == 'text':
        return ['AI: ' + clean(part.get('text', ''))]
    if kind == 'tool_use':
        state = part.get('state', {})
        if not isinstance(state, dict):
            state = {}
        args = state.get('input', {})
        if not isinstance(args, dict):
            args = {}
        title = state.get('title') or args.get('filePath') or args.get('path') or args.get('description') or ''
        line = 'TOOL: ' + clean(part.get('tool', '?'), 100)
        if title:
            line += ' | ' + clean(title, 250)
        if state.get('status'):
            line += ' | ' + clean(state['status'], 60)
        return [line]
    if kind in ('error', 'session.error'):
        return ['ERROR: ' + clean(json.dumps(event.get('error', event.get('properties', part)), ensure_ascii=False), 1000)]
    if kind == 'step_finish':
        tokens = part.get('tokens')
        return ['STEP FINISHED' + (' | reported tokens: ' + clean(json.dumps(tokens), 350) if tokens is not None else '')]
    return []


class Tail:
    def __init__(self):
        self.offset = 0
        self.pending = b''

    def read(self, path):
        try:
            with path.open('rb') as f:
                f.seek(0, 2)
                if f.tell() < self.offset:
                    self.offset, self.pending = 0, b''
                f.seek(self.offset)
                data = f.read(1024 * 1024)
                self.offset = f.tell()
        except OSError:
            return []
        lines = (self.pending + data).split(b'\n')
        self.pending = lines.pop()
        return [line.decode('utf-8', errors='replace').rstrip('\r') for line in lines]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--project', type=Path, default=Path.cwd())
    ap.add_argument('--state', type=Path, help='Override controller state directory')
    ap.add_argument('--self-test', action='store_true')
    args = ap.parse_args()
    if args.self_test:
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/'events.jsonl'; t = Tail()
            p.write_bytes(b'{"type":"text",'); assert t.read(p) == []
            with p.open('ab') as f: f.write(b'"part":{"text":"hello"}}\n')
            assert render(json.loads(t.read(p)[0])) == ['AI: hello']
            assert t.read(p) == []
        assert '\x1b' not in clean('\x1b[31mhi')
        assert render({'type':'tool_use','part':{'tool':'read','state':{'input':{'filePath':'test.py'}}}}) == ['TOOL: read | test.py']
        assert render({'type':'step_finish','part':{'tokens':{'input':10}}}) == ['STEP FINISHED | reported tokens: {"input": 10}']
        print('Viewer self-test PASS'); return
    project = args.project.resolve()
    key = hashlib.sha256(str(project).encode()).hexdigest()[:16]
    state = args.state or Path.home()/'.local-mcp-dev-switch'/key
    print('DEV SWITCH LIVE | read-only | Ctrl+C closes viewer only', flush=True)
    print('Project:', project, '\nState:', state, flush=True)
    run_id, last_status = None, None
    tails = {}
    try:
        while True:
            owner = read_json(state/'active.lock'/'owner.json')
            status = read_json(state/'status.json')
            current = owner.get('run') or status.get('run')
            if current and re.fullmatch(r'[0-9-]+', str(current)):
                if current != run_id:
                    run_id = current; tails = {}; last_status = None
                    print('\n=== RUN ' + run_id + ' ===', flush=True)
                    cfg = read_json(state/'config.json')
                    for i, route in enumerate(cfg.get('routes', []), 1):
                        print(f'  Route {i}: {clean(route.get("engine"))} / {clean(route.get("model"))}', flush=True)
                folder = state/'runs'/run_id
                def order(p):
                    return int(p.parent.name.split('-')[-1]) if p.parent.name.split('-')[-1].isdigit() else 0
                paths = sorted(folder.glob('attempt-*/events.jsonl'), key=order)
                paths += sorted(folder.glob('attempt-*/stderr.log'), key=order)
                if (folder/'verification.log').is_file(): paths.append(folder/'verification.log')
                for p in paths:
                    if p not in tails:
                        tails[p] = Tail()
                        print('\n--- ' + str(p.relative_to(folder)) + ' ---', flush=True)
                    for line in tails[p].read(p):
                        if p.name == 'events.jsonl':
                            try: messages = render(json.loads(line))
                            except ValueError: messages = []
                        else: messages = [clean(line, 500)]
                        for msg in messages: print(msg, flush=True)
                if status.get('run') == run_id:
                    latest = status.get('latest', {})
                    fingerprint = json.dumps(latest, sort_keys=True)
                    if fingerprint != last_status:
                        last_status = fingerprint
                        print('\nSTATUS: ' + clean(latest.get('outcome', 'unknown')), flush=True)
                        if latest.get('model'): print('Route finished: ' + clean(latest['model']), flush=True)
            elif last_status != 'waiting':
                print('Waiting for a controller run...', flush=True); last_status = 'waiting'
            time.sleep(0.5)
    except KeyboardInterrupt:
        print('\nViewer closed. Controller was not stopped.')


if __name__ == '__main__':
    main()
