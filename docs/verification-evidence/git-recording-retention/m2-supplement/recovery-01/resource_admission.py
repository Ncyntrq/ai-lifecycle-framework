"""Admit only the human's exact fresh finite external resource root."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import shutil
import stat

repo = Path.cwd()
packet = Path(__file__).resolve().parent
grant = json.loads((packet / 'grant.json').read_bytes())
for gate in ('R3', 'recording-post', 'R4-cached', 'R4-worktree'):
    assert json.loads((packet / f'{gate}.receipt.json').read_bytes())['native_exit'] == 0
assert datetime.now(timezone.utc) < datetime.fromisoformat(grant['expiry_utc'])
root = Path('E:/m2s-20261105')
assert str(root) == grant['root']
assert not root.exists() and not root.is_symlink() and not root.is_junction()
assert root.resolve() == root.absolute()
for path in (root, *root.parents):
    if path.exists():
        assert not path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
assert shutil.disk_usage(root.parent).free > grant['cap_bytes']


def pin(raw):
    return {'sha256': hashlib.sha256(raw).hexdigest(), 'size': len(raw)}


scope = json.loads((repo / 'docs/verification-evidence/git-recording-m2-supplement-plan-20261105/scope-lock.json').read_bytes())
for entry in scope['external_source_pins']:
    path = Path(entry['path'])
    for parent in (path, *path.parents):
        assert not parent.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
    assert pin(path.read_bytes()) == {k: entry[k] for k in ('sha256', 'size')}
runtime_paths = [
    repo / '.venv/pyvenv.cfg', repo / '.venv/Scripts/python.exe',
    repo / '.venv/Scripts/pytest.exe', repo / '.venv/Scripts/ruff.exe',
    repo / '.venv/Scripts/mypy.exe',
    Path('C:/Users/Nguyen/AppData/Local/Programs/Python/Python312/python.exe'),
    Path('C:/Program Files/Git/cmd/git.exe'),
]
runtimes = {}
for path in runtime_paths:
    for parent in (path, *path.parents):
        assert not parent.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
    runtimes[str(path)] = pin(path.read_bytes())
baseline = json.loads((packet / 'baseline.json').read_bytes())
changed = []
record = json.loads((packet / 'intent.json').read_bytes())['record']
for name, expected in baseline['files'].items():
    actual = pin((repo / name).read_bytes())
    if actual != expected:
        assert name == record and actual == json.loads((packet / 'done.json').read_bytes())['postimage']
        changed.append(name)
assert changed == [record]
receipt = {
    'status': 'RESOURCE ADMITTED; S0 consumer closure still required',
    'observed_at': datetime.now(timezone.utc).isoformat(),
    'root': str(root), 'cap_bytes': grant['cap_bytes'],
    'grant_start_utc': grant['actual_grant_start_utc'], 'expiry_utc': grant['expiry_utc'],
    'early_end': 'CP-M READY_FOR_REVIEW, mandatory stop, revocation or budget exhaustion',
    'finite_top_level': ['admission', 'attempt-01', 'attempt-02'],
    'attempt_children': ['prepare-a', 'prepare-b', 'restore/rehearsal', 'restore/aggregate', 'tests', 'seed', 'exact', 'checks', 'cache'],
    'created_now': ['admission'], 'external_sources': scope['external_source_pins'],
    'runtimes_read_execute_only': runtimes,
    'no_cleanup_or_fallback': True, 'attempts_started': 0, 'attempts_spent': 0,
    'reservation_policy': 'Reserve bounded worst-case output before each command; unknown expansion or cap risk stops; recount actual usage after commands',
}
raw = (json.dumps(receipt, sort_keys=True, indent=2) + '\n').encode()
assert len(raw) < 1024 * 1024
root.mkdir()
assert not root.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
(root / 'admission').mkdir()
with (root / 'admission/resource.json').open('xb') as stream:
    stream.write(raw)
    stream.flush()
    os.fsync(stream.fileno())
assert (root / 'admission/resource.json').read_bytes() == raw
assert sum(p.stat().st_size for p in root.rglob('*') if p.is_file()) == len(raw)
print(json.dumps({'status': receipt['status'], 'root': str(root), 'bytes_used': len(raw), 'receipt': pin(raw)}), flush=True)
