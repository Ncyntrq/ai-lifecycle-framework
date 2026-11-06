"""Finite planning proof only; never activates support mapping or runs S1."""
from pathlib import Path
import base64
import gzip
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import zlib

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
PLAN = 'docs/plans/m2-supplement-r5-lossless-decision.md'
LEDGER_PIN = '9928aa5cb222aaa77503e008103c70d799e396699cb030e44ff14eee599a52db'


def pin(raw):
    return {'sha256': hashlib.sha256(raw).hexdigest(), 'size': len(raw)}


def git(*args):
    return subprocess.check_output(
        ['git', '--no-pager', '-c', 'core.fsmonitor=false', *args],
        env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'},
    )


def decode(packed, expected):
    decoder = zlib.decompressobj(31)
    raw = decoder.decompress(packed, expected['size'] + 1)
    if (not decoder.eof or decoder.unused_data or decoder.unconsumed_tail
            or pin(raw) != expected):
        raise ValueError('Invalid bounded support stream')
    return raw


def save(name, value):
    with (OUT / name).open('xb') as stream:
        stream.write((json.dumps(value, sort_keys=True, indent=2) + '\n').encode())
        stream.flush()
        os.fsync(stream.fileno())


baseline = json.loads((OUT / 'baseline.json').read_bytes())
for name, expected in baseline['files'].items():
    raw = (ROOT / name).read_bytes()
    if name == 'docs/current.md':
        add = (OUT / 'current-handoff-addition.txt').read_bytes()
        assert raw.startswith(add)
        raw = raw[len(add):]
    assert pin(raw) == expected, name
assert git('rev-parse', 'HEAD').decode().strip() == baseline['head']
assert git('branch', '--show-current').decode().strip() == baseline['branch']
assert pin((ROOT / '.git/index').read_bytes()) == baseline['index']
assert pin(git('ls-files', '--stage', '-z')) == baseline['logical_index']
assert pin(git('diff', '--cached', '--binary', '--no-ext-diff', '--no-textconv')) == baseline['cached_patch']
assert pin(git('config', '--show-origin', '--null', '--list')) == baseline['config']

ledger_bytes = (OUT / 'proposed-representations.json').read_bytes()
assert pin(ledger_bytes)['sha256'] == LEDGER_PIN
ledger = json.loads(ledger_bytes)
assert len(ledger['entries']) == 13
assert len({e['logical_path'].casefold() for e in ledger['entries']}) == 13
assert len({e['selected_storage'].casefold() for e in ledger['entries']}) == 13
decoded = {}
compressed = {}
for entry in ledger['entries']:
    stored = ROOT / entry.get('planning_candidate', entry['selected_storage'])
    packed = stored.read_bytes()
    assert pin(packed) == entry['gzip']
    raw = decode(packed, entry['raw'])
    assert raw == (ROOT / entry['logical_path']).read_bytes()
    decoded[entry['logical_path']] = raw
    compressed[entry['logical_path']] = packed
    assert entry['logical_path'] != entry['selected_storage']
assert sum(map(len, decoded.values())) == 1347163
assert sum(map(len, compressed.values())) == 278978
assert not (ROOT / 'docs/verification-evidence/git-recording-retention/m2-supplement/r5-support').exists()

source = next(e for e in ledger['entries'] if e['logical_path'].endswith('independent-review-source.txt'))
raw = decoded[source['logical_path']]
assert raw.count(b'\r\n') == 207 and len(raw) == 19249
review = 'docs/reviews/governance-git-recording-retention/m2-supplement-s0-exception-resource-plan-2026-11-06-r01.md'
targets = re.findall(r'\]\(([^)]+)\)', (ROOT / review).read_text(encoding='utf-8'))
edge = next(t for t in targets if (ROOT / review).parent.joinpath(t).resolve() == (ROOT / source['logical_path']).resolve())
assert source['logical_path'] not in {e['selected_storage'] for e in ledger['entries']}
closure = {
    'status': 'PASS: proposed named-edge retrieval proof only; NOT full R5 closure',
    'source_record': review, 'source_record_pin': pin((ROOT / review).read_bytes()),
    'original_edge': edge, 'original_logical_target': source['logical_path'],
    'proposed_selected_storage': source['selected_storage'],
    'raw': source['raw'], 'gzip': source['gzip'], 'ledger': pin(ledger_bytes),
    'planning_candidate_only': source['planning_candidate'],
    'physical_raw_target_in_future_candidate': False,
    'retrieved_original_bytes_match': True, 'CRLF_preserved': 207,
    'historical_record_or_archive_edits': 0,
    'limitation': 'A future adopted implementation must audit every incoming/native/metadata edge and execute same-manifest checks. This prototype supplies no current selection exception.',
}

