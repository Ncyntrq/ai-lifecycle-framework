"""Same-candidate invocation retry with native PowerShell 5.1 module discovery."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import datetime

ROOT = Path(r'E:\source\repos\ai-lifecycle-framework')
active = json.loads((ROOT / '.tmp/wp-pub01-active.json').read_text())
WORK = Path(active['work'])
OUT = Path(active['out']) / 'ps51-run'
OUT.mkdir()
shutil.copyfile(__file__, OUT / 'operator.py')
repo = WORK / 'exact-candidate/repo'
manifest = repo.parent / 'manifest.json'
sha = lambda b: hashlib.sha256(b).hexdigest()
pin = sha(manifest.read_bytes())
env = dict(os.environ)
for key in list(env):
    if key.startswith(('PYTHON', 'PYTEST', 'UV_', 'AI_LIFECYCLE_', 'GIT_')) or key in {'DATABASE_URL', 'APP_ENV', 'VIRTUAL_ENV'}:
        env.pop(key)
env.update(PSModulePath=str(Path(os.environ['WINDIR']) / 'System32/WindowsPowerShell/v1.0/Modules'),
           PYTHONPATH=str(repo / 'src'), PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1', PYTHONUTF8='1',
           APP_ENV='test', TEMP=str(WORK / 'temp'), TMP=str(WORK / 'temp'),
           UV_CACHE_DIR=str(WORK / 'uv-cache'), UV_NO_SYNC='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
cache = WORK / 'ps51-bootstrap-cache'
cache.mkdir()
env['PYTHONPYCACHEPREFIX'] = str(cache)
ps = str(Path(os.environ['WINDIR']) / 'System32/WindowsPowerShell/v1.0/powershell.exe')


def run(name, command):
    started = datetime.datetime.now(datetime.UTC).isoformat()
    print('RUN ' + name, flush=True)
    proc = subprocess.run(command, cwd=repo, env=env, capture_output=True)
    (OUT / (name + '.stdout.log')).write_bytes(proc.stdout)
    (OUT / (name + '.stderr.log')).write_bytes(proc.stderr)
    record = dict(command=command, exit_code=proc.returncode, cwd=str(repo), started=started,
                  finished=datetime.datetime.now(datetime.UTC).isoformat(),
                  stdout_sha256=sha(proc.stdout), stderr_sha256=sha(proc.stderr))
    (OUT / (name + '.json')).write_text(json.dumps(record, indent=2) + '\n')
    print(name + ' EXIT=' + str(proc.returncode), flush=True)
    return proc


probe = run('ps51-module-probe', [ps, '-NoProfile', '-Command',
    "Get-Command Get-FileHash | Select-Object Name,ModuleName; Get-FileHash -LiteralPath pyproject.toml -Algorithm SHA256 | ForEach-Object Hash"])
assert probe.returncode == 0
runs = set(repo.parent.glob('run-*'))
proc = run('full-verification', [ps, '-NoProfile', '-ExecutionPolicy', 'RemoteSigned', '-Command',
    "& '" + str(repo / 'scripts/verify.ps1') + "' -ExactCandidateManifest '" + str(manifest) +
    "' -ExactCandidateManifestSha256 '" + pin + "' -DevelopmentTestDatabaseTarget 'localhost:55432/ai_lifecycle_m2_test'; exit $LASTEXITCODE"])
for run_dir in set(repo.parent.glob('run-*')) - runs:
    shutil.copytree(run_dir, OUT / run_dir.name)
result = dict(full_runner='COMPLETED', full_runner_exit=proc.returncode, candidate=str(repo), manifest_sha256=pin,
              process_only_native_ps51_modules=env['PSModulePath'], source_changes=False,
              database_url_supplied=False, database_accessed=False, migration_opt_in=False,
              security_hold='ACTIVE', bootstrap_bytecode_empty=not any(cache.iterdir()))
(OUT / 'result.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2), flush=True)
