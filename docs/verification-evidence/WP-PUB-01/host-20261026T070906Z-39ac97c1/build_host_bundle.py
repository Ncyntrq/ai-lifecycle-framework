"""Prepare a successor of the accepted host harness; never execute DB work here."""
import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess

root=Path(r'E:\source\repos\ai-lifecycle-framework')
active=json.loads((root/'.tmp/wp-pub01-host-active.json').read_text());work=Path(active['work']);out=Path(active['out'])
prior=root/'docs/verification-evidence/GOV-ISO-001/2026-10-23/host-admin-461-20261023T030743Z-8a4676c7'
candidate=root/'.tmp/wp-pub01-20261026T062617Z-55bf3217/exact-candidate/repo'
manifest=(candidate.parent/'manifest.json').read_bytes();m=json.loads(manifest)
sha=lambda b:hashlib.sha256(b).hexdigest();pin=sha(manifest)
assert pin=='d76e15a688d6991ee1381c736da9a3c1e7b80cf18962d066dae723f19c0873d5'
for line in (prior/'SHA256SUMS.txt').read_text().splitlines():
    digest,name=line.split('  ',1);assert sha((prior/name).read_bytes())==digest
for p,v in m['files'].items():assert sha((candidate/p).read_bytes())==v['sha256']
postfreeze={'docs/current.md','docs/plans/publication-remediation.md','docs/plans/publication-remediation-tasks.md','docs/work-packages/publication/WP-PUB-01.md'}
live=sorted(set(m['files'])-postfreeze)
assert all(sha((root/p).read_bytes())==m['files'][p]['sha256'] for p in live)
def git(folder,*args):return subprocess.check_output(['git','--no-optional-locks','-C',str(folder),*args])
def identity(folder):
    index=Path(git(folder,'rev-parse','--path-format=absolute','--git-path','index').decode().strip())
    return dict(head=git(folder,'rev-parse','HEAD').decode().strip(),index_sha256=sha(index.read_bytes()),
        entries_sha256=sha(git(folder,'ls-files','--stage','-z')),
        staged_patch_sha256=sha(git(folder,'diff','--cached','--binary','--full-index','--no-ext-diff')))
probe=work/'persistence_probe.py';compile(probe.read_bytes(),str(probe),'exec')
shutil.copyfile(probe,out/'persistence_probe.py');shutil.copyfile(__file__,out/'build_host_bundle.py')
binding=dict(root=str(root),old_candidate=str(candidate),old_manifest_sha256=pin,old_tree=m['tree'],
    canonical_git=identity(root),old_candidate_git=identity(candidate),expected_files=m['files'],subjects=live,
    approved_postfreeze_handoff_exclusions=sorted(postfreeze),
    persistence_probe=dict(path=str(out/'persistence_probe.py'),sha256=sha(probe.read_bytes())),
    selection_recipe='Reuse frozen 474-file candidate; all 470 matching live subjects pinned. Four postfreeze handoff docs are separately preserved by full canonical snapshot.')
(out/'binding.json').write_text(json.dumps(binding,indent=2)+'\n')
(out/'exact-manifest.json').write_bytes(manifest)
for name in ['secret_detector.py','runner_provenance.py','junit_provenance.py','junit-reference.json','payload.py']:
    shutil.copyfile(prior/name,out/name)
