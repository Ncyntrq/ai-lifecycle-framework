"""Focused environment retry; preserve initial FAIL/SKIPPED evidence."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

root=Path(r'E:\source\repos\ai-lifecycle-framework')
active=json.loads((root/'.tmp/wp-pub01-active.json').read_text())
work=Path(active['work']); out=Path(active['out'])/'focused-rerun'
out.mkdir(); shutil.copyfile(__file__,out/'operator.py')
repo=work/'exact-candidate/repo'
env=dict(os.environ)
for k in list(env):
    if k.startswith(('PYTHON','PYTEST','UV_','AI_LIFECYCLE_','GIT_')) or k in {'DATABASE_URL','APP_ENV','VIRTUAL_ENV'}:
        env.pop(k)
cache=work/'focused-bytecode'; cache.mkdir()
env.update(PSModulePath=str(Path(os.environ['WINDIR'])/'System32/WindowsPowerShell/v1.0/Modules'),
           PYTHONPATH=str(repo/'src'),PYTHONDONTWRITEBYTECODE='1',PYTHONPYCACHEPREFIX=str(cache),
           PYTHONNOUSERSITE='1',PYTHONUTF8='1',GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',
           TEMP=str(work/'temp'),TMP=str(work/'temp'))
nodes=[
    'tests/unit/test_exact_candidate.py::test_powershell_exact_execution_ignores_obsolete_timestamp_cache',
    'tests/unit/test_exact_candidate.py::test_powershell_exact_preflight_blocks_checks_and_postflight_fails',
    'tests/unit/test_agent_state.py::test_symlink_escape',
    'tests/unit/test_git_whitespace.py::test_worktree_symlink_and_directory_rejected',
    'tests/unit/test_git_whitespace.py::test_actual_worktree_junction_rejected',
    'tests/unit/test_review_snapshot.py::test_actual_archive_junction_rejected',
    'tests/unit/test_review_snapshot.py::test_actual_archive_symlink_rejected',
]
cmd=[str(repo/'.venv/Scripts/python.exe'),'-B','-m','pytest','-q','--tb=short','-p','no:cacheprovider',
     '--basetemp',str(work/'focused-pytest-temp'),'--junitxml',str(out/'pytest.xml'),*nodes]
started=datetime.datetime.now(datetime.UTC).isoformat()
p=subprocess.run(cmd,cwd=repo,env=env,capture_output=True)
(out/'stdout.log').write_bytes(p.stdout);(out/'stderr.log').write_bytes(p.stderr)
sha=lambda b:hashlib.sha256(b).hexdigest()
(out/'command.json').write_text(json.dumps(dict(command=cmd,cwd=str(repo),started=started,
    finished=datetime.datetime.now(datetime.UTC).isoformat(),exit_code=p.returncode,
    stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr),
    bytecode_prefix=str(cache),bytecode_empty=not any(cache.iterdir()),
    native_ps51_modules=env['PSModulePath'],database_accessed=False),indent=2)+'\n')
print(p.stdout.decode('utf-8',errors='replace')[-5000:]);print('EXIT',p.returncode)
sys.exit(p.returncode)
