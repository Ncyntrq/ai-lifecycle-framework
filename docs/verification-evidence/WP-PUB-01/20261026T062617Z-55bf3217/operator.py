"""Task-owned verification operator; no canonical Git or database mutations."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import uuid

ROOT = Path(r'E:\source\repos\ai-lifecycle-framework')
stamp = datetime.datetime.now(datetime.UTC).strftime('%Y%m%dT%H%M%SZ') + '-' + uuid.uuid4().hex[:8]
WORK = ROOT / '.tmp' / ('wp-pub01-' + stamp)
OUT = ROOT / 'docs/verification-evidence/WP-PUB-01' / stamp
OLD_INFO = ROOT / 'docs/verification-evidence/GOV-ISO-001/host-admin-runs/rematerialize-local-20261023T025502Z-44837e659e4c/new-candidate.json'
OLD = Path(json.loads(OLD_INFO.read_bytes())['root'])
WORK.mkdir(parents=True)
OUT.mkdir(parents=True)
shutil.copyfile(__file__, OUT / 'operator.py')
(ROOT / '.tmp/wp-pub01-active.json').write_text(json.dumps({'work': str(WORK), 'out': str(OUT)}))
sha = lambda raw: hashlib.sha256(raw).hexdigest()


def save(name, value):
    (OUT / name).write_text(json.dumps(value, indent=2, ensure_ascii=True) + '\n', encoding='ascii')


def git(root, *args, data=None):
    p = subprocess.run(['git', '--no-optional-locks', '-C', str(root), *args], input=data,
                       capture_output=True, env=dict(os.environ, GIT_OPTIONAL_LOCKS='0'))
    if p.returncode:
        raise RuntimeError('git ' + args[0] + ': ' + p.stderr.decode(errors='replace'))
    return p.stdout


def identity(root):
    index = Path(git(root, 'rev-parse', '--path-format=absolute', '--git-path', 'index').decode().strip())
    return dict(head=git(root, 'rev-parse', 'HEAD').decode().strip(),
                raw_index=sha(index.read_bytes()), entries=sha(git(root, 'ls-files', '--stage', '-z')),
                staged_patch=sha(git(root, 'diff', '--cached', '--binary', '--full-index', '--no-ext-diff')))


paths = sorted({p.decode() for p in git(ROOT, 'ls-files', '--cached', '--others', '--exclude-standard', '-z').split(b'\0')
                if p and not p.decode().startswith(OUT.relative_to(ROOT).as_posix() + '/')})


def snapshot():
    return {'git': identity(ROOT), 'files': {p: sha((ROOT / p).read_bytes()) for p in paths}}


def clean_env():
    env = dict(os.environ)
    for k in list(env):
        if k.startswith(('PYTHON', 'PYTEST', 'UV_', 'AI_LIFECYCLE_', 'GIT_')) or k in {'DATABASE_URL', 'APP_ENV', 'VIRTUAL_ENV'}:
            env.pop(k)
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1', PYTHONUTF8='1',
               GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0', UV_NO_SYNC='1', UV_CACHE_DIR=str(WORK / 'uv-cache'),
               TEMP=str(WORK / 'temp'), TMP=str(WORK / 'temp'))
    return env


records = []


def run(name, args, cwd=ROOT, extra=None):
    env = clean_env()
    cache = WORK / ('python-cache-' + name)
    cache.mkdir()
    env['PYTHONPYCACHEPREFIX'] = str(cache)
    env.update(extra or {})
    print('RUN ' + name, flush=True)
    started = datetime.datetime.now(datetime.UTC).isoformat()
    proc = subprocess.run(args, cwd=cwd, env=env, capture_output=True)
    (OUT / (name + '.stdout.log')).write_bytes(proc.stdout)
    (OUT / (name + '.stderr.log')).write_bytes(proc.stderr)
    record = dict(name=name, command=args, cwd=str(cwd), started=started,
                  finished=datetime.datetime.now(datetime.UTC).isoformat(), exit_code=proc.returncode,
                  stdout_sha256=sha(proc.stdout), stderr_sha256=sha(proc.stderr),
                  bytecode_prefix=str(cache), bytecode_empty=not any(cache.iterdir()))
    records.append(record)
    save(name + '.json', record)
    print(name + ' EXIT=' + str(proc.returncode), flush=True)
    if not record['bytecode_empty']:
        raise RuntimeError('bytecode isolation modified: ' + name)
    return proc


before = snapshot()
save('before.json', before)
old_before = identity(OLD)
old_manifest_path = OLD.parent / 'manifest.json'
old_manifest_raw = old_manifest_path.read_bytes()
assert sha(old_manifest_raw) == '97760455ae93813a7c53fdc05efc96a7ca05cf68064f00d2d892c50beafac095'
old_manifest = json.loads(old_manifest_raw)
assert all(sha((OLD / p).read_bytes()) == v['sha256'] for p, v in old_manifest['files'].items())
selected = set(old_manifest['files'])
selected.add('tests/unit/test_preexecution_diagnostics.py')
selected.update(p for p in paths if p.startswith(('docs/work-packages/', 'docs/reviews/governance-GOV-WP-001/', 'docs/review-snapshots/governance-GOV-WP-001/', 'docs/reviews/governance-COMMIT-A/', 'docs/review-snapshots/governance-COMMIT-A/')))
selected.update(['docs/plans/work-package-independent-review.md', 'docs/plans/commit-a-accepted-foundation.md'])
expected = {p: dict(sha256=sha((ROOT / p).read_bytes()), size=(ROOT / p).stat().st_size,
                    mode=old_manifest['files'].get(p, {}).get('mode', '100644')) for p in sorted(selected)}
save('selection.json', dict(recipe='All 461 retained paths refreshed from current canonical raw bytes; add live diagnostic test, adopted WP documents and current WP/COMMIT-A governance context. Execution evidence and runtime remain external.',
    canonical_git=before['git'], files=expected, previous_manifest_sha256=sha(old_manifest_raw),
    changed_existing=sorted(p for p in old_manifest['files'] if expected[p]['sha256'] != old_manifest['files'][p]['sha256']),
    additions=sorted(selected-set(old_manifest['files']))))
(WORK / 'temp').mkdir()
helper = str(ROOT / 'scripts/prepare_exact_candidate.py')
python = str(ROOT / '.venv/Scripts/python.exe')
result = dict(status='BLOCKED', security_hold='ACTIVE', db_target='localhost:55432/ai_lifecycle_m2_test',
              database_accessed=False, canonical_index_touched=False, full_runner='NOT RUN')
print('Evidence: ' + str(OUT), flush=True)
print('Selection: ' + str(len(selected)) + ' files', flush=True)
try:
    p = run('docker-probe', ['docker', 'ps', '--format', '{{.Names}}\t{{.Image}}\t{{.Ports}}'])
    try:
        with socket.create_connection(('localhost', 55432), timeout=2):
            tcp = True
    except OSError:
        tcp = False
    save('db-admission.json', dict(docker_exit=p.returncode, tcp_reachable=tcp, target=result['db_target'],
                                 status='BLOCKED' if p.returncode or not tcp else 'REQUIRES_IDENTITY_VERIFICATION',
                                 credential_accessed=False, connection_attempted=False, migration_opt_in=False))
    if p.returncode == 0 and tcp:
        raise RuntimeError('DB became available: require guarded credential/server/revision admission before running')
    seed = WORK / 'selection-seed'
    p = run('prepare-seed', [python, '-B', helper, 'prepare', '--source', str(OLD), '--destination', str(seed)])
    if p.returncode:
        raise RuntimeError('seed preparation failed')
    seed_repo = seed / 'repo'
    assert seed_repo.resolve().is_relative_to(WORK.resolve())
    for path, pin in expected.items():
        raw = (ROOT / path).read_bytes()
        assert sha(raw) == pin['sha256'], 'concurrent canonical source drift: ' + path
        if path in old_manifest['files'] and sha((seed_repo / path).read_bytes()) == pin['sha256']:
            continue
        (seed_repo / path).parent.mkdir(parents=True, exist_ok=True)
        (seed_repo / path).write_bytes(raw)
        blob = git(seed_repo, 'hash-object', '-w', '--stdin', data=raw).decode().strip()
        # Only the new tool-owned disposable index; never the canonical index.
        git(seed_repo, 'update-index', '--add', '--cacheinfo', pin['mode'] + ',' + blob + ',' + path)
    envelope = WORK / 'exact-candidate'
    p = run('prepare-final', [python, '-B', helper, 'prepare', '--source', str(seed_repo), '--destination', str(envelope)])
    if p.returncode:
        raise RuntimeError('final preparation failed')
    repo = envelope / 'repo'
    manifest_raw = (envelope / 'manifest.json').read_bytes()
    manifest = json.loads(manifest_raw)
    assert set(manifest['files']) == selected
    assert all(all(manifest['files'][p][k] == pin[k] for k in ('sha256', 'mode', 'size')) for p,pin in expected.items())
    runtime = ROOT / '.venv'
    for directory, dirs, files in os.walk(runtime, followlinks=False):
        assert all(not (Path(directory)/n).is_symlink() and not (Path(directory)/n).is_junction() for n in [*dirs,*files])
    shutil.copytree(runtime, repo / '.venv')
    runtime_pin = sha((runtime / 'Scripts/python.exe').read_bytes())
    assert sha((repo / '.venv/Scripts/python.exe').read_bytes()) == runtime_pin
    (OUT / 'exact-manifest.json').write_bytes(manifest_raw)
    result.update(candidate=str(repo), manifest_sha256=sha(manifest_raw), tree=manifest['tree'],
                  selected_files=len(selected), runtime='Byte copy of existing canonical .venv; no install/sync',
                  python_sha256=runtime_pin, preparation='PASS')
    save('candidate.json', result)
    p = run('full-verification', ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'RemoteSigned', '-Command',
        "& '" + str(repo / 'scripts/verify.ps1') + "' -ExactCandidateManifest '" + str(envelope / 'manifest.json') +
        "' -ExactCandidateManifestSha256 '" + sha(manifest_raw) + "' -DevelopmentTestDatabaseTarget '" + result['db_target'] + "'; exit $LASTEXITCODE"], cwd=repo,
        extra={'PYTHONPATH': str(repo / 'src'), 'APP_ENV': 'test'})
    result.update(full_runner='COMPLETED', full_runner_exit=p.returncode)
    for run_dir in envelope.glob('run-*'):
        shutil.copytree(run_dir, OUT / run_dir.name)
    p = run('offline-pytest', [str(repo / '.venv/Scripts/python.exe'), '-B', '-m', 'pytest',
        'tests/unit', 'tests/contract', 'tests/architecture', '-q', '--tb=short', '-p', 'no:cacheprovider',
        '--basetemp', str(WORK / 'offline-pytest-temp'), '--junitxml', str(OUT / 'offline-pytest.xml')], cwd=repo,
        extra={'PYTHONPATH': str(repo / 'src')})
    result['offline_pytest_exit'] = p.returncode
    cache = WORK / 'python-cache-postflight'
    cache.mkdir()
    # run() allocates its own empty namespace; the report remains outside source.
    p = run('final-preflight', [str(repo / '.venv/Scripts/python.exe'), '-B', 'scripts/prepare_exact_candidate.py',
        'preflight', '--root', str(repo), '--manifest', str(envelope / 'manifest.json'),
        '--manifest-sha256', sha(manifest_raw), '--report', str(OUT / 'final-inventory.json')], cwd=repo,
        extra={'PYTHONPATH': str(repo / 'src')})
    result['final_preflight_exit'] = p.returncode
    result['status'] = 'BLOCKED_DB' if result['full_runner_exit'] and result['offline_pytest_exit'] == 0 and p.returncode == 0 else 'FAIL'
except Exception as error:
    result['error'] = str(error)
finally:
    after = snapshot()
    checks = dict(canonical_git=before['git']==after['git'], canonical_files=before['files']==after['files'],
                  retained_candidate_git=identity(OLD)==old_before,
                  retained_candidate_manifest=sha(old_manifest_path.read_bytes())==sha(old_manifest_raw),
                  retained_candidate_files=all(sha((OLD/p).read_bytes())==v['sha256'] for p,v in old_manifest['files'].items()))
    save('after.json', after)
    save('preservation.json', dict(status='PASS' if all(checks.values()) else 'FAIL', checks=checks, canonical_files=len(paths)))
    if not all(checks.values()):
        result['status']='FAIL_PRESERVATION'
    save('commands.json', records)
    save('result.json', result)
    sums = [sha(p.read_bytes())+'  '+p.relative_to(OUT).as_posix() for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt']
    (OUT / 'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n', encoding='ascii')
    print(json.dumps(result, indent=2), flush=True)
sys.exit(0 if result['status']=='PASS' else 2)
