"""Final readonly QA; buffer outputs until all inventory readers finish."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT=Path(r'E:\source\repos\ai-lifecycle-framework')
a=json.loads((ROOT/'.tmp/wp-pub01-host-active.json').read_text());WORK=Path(a['work']);OUT=Path(a['out'])
candidate=ROOT/'.tmp/wp-pub01-20261026T062617Z-55bf3217/exact-candidate/repo'
manifest=candidate.parent/'manifest.json';sha=lambda b:hashlib.sha256(b).hexdigest();pin=sha(manifest.read_bytes())
QA=WORK/'qa';QA.mkdir()
shutil.copyfile(WORK/'Native-Probe.ps1',OUT/'Native-Probe.ps1')
(OUT/'admin-admission.json').write_text(json.dumps(dict(status='BLOCKED',ordinary_administrator=False,
    outside_sandbox_administrator=False,runas_result='The operation was canceled by the user',
    admin_probe_output_exists=(OUT/'native-probe.json').exists(),new_task_permission_needed=False,
    windows_consent_required=True,policy_acl_developer_mode_changed=False),indent=2)+'\n')

def run(name,args,cwd):
    env=dict(os.environ)
    for k in list(env):
        if k.startswith(('PYTHON','PYTEST','UV_','AI_LIFECYCLE_','GIT_')) or k in {'DATABASE_URL','APP_ENV','VIRTUAL_ENV'}:env.pop(k)
    cache=QA/(name+'-cache');cache.mkdir()
    env.update(PYTHONPYCACHEPREFIX=str(cache),PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONUTF8='1',
        PYTHONPATH=str(cwd/'src'),GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',TEMP=str(QA),TMP=str(QA))
    p=subprocess.run(args,cwd=cwd,env=env,capture_output=True)
    record=dict(command=args,cwd=str(cwd),exit_code=p.returncode,bytecode_empty=not any(cache.iterdir()),
        stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr))
    print(name,'EXIT',p.returncode,flush=True)
    return name,record,p.stdout,p.stderr

cmds=[('candidate-final',[str(candidate/'.venv/Scripts/python.exe'),'-B','scripts/prepare_exact_candidate.py','preflight','--root',str(candidate),
    '--manifest',str(manifest),'--manifest-sha256',pin,'--report',str(QA/'candidate-inventory.json')],candidate),
    ('governance',[str(ROOT/'.venv/Scripts/python.exe'),'-B','scripts/check_agent_state.py','--json'],ROOT),
    ('whitespace-worktree',[str(ROOT/'.venv/Scripts/python.exe'),'-B','scripts/check_git_whitespace.py','--worktree','--json'],ROOT),
    ('whitespace-cached',[str(ROOT/'.venv/Scripts/python.exe'),'-B','scripts/check_git_whitespace.py','--cached','--json'],ROOT)]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda x:run(*x),cmds))
# No untracked output is added until all concurrent inventory readers finish.
target=OUT/'final-qa';target.mkdir();shutil.copyfile(__file__,target/'operator.py')
checks={name:r['exit_code']==0 and r['bytecode_empty'] for name,r,_,_ in results}
for name,record,stdout,stderr in results:
    (target/(name+'.json')).write_text(json.dumps(record,indent=2)+'\n')
    (target/(name+'.stdout.log')).write_bytes(stdout);(target/(name+'.stderr.log')).write_bytes(stderr)
shutil.copyfile(QA/'candidate-inventory.json',target/'candidate-inventory.json')
baseline=json.loads((OUT/'baseline-files.json').read_text())
allowed={'docs/current.md','docs/plans/publication-remediation-tasks.md','docs/plans/publication-remediation.md','docs/work-packages/publication/WP-PUB-01.md'}
changed={p for p,v in baseline.items() if sha((ROOT/p).read_bytes())!=v}
checks['only_four_original_documents_changed']=changed==allowed
def git(*args):return subprocess.check_output(['git','--no-optional-locks','-C',str(ROOT),*args])
current={p.decode() for p in git('ls-files','--cached','--others','--exclude-standard','-z').split(b'\0') if p}
unexpected={p for p in current-set(baseline) if not p.startswith(OUT.relative_to(ROOT).as_posix()+'/')}
checks['no_unexpected_new_paths']=not unexpected
binding=json.loads((OUT/'bundle-r2/binding.json').read_text())
index=Path(git('rev-parse','--path-format=absolute','--git-path','index').decode().strip())
observed=dict(head=git('rev-parse','HEAD').decode().strip(),index_sha256=sha(index.read_bytes()),
    entries_sha256=sha(git('ls-files','--stage','-z')),staged_patch_sha256=sha(git('diff','--cached','--binary','--full-index','--no-ext-diff')))
checks['canonical_git_preserved']=observed==binding['canonical_git']
checks['candidate_matches_all_pins']=all(sha((candidate/p).read_bytes())==v['sha256'] for p,v in binding['expected_files'].items())
probe_dirs=list((OUT/'bundle-r2').glob('db-probe-*'));assert len(probe_dirs)==1
probe=probe_dirs[0];probe_result=json.loads((probe/'probe-result.json').read_text());durability=json.loads((probe/'wp-persistence.stdout.bin').read_text())
checks['db_durability']=probe_result['status']=='PASS' and durability['status']=='PASS' and len(durability['completed_codes'])==7 and durability['fixture_cleanup']=='PASS' and durability['historical_workflow_rows_preserved']
checks['no_redaction_in_successful_probe']=all(b'[REDACTED: SECRET OUTPUT; RUN INVALID]' not in p.read_bytes() for p in probe.glob('*.bin'))
for p in [ROOT/'docs/current.md',ROOT/'docs/plans/publication-remediation.md',ROOT/'docs/plans/publication-remediation-tasks.md',ROOT/'docs/work-packages/publication/WP-PUB-01.md',OUT/'README.md']:
    text=p.read_text(encoding='utf-8')
    if p.name=='current.md':text=text.split('## WP-PUB-01 host/admin continuation',1)[1].split('## WP-PUB-01 exact verification handoff',1)[0]
    elif p.name=='publication-remediation.md':text=text.split('## WP-PUB-01 host-admin continuation',1)[1].split('## WP-PUB-01 exact verification attempt',1)[0]
    elif p.name=='publication-remediation-tasks.md':text=text.split('### WP-PUB-01 host-admin and existing-service continuation',1)[1].split('### WP-PUB-01 exact verification grant',1)[0]
    assert not any(line.endswith((' ','\t')) for line in text.splitlines()),p
    for link in re.findall(r'\]\(([^)]+)\)',text):
        file,_,anchor=link.partition('#');q=p.parent/file if file else p
        assert q.is_file(),(p,link)
        if anchor:
            qtext=q.read_text(encoding='utf-8');heads=re.findall(r'^#{1,6}\s+(.+)$',qtext,re.M)
            assert anchor in [re.sub(r'[^\w\- ]','',h.lower()).replace(' ','-') for h in heads] or f'id="{anchor}"' in qtext,(p,link)
checks['documentation_qa']=True
summary=dict(qa='PASS' if all(checks.values()) else 'FAIL',task_status='BLOCKED_NATIVE_ADMIN_UAC',checks=checks,
    baseline_files=len(baseline),protected_original_files=len(baseline)-4,changed_original=sorted(changed),unexpected_new_paths=sorted(unexpected),
    canonical_git=observed,manifest_sha256=pin,source_and_tests_changed=False,db_identity_revision='PASS',seven_code_durability='PASS',
    full_admin_verifier='PREPARED_NOT_RUN',native_admin_admission='Windows RunAs canceled',security_hold='ACTIVE')
for name,_,stdout,_ in results:
    if name=='governance':x=json.loads(stdout);summary['reviews']=len(x['snapshots']);summary['governance_warnings']=len(x['findings'])
    if name.startswith('whitespace'):x=json.loads(stdout);summary[name]=dict(status=x['status'],policy_exit=x['exit_code'],raw_exit=x['raw']['exit_code'])
(OUT/'completion-assessment.json').write_text(json.dumps(summary,indent=2)+'\n')
sums=[sha(p.read_bytes())+'  '+p.relative_to(OUT).as_posix() for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt']
(OUT/'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n',encoding='ascii')
print(json.dumps(summary,indent=2),flush=True)
raise SystemExit(0 if summary['qa']=='PASS' else 1)
