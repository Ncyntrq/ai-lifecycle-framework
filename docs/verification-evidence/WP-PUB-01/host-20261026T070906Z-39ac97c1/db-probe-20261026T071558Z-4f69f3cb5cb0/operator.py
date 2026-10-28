"""Run only admitted DB/persistence checks with the accepted in-memory secret guard."""
import ast
import hashlib
import json
from pathlib import Path
import shutil
import sys

root=Path(r'E:\source\repos\ai-lifecycle-framework')
active=json.loads((root/'.tmp/wp-pub01-host-active.json').read_text());bundle=Path(active['out'])
script=(bundle/'Verify-WP-PUB-01.ps1').read_text(encoding='ascii')
_,tail=script.split("    $taskPayload = @'\n",1);code,_=tail.rsplit("\n'@\n",1)
tree=ast.parse(code);nodes=[]
for node in tree.body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='paths' for t in node.targets):break
    nodes.append(node)
sys.argv=[__file__,'db-probe',str(bundle/'Verify-WP-PUB-01.ps1')]
env={};exec(compile(ast.Module(body=nodes,type_ignores=[]),'accepted-host-definitions','exec'),env)
out=env['OUT'];sha=lambda b:hashlib.sha256(b).hexdigest()
shutil.copyfile(__file__,out/'operator.py')
result={'status':'BLOCKED','scope':'DB identity/revision and seven-code durability only','full_runner':'NOT RUN','native_admin':False,'security_hold':'ACTIVE'}
try:
    env['assert_candidate_current']()
    env['preflight']('exact-preflight',env['candidate'],env['manifest_path'],env['pin'])
    db_env=env['db_preflight']()
    probe=Path(env['BINDING']['persistence_probe']['path'])
    assert sha(probe.read_bytes())==env['BINDING']['persistence_probe']['sha256']
    command=[env['python'],'-B',str(probe)]
    code,stdout,_=env['run']('wp-persistence',command,additions=db_env,public_command=command)
    result.update(db_preflight='PASS',persistence_exit=code)
    assert code==0
    result['status']='PASS'
except Exception as error:
    result.update(status='BLOCKED',exception_type=type(error).__name__,
                  code=str(error) if isinstance(error,env['Stop']) else 'Probe failed; details in sanitized command outputs')
finally:
    env['save']('probe-result.json',result,public={'scope':result['scope']})
    sums=[sha(p.read_bytes())+'  '+p.relative_to(out).as_posix() for p in sorted(out.rglob('*')) if p.is_file() and p.name!='SHA256SUMS.txt']
    (out/'SHA256SUMS.txt').write_text('\n'.join(sums)+'\n',encoding='ascii')
    print('Evidence:',out);print(json.dumps(result,indent=2))
raise SystemExit(0 if result['status']=='PASS' else 2)
