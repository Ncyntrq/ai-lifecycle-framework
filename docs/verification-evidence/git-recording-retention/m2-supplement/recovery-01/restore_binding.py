"""Single adopted byte restoration; no retries and no default rollback."""
from pathlib import Path
import ctypes
from ctypes import wintypes
import gzip
import hashlib
import importlib.util
import json
import msvcrt
import os
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
RECORD = 'docs/reviews/governance-git-recording-retention/git-recording-m2-supplement-amendment-2026-11-05-r01.md'
ARCHIVE = 'docs/review-snapshots/governance-git-recording-retention/git-recording-m2-supplement-amendment-2026-11-05-r01.json'
PRE = {'size': 15468, 'sha256': 'b1c88665909e7a2073c8d67a49f1d24d733c655c0a8aa2e4c438021279b547f7'}
POST = {'size': 15467, 'sha256': 'd1ccb3228efb7f849836f4e4be0e6e0493408d4450ff95da67aa272bba5efb03'}
ARPIN = {'size': 818677, 'sha256': '62fef115af380994c9dfe7077dca1d73bea584bd0e416fdffb065bb00604adca'}


def pin(data):
    return {'size': len(data), 'sha256': hashlib.sha256(data).hexdigest()}


def durable(name, data):
    with (OUT / name).open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    assert (OUT / name).read_bytes() == data


def receipt(name, value):
    durable(name, (json.dumps(value, sort_keys=True, indent=2) + '\n').encode())


def git(*args):
    return subprocess.check_output(
        ['git', '--no-pager', '-c', 'core.fsmonitor=false', *args],
        env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'},
    )


def protected(baseline, locked_raw):
    for name, expected in baseline['files'].items():
        path = ROOT / name
        for parent in (path, *path.parents):
            if parent == ROOT.parent:
                break
            assert not parent.is_symlink() and not parent.is_junction(), name
        assert pin(locked_raw if name == RECORD else path.read_bytes()) == expected, name
    assert git('rev-parse', 'HEAD').decode().strip() == baseline['head']
    assert git('branch', '--show-current').decode().strip() == baseline['branch']
    assert pin((ROOT / '.git/index').read_bytes()) == baseline['index']
    assert pin(git('ls-files', '--stage', '-z')) == baseline['logical_index']
    assert pin(git('diff', '--cached', '--binary', '--no-ext-diff', '--no-textconv')) == baseline['cached_patch']
    assert pin(git('config', '--show-origin', '--null', '--list')) == baseline['config']
    names = set(git('ls-files', '--cached', '--others', '--exclude-standard', '-z').decode().split('\0')) - {''}
    prefix = OUT.relative_to(ROOT).as_posix() + '/'
    assert all(name.startswith(prefix) for name in names - baseline['files'].keys())


def main():
    assert os.name == 'nt'
    assert not any((OUT / name).exists() for name in ('intent.json', 'done.json', 'preimage.raw.gz', 'stop.json'))
    baseline = json.loads((OUT / 'baseline.json').read_bytes())
    grant = json.loads((OUT / 'grant.json').read_bytes())
    assert datetime.now(timezone.utc) < datetime.fromisoformat(grant['expiry_utc'])
    assert grant['recovery_effect_allowance'] == 1 and grant['recovery_effects_before'] == 0
    assert pin((OUT / 'independent-review-source.txt').read_bytes()) == grant['review_source']
    spec = importlib.util.spec_from_file_location('recovery_state', ROOT / 'scripts/check_agent_state.py')
    state = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = state
    spec.loader.exec_module(state)
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    create = kernel.CreateFileW
    create.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    create.restype = wintypes.HANDLE
    close = kernel.CloseHandle
    close.argtypes = [wintypes.HANDLE]
    close.restype = wintypes.BOOL
    flush = kernel.FlushFileBuffers
    flush.argtypes = [wintypes.HANDLE]
    flush.restype = wintypes.BOOL
    invalid = ctypes.c_void_p(-1).value
    handle = create(str(ROOT / RECORD), 0xC0000000, 0, None, 3, 0x80, None)
    if handle == invalid:
        raise ctypes.WinError(ctypes.get_last_error())
    owned = True
    try:
        contender = create(str(ROOT / RECORD), 0x40000000, 7, None, 3, 0x80, None)
        error = ctypes.get_last_error()
        if contender != invalid:
            close(contender)
            raise RuntimeError('Competing writer exclusion failed')
        assert error == 32, f'Expected sharing violation, got {error}'
        fd = msvcrt.open_osfhandle(handle, os.O_RDWR | os.O_BINARY)
        owned = False
        with os.fdopen(fd, 'r+b', buffering=0) as stream:
            raw = stream.read()
            assert pin(raw) == PRE and raw[-1:] == b'\n'
            candidate = raw[:-1]
            assert pin(candidate) == POST
            archive = (ROOT / ARCHIVE).read_bytes()
            assert pin(archive) == ARPIN
            review = state.parse_review(ROOT, RECORD, candidate.decode('utf-8'))
            assert len(state.validate_archive(ROOT, review, candidate, archive)) == 10
            protected(baseline, raw)
            backup = gzip.compress(raw, mtime=0)
            durable('preimage.raw.gz', backup)
            assert gzip.decompress((OUT / 'preimage.raw.gz').read_bytes()) == raw
            receipt('intent.json', {
                'observed_at': datetime.now(timezone.utc).isoformat(),
                'record': RECORD, 'preimage': PRE, 'postimage': POST,
                'archive': ARPIN, 'backup': pin(backup),
                'grant': pin((OUT / 'grant.json').read_bytes()),
                'decision': grant['reviewed_plan'],
                'review_source': grant['review_source'],
                'recipe': pin(Path(__file__).read_bytes()),
                'exclusive_share_mode': 0, 'competing_writer_error': error,
                'operation': 'truncate exactly final 0x0A using the same protected handle',
                'maximum_effects': 1, 'default_rollback': 'NONE',
            })
            protected(baseline, raw)
            assert (ROOT / ARCHIVE).read_bytes() == archive
            stream.seek(0)
            assert stream.read() == raw
            stream.truncate(len(candidate))
            os.fsync(stream.fileno())
            if not flush(msvcrt.get_osfhandle(stream.fileno())):
                raise ctypes.WinError(ctypes.get_last_error())
            stream.seek(0)
            actual = stream.read()
            assert actual == candidate and pin(actual) == POST
            assert (ROOT / ARCHIVE).read_bytes() == archive
            assert len(state.validate_archive(ROOT, review, actual, archive)) == 10
            receipt('done.json', {
                'observed_at': datetime.now(timezone.utc).isoformat(),
                'status': 'PASS', 'effects': 1, 'postimage': pin(actual),
                'archive_unchanged': ARPIN, 'archived_subjects_validated': 10,
                'same_handle_readback_and_flush': True,
                'M2-SUPPLEMENT-NEW_spent': 0,
            })
    finally:
        if owned:
            close(handle)
    assert pin((ROOT / RECORD).read_bytes()) == POST
    print('R1/R2 PASS: one effect; exact postimage; unchanged archive; exclusive protection through read-back', flush=True)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        receipt('stop.json', {'observed_at': datetime.now(timezone.utc).isoformat(), 'error_type': type(exc).__name__, 'message': str(exc), 'action': 'STOP; reconcile bytes/intent/done; no retry or rollback'})
        raise
