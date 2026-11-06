"""Read-only planning QA; writes new receipts only, never recovery or exact gates."""
import base64
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path.cwd()
OUT = Path(__file__).resolve().parent
PLAN = ROOT / 'docs/plans/m2-supplement-s0-exception-resource-admission.md'


def pin(raw):
    return {'sha256': hashlib.sha256(raw).hexdigest(), 'size': len(raw)}


def git(*args):
    return subprocess.check_output(['git', '--no-pager', '-c', 'core.fsmonitor=false', *args],
                                   env={**os.environ, 'GIT_OPTIONAL_LOCKS': '0'})


baseline = json.loads((OUT / 'baseline.json').read_bytes())
for path, expected in baseline['files'].items():
    raw = (ROOT / path).read_bytes()
    if path == 'docs/current.md':
        addition = (OUT / 'current-handoff-addition.txt').read_bytes()
        assert raw.startswith(addition)
        raw = raw[len(addition):]
    assert pin(raw) == expected, path
assert git('rev-parse', 'HEAD').decode().strip() == baseline['head']
assert pin((ROOT / '.git/index').read_bytes()) == baseline['index']
assert pin(git('ls-files', '--stage', '-z')) == baseline['logical_index']
assert pin(git('diff', '--cached', '--binary')) == baseline['cached_patch']
assert pin(git('config', '--show-origin', '--null', '--list')) == baseline['config']
record = 'docs/reviews/governance-git-recording-retention/git-recording-m2-supplement-amendment-2026-11-05-r01.md'
archive = 'docs/review-snapshots/governance-git-recording-retention/git-recording-m2-supplement-amendment-2026-11-05-r01.json'
raw = (ROOT / record).read_bytes()
assert pin(raw) == {'size': 15468, 'sha256': 'b1c88665909e7a2073c8d67a49f1d24d733c655c0a8aa2e4c438021279b547f7'}
assert raw[-1:] == b'\n' and pin(raw[:-1]) == {'size': 15467, 'sha256': 'd1ccb3228efb7f849836f4e4be0e6e0493408d4450ff95da67aa272bba5efb03'}
ar = (ROOT / archive).read_bytes()
assert pin(ar) == {'size': 818677, 'sha256': '62fef115af380994c9dfe7077dca1d73bea584bd0e416fdffb065bb00604adca'}
spec = importlib.util.spec_from_file_location('state', ROOT / 'scripts/check_agent_state.py')
g = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = g
spec.loader.exec_module(g)
review = g.parse_review(ROOT, record, raw.decode())
assert len(g.validate_archive(ROOT, review, raw[:-1], ar)) == 10
spec2 = importlib.util.spec_from_file_location('retention', ROOT / 'scripts/check_git_recording_retention.py')
ret = importlib.util.module_from_spec(spec2)
sys.modules[spec2.name] = ret
spec2.loader.exec_module(ret)
payloads = {}
for contract, storage in [(ret.load_contract(ROOT), ret.ROOT), (ret.supplement_contract(ROOT), ret.SUPPLEMENT)]:
    payloads.update(ret.validate(ROOT, ROOT / storage / 'provenance.json', contract, storage=storage))
scope = json.loads((ROOT / 'docs/verification-evidence/git-recording-m2-supplement-plan-20261105/scope-lock.json').read_bytes())
for entry in scope['members']:
    data = (ROOT / entry['path']).read_bytes()
    assert pin(data) == {key: entry[key] for key in ('sha256', 'size')}
    assert entry['path'] not in payloads
    payloads[entry['path']] = data