negative = []
packed = compressed[source['logical_path']]
for name, candidate, expected in [
    ('truncated gzip', packed[:-1], source['raw']),
    ('concatenated gzip', packed + packed, source['raw']),
    ('trailing compressed data', packed + b'not-gzip', source['raw']),
    ('expansion exceeds bound', packed, {**source['raw'], 'size': 1}),
    ('wrong decoded hash', packed, {**source['raw'], 'sha256': '0' * 64}),
    ('wrong decoded size', packed, {**source['raw'], 'size': len(raw) + 1}),
]:
    try:
        decode(candidate, expected)
    except (ValueError, zlib.error):
        negative.append(name)
    else:
        raise AssertionError(name)
assert len(negative) == 6
record_source_representation = base64.b64encode(raw)
assert base64.b64decode(record_source_representation, validate=True) == raw

spec = importlib.util.spec_from_file_location('planning_retention', ROOT / 'scripts/check_git_recording_retention.py')
ret = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = ret
spec.loader.exec_module(ret)
payloads = {}
for contract, storage in [(ret.load_contract(ROOT), ret.ROOT), (ret.supplement_contract(ROOT), ret.SUPPLEMENT)]:
    payloads.update(ret.validate(ROOT, ROOT / storage / 'provenance.json', contract, storage=storage))
assert len(payloads) == 629
scope = json.loads((ROOT / 'docs/verification-evidence/git-recording-m2-supplement-plan-20261105/scope-lock.json').read_bytes())
for member in scope['members']:
    name = member['path']
    data = (ROOT / name).read_bytes()
    assert pin(data) == {k: member[k] for k in ('sha256', 'size')} and name not in payloads
    payloads[name] = data
assert len(payloads) == 738 and sum(map(len, payloads.values())) == 52877160
g3 = 'docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md'
archive = json.loads((ROOT / 'docs/review-snapshots/governance-GOV-CE-001/gov-ce-001-runtime-pilot-g3-2026-11-05-r01.json').read_bytes())
historical = base64.b64decode(next(e for e in archive['subjects'] if e['path'] == g3)['content_base64'], validate=True)
assert len(historical) == 4664 and payloads[g3] == historical + b'\n'

links = 0
for path in [ROOT / PLAN, OUT / 'HANDOFF.md', OUT / 'current-handoff-addition.txt']:
    data = path.read_bytes()
    text = data.decode('utf-8')
    assert b'\r' not in data and data.endswith(b'\n')
    assert not any(line.endswith((' ', '\t')) for line in text.splitlines())
    origin = ROOT / 'docs/current.md' if path.suffix == '.txt' else path
    for target in re.findall(r'\]\(([^)]+)\)', text):
        if '://' not in target:
            assert (origin.parent / target.split('#')[0]).resolve().is_file(), target
            links += 1
report = json.loads(gzip.decompress((OUT / 'governance.stdout.raw.gz').read_bytes()))
receipt = json.loads((OUT / 'governance-receipt.json').read_bytes())
assert receipt['native_exit'] == 0 and report['status'] == 'PASS'
assert len(report['snapshots']) == 52 and len(report['findings']) == 5
assert all(f['severity'] == 'WARNING' for f in report['findings'])
assert not gzip.decompress((OUT / 'governance.stderr.raw.gz').read_bytes())
names = set(git('ls-files', '--cached', '--others', '--exclude-standard', '-z').decode().split('\0')) - {''}
prefix = OUT.relative_to(ROOT).as_posix() + '/'
assert all(p == PLAN or p.startswith(prefix) for p in names - baseline['files'].keys())
check = subprocess.run(['git', '--no-pager', '-c', 'core.fsmonitor=false', 'diff', '--check', '--', 'docs/current.md'], capture_output=True, env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})
assert check.returncode == 0 and not check.stderr
save('closure-proof.json', closure)
save('qa-results.json', {
    'status': 'PASS: planning proof only; decision NOT ADOPTED; R5 still BLOCKED',
    'protected_files': len(baseline['files']), 'ledger': pin(ledger_bytes),
    'support_payloads_lossless': 13, 'raw_support_bytes': 1347163,
    'compressed_support_bytes': 278978, 'negative_stream_checks': negative,
    'proposed_new_review_source_base64_roundtrip': 'PASS; no record created',
    'originals_bit_exact': 738, 'original_bytes': 52877160,
    'G3_two_identities': 'PASS', 'document_links': links,
    'governance_native_exit': 0, 'governance_bindings': 52,
    'historical_warnings': 5, 'direct_doc_and_scoped_Git_whitespace': 'PASS/0',
    'source_record_archives_helpers_index_config_preserved': True,
    'external_writes': 0, 'canonical_support_effects': 0,
    'M2-SUPPLEMENT-NEW_started': 0, 'M2-SUPPLEMENT-NEW_spent': 0,
    'S1_S3_E1_E7': 'NOT RUN; mandatory independent review/human adoption pending',
})
print('PASS: 13 lossless support payloads, six negative decoder cases, 738 originals, 52 governance bindings; planning only', flush=True)
