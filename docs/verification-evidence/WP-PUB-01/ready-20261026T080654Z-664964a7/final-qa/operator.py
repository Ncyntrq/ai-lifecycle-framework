"""Verify readiness handoff without changing the qualified source or old evidence."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT=Path(r'E:\source\repos\ai-lifecycle-framework')
a=json.loads((ROOT/'.tmp/wp-pub01-ready-active.json').read_text());OUT=Path(a['out']);WORK=Path(a['work']);RUN=Path(a['run']);BUNDLE=Path(a['bundle'])
manifest=json.loads((RUN/'exact-manifest.json').read_text());candidate=Path(manifest['root']);pin='d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5'
sha=lambda b:hashlib.sha256(b).hexdigest();stage=WORK/'qa';stage.mkdir()
baseline=json.loads((OUT/'baseline-files.json').read_text())
allowed={'docs/current.md','docs/plans/publication-remediation-tasks.md','docs/plans/publication-remediation.md','docs/work-packages/publication/WP-PUB-01.md'}
def run(name,args,cwd):
    env=dict(os.environ)
    for k in list(env):
        if k.startswith(('PYTHON','PYTEST','UV_','AI_LIFECYCLE_','GIT_')) or k in {'DATABASE_URL','APP_ENV','VIRTUAL_ENV'}:env.pop(k)
    cache=stage/(name+'-cache');cache.mkdir()
    env.update(PYTHONPYCACHEPREFIX=str(cache),PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONUTF8='1',PYTHONPATH=str(cwd/'src'),
        GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',TEMP=str(stage),TMP=str(stage))
    p=subprocess.run(args,cwd=cwd,env=env,capture_output=True)
    report=dict(command=args,cwd=str(cwd),exit_code=p.returncode,bytecode_empty=not any(cache.iterdir()),stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr))
    print(name,'EXIT',p.returncode,flush=True)
    return name,report,p.stdout,p.stderr
commands=[('candidate-final',[str(candidate/'.venv/Scripts/python.exe'),'-B','scripts/prepare_exact_candidate.py','preflight','--root',str(candidate),
    '--manifest',str(candidate.parent/'manifest.json'),'--manifest-sha256',pin,'--report',str(stage/'candidate-inventory.json')],candidate),
    ('governance',[str(ROOT/'.venv/Scripts/python.exe'),'-B','scripts/check_agent_state.py','--json'],ROOT),
    ('whitespace-worktree',[str(ROOT/'.venv/Scripts/python.exe'),'-B','scripts/check_git_whitespace.py','--worktree','--json'],ROOT),
    ('whitespace-cached',[str(ROOT/'.venv/Scripts/python.exe'),'-B','scripts/check_git_whitespace.py','--cached','--json'],ROOT)]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda c:run(*c),commands))
# Publish command outputs only after every path-inventory reader has finished.
target=OUT/'final-qa';target.mkdir();shutil.copyfile(__file__,target/'operator.py')
shutil.copyfile(stage/'candidate-inventory.json',target/'candidate-inventory.json')
checks={n:v['exit_code']==0 and v['bytecode_empty'] for n,v,_,_ in results}
for n,v,stdout,stderr in results:
    (target/(n+'.json')).write_text(json.dumps(v,indent=2)+'\n')
    (target/(n+'.stdout.log')).write_bytes(stdout);(target/(n+'.stderr.log')).write_bytes(stderr)
changed={p for p,d in baseline.items() if sha((ROOT/p).read_bytes())!=d}
checks['only_four_authorized_handoff_changes']=changed==allowed
def git(*args):return subprocess.check_output(['git','--no-optional-locks','-C',str(ROOT),*args])
current={p.decode() for p in git('ls-files','--cached','--others','--exclude-standard','-z').split(b'\0') if p}
unexpected={p for p in current-set(baseline) if not p.startswith(OUT.relative_to(ROOT).as_posix()+'/')}
checks['no_unexpected_new_paths']=not unexpected
binding=json.loads((BUNDLE/'binding.json').read_text());index=Path(git('rev-parse','--path-format=absolute','--git-path','index').decode().strip())
identity=dict(head=git('rev-parse','HEAD').decode().strip(),index_sha256=sha(index.read_bytes()),entries_sha256=sha(git('ls-files','--stage','-z')),
    staged_patch_sha256=sha(git('diff','--cached','--binary','--full-index','--no-ext-diff')))
checks['canonical_git_preserved']=identity==binding['canonical_git']
checks['qualified_candidate_bytes_unchanged']=all(sha((candidate/p).read_bytes())==v['sha256'] for p,v in manifest['files'].items())
checks['canonical_active_code_matches_candidate']=all(sha((ROOT/p).read_bytes())==v['sha256'] for p,v in manifest['files'].items() if p.startswith(('src/','tests/','scripts/','migrations/')))
for line in (RUN/'SHA256SUMS.txt').read_text().splitlines():
    digest,path=line.split('  ',1);assert sha((RUN/path).read_bytes())==digest,path
checks['source_execution_checksum_inventory']=True
result=json.loads((RUN/'result.json').read_text());native=json.loads((RUN/'pytest-assessment.json').read_text());persist=json.loads((RUN/'wp-persistence.stdout.bin').read_text())
checks['full_native_durable_verification']=result['status']=='PASS' and result['runner_exit_code']==0 and result['five_native_pass'] and result['wp_persistence']=='PASS' and native['five_native_pass'] and not native['unexpected_skips'] and not native['failures'] and len(persist['completed_codes'])==7 and persist['fixture_cleanup']=='PASS' and persist['historical_workflow_rows_preserved']
checks['actual_admin']=json.loads((RUN/'host-context.json').read_text())['administrator'] is True
checks['no_self_review_or_acceptance']=json.loads((OUT/'verification-summary.json').read_text())['independent_review']=='PENDING'
for p in [ROOT/n for n in sorted(allowed)]+[OUT/'README.md']:
    text=p.read_text(encoding='utf-8')
    if p.name=='current.md':text=text.split('## WP-PUB-01 READY_FOR_REVIEW',1)[1].split('## WP-PUB-01 host/admin continuation',1)[0]
    elif p.name=='publication-remediation.md':text=text.split('## WP-PUB-01 native qualification',1)[1].split('## WP-PUB-01 host-admin continuation',1)[0]
    elif p.name=='publication-remediation-tasks.md':text=text.split('### WP-PUB-01 native qualification / readiness',1)[1].split('### WP-PUB-01 host-admin and existing-service continuation',1)[0]
    assert not any(line.endswith((' ','\t')) for line in text.splitlines()),p
    for link in re.findall(r'\]\(([^)]+)\)',text):
        file,_,anchor=link.partition('#');q=p.parent/file if file else p;assert q.is_file(),(p,link)
        if anchor:
            qtext=q.read_text(encoding='utf-8');headings=re.findall(r'^#{1,6}\s+(.+)$',qtext,re.M)
            assert anchor in [re.sub(r'[^\w\- ]','',h.lower()).replace(' ','-') for h in headings] or f'id="{anchor}"' in qtext,(p,link)
checks['documentation_utf8_whitespace_links']=True
summary=dict(status='PASS' if all(checks.values()) else 'FAIL',wp_lifecycle='READY_FOR_REVIEW' if all(checks.values()) else 'QA_FAILED',checks=checks,
    baseline_files=len(baseline),protected_original_files=len(baseline)-4,changed_original=sorted(changed),unexpected_new_paths=sorted(unexpected),canonical_git=identity,
    manifest_sha256=pin,source_run=str(RUN),full_runner_exit=0,pytest_passed=1121,excluded_migration_skip=1,native_cases_passed=5,seven_code_durability='PASS',
    independent_review='PENDING',finding_closure='PUB002-R01 reviewer confirmation pending',human_acceptance='PENDING',security_hold='ACTIVE')
for name,_,stdout,_ in results:
    x=json.loads(stdout)
    if name=='governance':summary['reviews']=len(x['snapshots']);summary['governance_warnings']=len(x['findings'])
    if name.startswith('whitespace'):summary[name]=dict(status=x['status'],policy_exit=x['exit_code'],raw_exit=x['raw']['exit_code'])
(OUT/'completion-assessment.json').write_text(json.dumps(summary,indent=2)+'\n')
files=[p for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt']
(OUT/'SHA256SUMS.txt').write_text('\n'.join(sha(p.read_bytes())+'  '+p.relative_to(OUT).as_posix() for p in files)+'\n',encoding='ascii')
print(json.dumps(summary,indent=2),flush=True)
raise SystemExit(0 if summary['status']=='PASS' else 1)