assert len(payloads) == 738 and sum(map(len, payloads.values())) == 52877160
g3 = 'docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md'
g3archive = json.loads((ROOT / 'docs/review-snapshots/governance-GOV-CE-001/gov-ce-001-runtime-pilot-g3-2026-11-05-r01.json').read_bytes())
historical = base64.b64decode(next(s for s in g3archive['subjects'] if s['path'] == g3)['content_base64'], validate=True)
assert len(historical) == 4664 and payloads[g3] == historical + b'\n'
assert not Path('E:/m2s-20261105').exists(), 'proposed resource root collision'
links = 0
for path in [PLAN, OUT / 'HANDOFF.md', OUT / 'RESOURCE-DECISION.md', OUT / 'current-handoff-addition.txt']:
    raw = path.read_bytes()
    text = raw.decode('utf-8')
    assert b'\r' not in raw and raw.endswith(b'\n')
    if path.suffix == '.txt':
        assert raw.endswith(b'\n\n') and not raw.endswith(b'\n\n\n')
    else:
        assert not raw.endswith(b'\n\n')
    assert not any(line.endswith((' ', '\t')) for line in text.splitlines())
    origin = ROOT / 'docs/current.md' if path.suffix == '.txt' else path
    for target in re.findall(r'\]\(([^)]+)\)', text):
        relative = target.split('#')[0]
        assert (origin.parent / relative).resolve().is_file(), target
        links += 1
text = PLAN.read_text(encoding='utf-8')
assert all(x in text for x in ['R0', 'R1', 'R2', 'R3', 'R4', 'R5', 'DoR', 'rollback', 'one', '72', '10,737,418,240'])
assert 629 + 109 == 738 and 15 + 41 == 56 and 4 + 5 == 9 and 614 + 68 == 682
names = set(git('ls-files', '--cached', '--others', '--exclude-standard', '-z').decode().split('\0')) - {''}
allowed = {PLAN.relative_to(ROOT).as_posix()}
prefix = OUT.relative_to(ROOT).as_posix() + '/'
assert all(p in allowed or p.startswith(prefix) for p in names - set(baseline['files']))
report = json.loads((OUT / 'governance.stdout.raw').read_bytes())
receipt = json.loads((OUT / 'governance-receipt.json').read_bytes())
failures = [x for x in report['findings'] if x['severity'] == 'FAIL']
assert receipt['native_exit'] == 1 and report['status'] == 'FAIL'
assert len(failures) == 1 and failures[0]['path'] == record
assert failures[0]['message'] == 'archive record binding mismatch'
assert len(report['snapshots']) == 50
assert len([x for x in report['findings'] if x['severity'] == 'WARNING']) == 5
assert not (OUT / 'governance.stderr.raw').read_bytes()
result = {'status': 'PASS', 'scope': 'planning QA only; operational recovery remains BLOCKED',
          'protected_files': len(baseline['files']), 'links': links, 'archive_candidate_validation': 'PASS: 10 subjects',
          'head_index_config_records_archives_preserved': True, 'external_root_absent': True,
          'governance_native_exit': 1, 'governance': 'FAIL: exact known predecessor binding only; 50 successful bindings, 5 warnings',
          'originals_bit_exact': 738, 'original_bytes': 52877160, 'g3_two_views': 'PASS',
          'implementation_attempts_spent': 0, 'recovery_effects': 0, 'exact_gates': 'NOT RUN'}
with (OUT / 'qa-results.json').open('xb') as stream:
    stream.write((json.dumps(result, sort_keys=True, indent=2) + '\n').encode())
sources = [record, archive, 'docs/reviews/README.md', 'docs/agent/review_contract.md',
           'docs/plans/git-recording-m2-supplement-amendment.md',
           'docs/agent/continuous_execution.md', 'scripts/check_agent_state.py',
           'docs/verification-evidence/git-recording-retention/m2-supplement/s0-binding-recovery-policy-stop-20261105/EXTERNAL-RESOURCE-GRANT.md']
with (OUT / 'source-pins.json').open('xb') as stream:
    stream.write((json.dumps({p: pin((ROOT / p).read_bytes()) for p in sources}, sort_keys=True, indent=2) + '\n').encode())
print(json.dumps(result, indent=2))
