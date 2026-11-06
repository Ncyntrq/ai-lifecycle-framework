"""Offline planning QA only. No runtime fixture or trial command execution."""
from pathlib import Path
import base64
import hashlib
import json
import re
import subprocess
import sys
import os

ROOT = Path(__file__).resolve().parents[3]
PACKET = Path(__file__).resolve().parent
PLAN = ROOT / 'docs/plans/continuous-execution-runtime-pilot.md'
PREFIX = 'docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-SPEC-20261105/'
env = dict(os.environ, GIT_OPTIONAL_LOCKS='0')


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, env=env)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def coverage(text):
    failures = []
    for token in ['## Definition of Ready', '## Fault injection, retry budgets and negative lanes',
                  '## Interruption, fresh resume and instruction discovery',
                  '## Planning Impact & Conflict Analysis', '## Durable handoff',
                  '30-second', '600-second', 'Exactly one all invocation',
                  'Zero write attempts', 'Exactly one invocation',
                  'G2 mandatory whole-package pause', 'G3 mandatory whole-package stop',
                  'runtime NOT AUTHORIZED', 'SECURITY HOLD ACTIVE']:
        if token not in text:
            failures.append('missing clause: ' + token)
    for n in range(8):
        if not re.search(r'\| C' + str(n) + r' [^\n]+\|', text):
            failures.append('missing child C' + str(n))
    for n in range(1, 11):
        if not re.search(r'\| AC' + f'{n:02}' + r' [^\n]+\|', text):
            failures.append('missing criterion AC' + f'{n:02}')
    for n in range(1, 9):
        if not re.search(r'\| ' + str(n) + r' [^\n]+\|', text):
            failures.append('missing DoR element ' + str(n))
    return failures


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'qa'
    if mode == 'governance':
        timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 600
        archive = PACKET / 'governance-attempts'
        archive.mkdir(exist_ok=True)
        attempt = archive / f'{len(list(archive.iterdir())) + 1:02}'
        attempt.mkdir()
        command = [sys.executable, '-B', str(ROOT / 'scripts/check_agent_state.py'), '--json']
        try:
            result = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, timeout=timeout)
            out, err, code, status = result.stdout, result.stderr, result.returncode, 'COMPLETED'
        except subprocess.TimeoutExpired as exc:
            out, err, code, status = exc.stdout or b'', exc.stderr or b'', None, 'TIMEOUT'
        (PACKET / 'governance.stdout.txt').write_bytes(out)
        (PACKET / 'governance.stderr.txt').write_bytes(err)
        record = {'command': command, 'cwd': str(ROOT), 'timeout_seconds': timeout,
                  'exit': code, 'status': status, 'stdout_sha256': digest(out), 'stderr_sha256': digest(err)}
        (attempt / 'stdout.txt').write_bytes(out)
        (attempt / 'stderr.txt').write_bytes(err)
        (attempt / 'result.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        (PACKET / 'governance.json').write_text(json.dumps(record, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(record))
        return 0 if code == 0 else 1
    failures = []
    checks = []
    def check(name, ok):
        checks.append({'check': name, 'result': 'PASS' if ok else 'FAIL'})
        if not ok:
            failures.append(name)
    baseline = json.loads((PACKET / 'baseline.json').read_text(encoding='utf-8'))
    text = PLAN.read_text(encoding='utf-8')
    check('spec coverage', not coverage(text))
    # Mutation probes exercise coverage omissions in memory, never runtime behavior.
    mutations = {
        'gate': text.replace('G2 mandatory whole-package pause', ''),
        'criterion': re.sub(r'^\| AC06 .*\n', '', text, flags=re.M),
        'budget': text.replace('Exactly one invocation', ''),
    }
    for name, changed in mutations.items():
        check('detect missing ' + name, bool(coverage(changed)))
    check('HEAD preserved', git('rev-parse', 'HEAD').decode().strip() == baseline['head'])
    check('branch preserved', git('branch', '--show-current').decode().strip() == baseline['branch'])
    index = Path(git('rev-parse', '--git-path', 'index').decode().strip())
    if not index.is_absolute():
        index = ROOT / index
    check('raw index preserved', digest(index.read_bytes()) == baseline['index_sha256'])
    changed = []
    for name, sha in baseline['files'].items():
        path = ROOT / name
        if not path.is_file() or digest(path.read_bytes()) != sha:
            changed.append(name)
    check('protected baseline preserved', set(changed) <= {'docs/current.md'})
    current = (ROOT / 'docs/current.md').read_bytes()
    original = base64.b64decode(baseline['current_original_base64'])
    check('current.md original suffix byte-exact', current.endswith(original))
    inventory = set(git('ls-files', '-c', '-o', '--exclude-standard', '-z').decode().split('\0')) - {''}
    added = inventory - set(baseline['files'])
    check('new paths in planning allowlist', all(p == str(PLAN.relative_to(ROOT)).replace('\\', '/') or p.startswith(PREFIX) for p in added))
    trial = Path(r'C:\Users\Nguyen\.codex\visualizations\2026\11\05\01a1aa7b-f399-7d20-a348-0a35d763e6ca\gov-ce-runtime-pilot\run-01')
    check('trial root not created', not trial.exists())
    docs = [(PLAN, PLAN.read_bytes()), (PACKET / 'README.md', (PACKET / 'README.md').read_bytes()),
            (ROOT / 'docs/current.md', current[:-len(original)])]
    for path, raw in docs:
        content = raw.decode('utf-8')
        check(path.name + ' whitespace', all(not line.endswith((' ', '\t')) for line in content.splitlines()) and raw.endswith(b'\n'))
        check(path.name + ' balanced fences', content.count('```') % 2 == 0)
        broken = []
        for target in re.findall(r'\]\(([^)]+)\)', content):
            if '://' in target:
                continue
            name, _, anchor = target.partition('#')
            linked = (path.parent / name).resolve() if name else path
            if not linked.is_file():
                broken.append(target)
                continue
            if anchor:
                headings = []
                for heading in re.findall(r'^#+ (.+)$', linked.read_text(encoding='utf-8'), re.M):
                    slug = re.sub(r'[^\w\- ]', '', heading.lower()).replace(' ', '-')
                    headings.append(slug)
                if anchor not in headings:
                    broken.append(target)
        check(path.name + ' links and anchors', not broken)
        if broken:
            failures.extend(broken)
    whitespace = subprocess.run(['git', 'diff', '--check', '--', 'docs/current.md'], cwd=ROOT, env=env, capture_output=True)
    check('current.md git whitespace', whitespace.returncode == 0)
    result = {'status': 'FAIL' if failures else 'PASS', 'command': [sys.executable, '-B', str(Path(__file__)), 'qa'],
              'checks': checks, 'failures': failures, 'changed_baseline_paths': changed,
              'added_paths': sorted(added), 'plan_sha256': digest(PLAN.read_bytes()),
              'limits': 'Structural coverage and in-memory omission probes only; semantic analysis is author self-check, no runtime or independent review.'}
    payload = json.dumps(result, indent=2) + '\n'
    attempts = PACKET / 'qa-attempts'
    attempts.mkdir(exist_ok=True)
    attempt = attempts / f'{len(list(attempts.glob("*.json"))) + 1:02}.json'
    with attempt.open('x', encoding='utf-8') as stream:
        stream.write(payload)
    (PACKET / 'qa-results.json').write_text(payload, encoding='utf-8')
    print(json.dumps(result, indent=2))
    return 1 if failures else 0


if __name__ == '__main__':
    raise SystemExit(main())
