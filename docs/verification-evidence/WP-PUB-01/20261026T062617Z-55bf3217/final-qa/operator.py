"""Read-only source/canonical QA and final evidence inventory."""
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT=Path(r'E:\source\repos\ai-lifecycle-framework')
active=json.loads((ROOT/'.tmp/wp-pub01-active.json').read_text())
WORK=Path(active['work']);OUT=Path(active['out']);QA=OUT/'final-qa'
QA.mkdir();shutil.copyfile(__file__,QA/'operator.py')
repo=WORK/'exact-candidate/repo'; manifest=repo.parent/'manifest.json'
sha=lambda b:hashlib.sha256(b).hexdigest()
pin=sha(manifest.read_bytes())
subjects={'docs/work-packages/publication/WP-PUB-01.md','docs/plans/publication-remediation-tasks.md',
          'docs/plans/publication-remediation.md','docs/current.md'}


def run(name,args,cwd):
    env=dict(os.environ)
    for k in list(env):
        if k.startswith(('PYTHON','PYTEST','UV_','AI_LIFECYCLE_','GIT_')) or k in {'DATABASE_URL','APP_ENV','VIRTUAL_ENV'}:
            env.pop(k)
    cache=WORK/('final-bytecode-'+name);cache.mkdir()
    env.update(PYTHONPYCACHEPREFIX=str(cache),PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',PYTHONUTF8='1',
        PYTHONPATH=str(cwd/'src'),GIT_OPTIONAL_LOCKS='0',GIT_TERMINAL_PROMPT='0',TEMP=str(WORK/'temp'),TMP=str(WORK/'temp'))
    proc=subprocess.run(args,cwd=cwd,env=env,capture_output=True)
    (QA/(name+'.stdout.log')).write_bytes(proc.stdout);(QA/(name+'.stderr.log')).write_bytes(proc.stderr)
    info=dict(command=args,cwd=str(cwd),exit_code=proc.returncode,stdout_sha256=sha(proc.stdout),
        stderr_sha256=sha(proc.stderr),bytecode_prefix=str(cache),bytecode_empty=not any(cache.iterdir()))
    (QA/(name+'.json')).write_text(json.dumps(info,indent=2)+'\n')
    print(name,'EXIT='+str(proc.returncode),flush=True)
    return name,info,proc.stdout


commands=[('exact-postfocused',[str(repo/'.venv/Scripts/python.exe'),'-B','scripts/prepare_exact_candidate.py','preflight',
    '--root',str(repo),'--manifest',str(manifest),'--manifest-sha256',pin,'--report',str(QA/'exact-inventory.json')],repo),
    ('governance',[str(ROOT/'.venv/Scripts/python.exe'),'-B','scripts/check_agent_state.py','--json'],ROOT),
    ('whitespace-worktree',[str(ROOT/'.venv/Scripts/python.exe'),'-B','scripts/check_git_whitespace.py','--worktree','--json'],ROOT),
    ('whitespace-cached',[str(ROOT/'.venv/Scripts/python.exe'),'-B','scripts/check_git_whitespace.py','--cached','--json'],ROOT)]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    results=list(pool.map(lambda x:run(*x),commands))
checks={name:info['exit_code']==0 and info['bytecode_empty'] for name,info,_ in results}

for path in [*sorted(subjects),str((OUT/'README.md').relative_to(ROOT))]:
    p=ROOT/path;t=p.read_text(encoding='utf-8')
    if p.name=='WP-PUB-01.md' or p==OUT/'README.md':chunk=t
    elif p.name=='current.md':chunk=t.split('## WP-PUB-01 exact verification handoff',1)[1].split('## WP-PUB-01 local continuation',1)[0]
    elif p.name=='publication-remediation-tasks.md':chunk=t.split('### WP-PUB-01 exact verification grant',1)[1].split('### WP-PUB-01 local continuation grant',1)[0]
    else:chunk=t.split('## WP-PUB-01 exact verification attempt',1)[1].split('## WP-PUB-01 local continuation',1)[0]
    assert not any(line.endswith((' ','\t')) for line in chunk.splitlines()),path
    for target in re.findall(r'\]\(([^)]+)\)',chunk):
        file,_,anchor=target.partition('#');linked=p.parent/file if file else p
        assert linked.is_file(),(path,target)
        if anchor:
            text=linked.read_text(encoding='utf-8')
            headings=re.findall(r'^#{1,6}\s+(.+)$',text,re.M)
            assert anchor in [re.sub(r'[^\w\- ]','',h.lower()).replace(' ','-') for h in headings] or f'id="{anchor}"' in text,(path,target)
checks['documentation_qa']=True

before=json.loads((OUT/'before.json').read_text())
changed={p for p,digest in before['files'].items() if sha((ROOT/p).read_bytes())!=digest}
assert changed==subjects,changed
checks['only_four_authorized_docs_changed']=True
def git(*args):return subprocess.check_output(['git','--no-optional-locks','-C',str(ROOT),*args])
index=Path(git('rev-parse','--path-format=absolute','--git-path','index').decode().strip())
identity=dict(head=git('rev-parse','HEAD').decode().strip(),raw_index=sha(index.read_bytes()),
    entries=sha(git('ls-files','--stage','-z')),staged_patch=sha(git('diff','--cached','--binary','--full-index','--no-ext-diff')))
checks['canonical_git_preserved']=identity==before['git']
selection=json.loads((OUT/'selection.json').read_text())
checks['candidate_still_matches_selection']=all(sha((repo/p).read_bytes())==v['sha256'] for p,v in selection['files'].items())
summary=dict(status='PASS' if all(checks.values()) else 'FAIL',checks=checks,
    original_canonical_files=len(before['files']),protected_original_files=len(before['files'])-len(subjects),
    changed_paths=sorted(changed),canonical_git=identity,manifest_sha256=pin,
    note='Handoff changes postdate the frozen candidate; selected source/test bytes are unchanged.')
for name,info,raw in results:
    if name=='governance':
        data=json.loads(raw);summary['governance_warnings']=len(data['findings']);summary['reviews']=len(data['snapshots'])
    if name.startswith('whitespace'):
        data=json.loads(raw);summary[name]=dict(policy_exit=data['exit_code'],raw_exit=data['raw']['exit_code'],status=data['status'])
(QA/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
sums=[sha(p.read_bytes())+'  '+p.relative_to(OUT).as_posix() for p in sorted(OUT.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt']
(OUT/'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n',encoding='ascii')
print(json.dumps(summary,indent=2),flush=True)
raise SystemExit(0 if summary['status']=='PASS' else 1)
