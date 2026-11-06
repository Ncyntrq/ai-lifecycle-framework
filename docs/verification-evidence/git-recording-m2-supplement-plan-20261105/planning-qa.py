"""Offline documentation QA only; never invokes M2 final gates or installs files."""
import base64
import hashlib
import json
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
RCA = ROOT / 'docs/verification-evidence/git-recording-retention/m2/rca-cached-fail-20261105'


def pin(data):
    return {'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)}


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_new_or_equal(path, data):
    raw = (json.dumps(data, indent=2, sort_keys=True) + '\n').encode()
    if path.exists():
        assert path.read_bytes() == raw, str(path)
    else:
        path.write_bytes(raw)


baseline = load(OUT / 'baseline.json')
assert subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip() == baseline['head']
assert pin((ROOT / '.git/index').read_bytes()) == baseline['index']
assert not subprocess.check_output(['git', 'diff', '--cached', '--name-only'], cwd=ROOT).strip()
start = b'<!-- git-recording-m2-supplement-plan-20261105:start -->'
end = b'<!-- git-recording-m2-supplement-plan-20261105:end -->'
current = (ROOT / 'docs/current.md').read_bytes()
assert current.count(start) == current.count(end) == 1
stop = current.index(end) + len(end)
assert current[stop:stop + 2] == b'\n\n'
original_current = current[:current.index(start)] + current[stop + 2:]
for name, expected in baseline['files'].items():
    data = original_current if name == 'docs/current.md' else (ROOT / name).read_bytes()
    assert pin(data) == expected, name

inventory = load(RCA / 'analysis-v2/bundle-inventory.json')
proposal = load(RCA / 'analysis-v2/remediation-proposal.json')
members = [member for bundle in inventory for member in bundle['members']]
assert len(members) == len({x['path'] for x in members}) == 109
assert sum(x['size'] for x in members) == 3936030
for member in members:
    assert pin((ROOT / member['path']).read_bytes()) == {k: member[k] for k in ('sha256', 'size')}, member['path']
references = proposal['proposed_references']
member_map = {x['path']: x for x in members}
assert len(references) == len({x['path'] for x in references}) == 41
assert sum(x['role'] == 'diagnostic reference' for x in references) == 37
for ref in references:
    assert all(ref[k] == member_map[ref['path']][k] for k in ('sha256', 'size'))
live = sorted(set(member_map) - {x['path'] for x in references})
assert len(live) == 68
for bundle, count, size, refs in zip(proposal['bundles'], [38, 10, 17, 13, 31], [1248687, 62058, 747943, 771460, 1105882], [8, 2, 14, 6, 11], strict=True):
    selected = [x for x in members if x['path'].startswith(bundle['prefix'])]
    assert len(selected) == bundle['count'] == count
    assert sum(x['size'] for x in selected) == bundle['bytes'] == size
    assert sum(x['path'].startswith(bundle['prefix']) for x in references) == refs

old_root = ROOT / 'docs/verification-evidence/git-recording-retention'
old_contracts = [load(old_root / 'provenance.json'), load(old_root / 'gov-ce-supplement/provenance.json')]
old_members = {p: v for contract in old_contracts for p, v in contract['originals'].items()}
assert len(old_members) == 629
assert sum(x['size'] for x in old_members.values()) == 48941130
assert not set(old_members) & set(member_map)
old_packages = [p for c in old_contracts for p in c['packages']]
assert len(old_packages) == 4
for package in old_packages:
    assert pin((ROOT / package['path']).read_bytes()) == {k: package[k] for k in ('sha256', 'size')}
assert 629 + 109 == 738 and 48941130 + 3936030 == 52877160
assert 4 + 5 == 9 and 15 + 41 == 56 and 614 + 68 == 682

g3path = 'docs/verification-evidence/GOV-CE-001-RUNTIME-PILOT-G3-20261105/README.md'
g3archive = ROOT / 'docs/review-snapshots/governance-GOV-CE-001/gov-ce-001-runtime-pilot-g3-2026-11-05-r01.json'
archived = next(s for s in load(g3archive)['subjects'] if s['path'] == g3path)
payload = base64.b64decode(archived['content_base64'], validate=True)
assert pin(payload) == {'size': 4664, 'sha256': '9fbf82db20411b23ef2ad8637c9dce376d68c39eb371cbc24feb960eb09a061a'}
assert (ROOT / g3path).read_bytes() == payload + b'\n'
assert pin((ROOT / g3path).read_bytes()) == {'size': 4665, 'sha256': 'a10ac9af6352b210b6c054a3e4c2a4e834bde79f28058eb444664e99cd2fc427'}

external_sources = load(RCA / 'analysis-v2/source-identities.json')
for source in external_sources:
    assert pin(Path(source['path']).read_bytes()) == {k: source[k] for k in ('sha256', 'size')}
review = OUT / 'independent-review-source.txt'
assert pin(review.read_bytes()) == {'sha256': 'c07fecbebb9889a218633ece6ab7fff252cc756c801b58cbf7151565904d3ffa', 'size': 20324}
scope = {'status': 'PROPOSED; NOT ACCEPTED', 'members': members, 'references': references, 'unchanged_live_members': live, 'source_pins': {str(p.relative_to(ROOT)).replace('\\', '/'): pin(p.read_bytes()) for p in [RCA / 'RCA.md', RCA / 'HANDOFF.md', RCA / 'analysis-v2/bundle-inventory.json', RCA / 'analysis-v2/remediation-proposal.json', RCA / 'analysis-v2/metadata-ledger.json', RCA / 'analysis-v2/review-bindings.json', review]}, 'external_source_pins': external_sources}
write_new_or_equal(OUT / 'scope-lock.json', scope)

plan = ROOT / 'docs/plans/git-recording-m2-supplement-amendment.md'
documents = [plan, OUT / 'README.md', OUT / 'HANDOFF.md']
link_count = 0
for document in documents:
    data = document.read_bytes()
    text = data.decode('utf-8')
    assert b'\r' not in data and data.endswith(b'\n') and not data.endswith(b'\n\n'), document
    assert not any(line.endswith((' ', '\t')) for line in text.splitlines()), document
    for target in re.findall(r'\]\(([^)]+)\)', text):
        if re.match(r'[a-z]+://', target):
            continue
        relative, _, anchor = target.partition('#')
        resolved = (document.parent / relative).resolve() if relative else document
        pending_outputs = {OUT / 'qa-results.json', OUT / 'delivery-manifest.json'}
        assert resolved.is_relative_to(ROOT) and (resolved.is_file() or resolved in pending_outputs), target
        if anchor:
            headings = re.findall(r'^#+\s+(.+)$', resolved.read_text(encoding='utf-8'), re.M)
            anchors = [re.sub(r'[^\w\s-]', '', h.lower()).replace(' ', '-') for h in headings]
            assert anchor in anchors, target
        link_count += 1
assert all(f'| E{i} ' in plan.read_text(encoding='utf-8') for i in range(1, 8))
assert all(x in plan.read_text(encoding='utf-8') for x in ['RET-01', 'RET-02', 'RET-03', 'RET-04', 'Definition of Ready', 'Definition of Done', 'Rollback', 'M2-SUPPLEMENT-NEW'])
result = {'status': 'PASS', 'operation': 'offline planning QA; not M2 gate execution', 'preserved_baseline_files': len(baseline['files']), 'current_handoff_only_addition': True, 'head_index_preserved': True, 'live_members_pinned': 109, 'references_proposed_not_installed': 41, 'unchanged_live_members': 68, 'zero_overlap_with_old_629': True, 'old_package_hashes_verified': 4, 'g3_historical_payload_and_live_revision': 'PASS; no extraction or rewrite', 'external_source_identities_verified': len(external_sources), 'document_links_checked': link_count, 'document_utf8_lf_whitespace': 'PASS', 'm2_exact_gates': 'NOT RUN (all seven)', 'implementation_attempts_authorized_or_spent': 0}
write_new_or_equal(OUT / 'qa-results.json', result)
print(json.dumps(result, indent=2))