script=(prior/'Verify-GOVISO-R02.ps1').read_text(encoding='ascii')
prefix,tail=script.split("    $taskPayload = @'\n",1);code,suffix=tail.rsplit("\n'@\n",1)
old_binding=json.loads((prior/'binding.json').read_bytes())
prefix=prefix.replace(old_binding['old_candidate'],str(candidate)).replace(old_binding['old_manifest_sha256'],pin)
prefix=prefix.replace("$ErrorActionPreference = 'Stop'", "$ErrorActionPreference = 'Stop'\n$env:PSModulePath = Join-Path $PSHOME 'Modules'")
tree=ast.parse(code);lines=code.splitlines(keepends=True);edits=[]
for n in tree.body:
    if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
        key=n.targets[0].id
        if key=='BINDING':
            replacement='BINDING=json.loads(base64.b64decode('+repr(base64.b64encode((out/'binding.json').read_bytes()).decode())+'))\n'
            edits.append((n.lineno-1,n.end_lineno,replacement))
        elif key=='OUT':edits.append((n.lineno-1,n.end_lineno,'OUT = Path('+repr(str(out))+') / (MODE + "-" + stamp)\n'))
        elif key=='WORK':edits.append((n.lineno-1,n.end_lineno,'WORK = Path('+repr(str(work/'runs'))+') / stamp\n'))
    if isinstance(n,ast.FunctionDef) and n.name=='env_for':
        at=next(x for x in n.body if isinstance(x,ast.If) and ast.unparse(x.test)=='additions')
        edits.append((at.lineno-1,at.lineno-1,'    env["PSModulePath"] = str(Path(os.environ["WINDIR"]) / "System32/WindowsPowerShell/v1.0/Modules")\n'))
    if isinstance(n,ast.FunctionDef) and n.name=='verify':
        at=n.body[-1];assert 'result' in ast.unparse(at) and 'PASS' in ast.unparse(at)
        extra='''    probe = Path(BINDING["persistence_probe"]["path"])
    need(file_hash(probe) == BINDING["persistence_probe"]["sha256"], "PERSISTENCE_PROBE_PIN_MISMATCH")
    probe_command = [python, "-B", str(probe)]
    code, _, _ = run("wp-persistence", probe_command, additions=db_env, public_command=probe_command)
    need(code == 0, "WP_DURABLE_PERSISTENCE_PROBE_FAILED")
    result["wp_persistence"] = "PASS"
'''
        edits.append((at.lineno-1,at.lineno-1,extra))
assert len(edits)==5,len(edits)
for start,end,replacement in sorted(edits,reverse=True):lines[start:end]=[replacement]
new_code=''.join(lines);compile(new_code,'bounded-wp-host-payload','exec')
new_script=(prefix+"    $taskPayload = @'\n"+new_code+"\n'@\n"+suffix).replace('\r\n','\n').replace('\n','\r\n').encode('ascii')
(out/'Verify-WP-PUB-01.ps1').write_bytes(new_script)
provenance=dict(source_bundle=str(prior),source_harness_sha256=sha((prior/'Verify-GOVISO-R02.ps1').read_bytes()),
    harness_sha256=sha(new_script),candidate=str(candidate),manifest_sha256=pin,selected_files=len(m['files']),live_pins=len(live),
    changes=['Binding/path/manifest/output roots','Process-only native PS5 module discovery','Pinned seven-code supplemental DB persistence verification'],
    unchanged=['Secret detector','Runner provenance','JUnit provenance/reference','DB credential/identity/revision guard','Full-runner required checks/native case assessment'],
    allowed_existing_container='ai-lifecycle-framework-db-1',schema_operations=False,canonical_git_writes=False)
(out/'build-provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
launcher="""$ErrorActionPreference = 'Stop'
$env:PSModulePath = Join-Path $PSHOME 'Modules'
$taskHarness = 'HARNESS'
if ((Get-FileHash -LiteralPath $taskHarness -Algorithm SHA256).Hash.ToLowerInvariant() -cne 'PIN') { throw 'HARNESS_HASH_MISMATCH' }
& $taskHarness *> 'OUTPUT'
$taskCode = $LASTEXITCODE
[ordered]@{ wrapper_exit = $taskCode; security_hold = 'ACTIVE' } | ConvertTo-Json | Set-Content -LiteralPath 'RESULT' -Encoding ASCII
exit $taskCode
""".replace('HARNESS',str(out/'Verify-WP-PUB-01.ps1')).replace('PIN',sha(new_script)).replace('OUTPUT',str(out/'launch.stdout.log')).replace('RESULT',str(out/'launch-result.json'))
(work/'Run-Verified-Harness.ps1').write_text(launcher,encoding='ascii')
(out/'launcher.ps1').write_text(launcher,encoding='ascii')
print(json.dumps(provenance,indent=2))
