"""Embedded operator harness. Preparation only; execute only through the delivered PS1."""
import base64
import ctypes
import datetime
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import uuid
import xml.etree.ElementTree as ET

# BINDING is prepended by the artifact builder, inside the self-contained PS1.
ROOT = Path(BINDING["root"])
OLD = Path(BINDING["old_candidate"])
MODE, SELF = sys.argv[1:3]
TARGET = "localhost:55432/ai_lifecycle_m2_test"
CONTAINER = "ai-lifecycle-framework-db-1"
stamp = datetime.datetime.now(datetime.UTC).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:12]
OUT = ROOT / "docs/verification-evidence/GOV-ISO-001/host-admin-runs" / (MODE + "-" + stamp)
WORK = ROOT / ".tmp/goviso-host-admin" / stamp
OUT.mkdir(parents=True, exist_ok=False)
WORK.mkdir(parents=True, exist_ok=False)
SECRET_BYTES = []
SECRET_URL_BYTES = []
secret_violation = False
runner_provenance = None
junit_provenance = None
result = {"status": "BLOCKED", "mode": MODE, "full_runner": "NOT RUN",
          "security_hold": "ACTIVE", "target": TARGET}
candidate = Path(sys.argv[3]).resolve() if MODE == "verify" else OLD
manifest_path = candidate.parent / "manifest.json"
pin = sys.argv[4].lower() if MODE == "verify" else BINDING["old_manifest_sha256"]
python = str(candidate / ".venv/Scripts/python.exe")
original_runs = set(candidate.parent.glob("run-*"))


class Stop(RuntimeError):
    pass


def need(ok, code):
    if not ok:
        raise Stop(code)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def save(name, value, public=None):
    raw = (json.dumps(value, indent=2, ensure_ascii=True) + "\n").encode()
    (OUT / name).write_bytes(protect(raw, public=public))


def protect(raw, public=None, extra_spans=()):
    global secret_violation
    stored, violation = redact_secret_bytes(raw, SECRET_BYTES, SECRET_URL_BYTES, public, extra_spans)
    secret_violation = secret_violation or violation
    return stored


def protect_junit(raw):
    global secret_violation
    stored, violation = redact_junit_bytes(raw, SECRET_BYTES, SECRET_URL_BYTES, junit_provenance)
    secret_violation = secret_violation or violation
    return stored


def git(folder, *args, data=None):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    proc = subprocess.run(["git", "--no-optional-locks", "-C", str(folder), *args],
                          input=data, capture_output=True, env=env)
    need(proc.returncode == 0, "GIT_COMMAND_FAILED:" + args[0])
    return proc.stdout


def git_identity(folder):
    index = Path(git(folder, "rev-parse", "--path-format=absolute", "--git-path", "index").decode().strip())
    return {
        "head": git(folder, "rev-parse", "HEAD").decode().strip(),
        "index_sha256": sha(index.read_bytes()),
        "entries_sha256": sha(git(folder, "ls-files", "--stage", "-z")),
        "staged_patch_sha256": sha(git(folder, "diff", "--cached", "--binary", "--full-index", "--no-ext-diff")),
    }


def file_hash(path):
    if not path.is_file() or path.is_symlink() or path.is_junction():
        return None
    return sha(path.read_bytes())


def safe_ancestry(path):
    return all(not p.is_symlink() and not p.is_junction() for p in [path, *path.parents])


def candidate_inputs(folder):
    found = {}
    runtime = {".git", ".venv", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
    for directory, dirs, files in os.walk(folder, followlinks=False):
        parent = Path(directory)
        for name in list(dirs):
            p = parent / name
            if (parent == folder and name in runtime) or name == "__pycache__":
                dirs.remove(name)
            elif p.is_symlink() or p.is_junction():
                found[p.relative_to(folder).as_posix()] = "LINK"
                dirs.remove(name)
        for name in files:
            p = parent / name
            found[p.relative_to(folder).as_posix()] = file_hash(p)
    return found


def snapshot(paths):
    return dict(canonical=git_identity(ROOT), candidate=git_identity(candidate),
                manifest_sha256=file_hash(manifest_path),
                candidate_inputs=candidate_inputs(candidate),
                canonical_files={p: file_hash(ROOT / p) for p in paths})


def env_for(name, additions=None):
    env = dict(os.environ)
    # Remove ambient interpreter/pytest redirection; keep only explicit overrides.
    for key in list(env):
        if key.startswith(("PYTHON", "PYTEST", "UV_", "AI_LIFECYCLE_M2_")):
            env.pop(key)
    env.pop("DATABASE_URL", None)
    env.pop("VIRTUAL_ENV", None)
    prefix = WORK / (name + "-pycache")
    prefix.mkdir()
    temp = WORK / (name + "-temp")
    temp.mkdir()
    env.update(PYTHONDONTWRITEBYTECODE="1", PYTHONPYCACHEPREFIX=str(prefix),
               PYTHONNOUSERSITE="1", PYTHONPATH=str(candidate / "src"),
               PYTEST_ADDOPTS="", TEMP=str(temp), TMP=str(temp),
               UV_CACHE_DIR=str(ROOT / ".tmp/uv-cache"),
               UV_PROJECT_ENVIRONMENT=str(candidate / ".venv"), UV_OFFLINE="1")
    if additions:
        env.update(additions)
    need("AI_LIFECYCLE_M2_MIGRATION_OPT_IN" not in env, "MIGRATION_OPT_IN_FORBIDDEN")
    need("AI_LIFECYCLE_M2_CREATED_THIS_RUN" not in env, "MIGRATION_CREATION_PROOF_FORBIDDEN")
    return env, prefix


def record_full_runner(state, code, native_exit_observed):
    # Record the process outcome BEFORE output scanning, hashing or persistence
    # can raise. Overall evidence/verification status remains a separate verdict.
    result.update(full_runner=("PASS" if code == 0 else "FAIL") if state == "COMPLETED" else state,
                  full_runner_state=state, runner_exit_code=code,
                  runner_native_exit_observed=native_exit_observed,
                  runner_observed_at=datetime.datetime.now(datetime.UTC).isoformat())
    if state == "COMPLETED":
        result["runner_completed_at"] = result["runner_observed_at"]
    save("progress.json", result, public={"target": TARGET})


def run(name, command, additions=None, cwd=None, timeout=None, public_stdout=None, public_command=None):
    env, prefix = env_for(name, additions)
    meta = dict(command=command, cwd=str(cwd or candidate),
                started_at=datetime.datetime.now(datetime.UTC).isoformat(),
                migration_opt_in_unset=True, created_this_run_unset=True,
                bytecode_prefix=str(prefix),
                runtime_env={k: env[k] for k in ("PYTHONPATH", "UV_PROJECT_ENVIRONMENT",
                                                "UV_OFFLINE", "PYTEST_ADDOPTS")})
    print("Running:", name, flush=True)
    try:
        proc = subprocess.run(command, cwd=cwd or candidate, env=env,
                              capture_output=True, timeout=timeout)
        raw_out, raw_err, exit_code = proc.stdout, proc.stderr, proc.returncode
        process_state = "COMPLETED"
    except subprocess.TimeoutExpired as exc:
        raw_out, raw_err, exit_code = exc.stdout or b"", exc.stderr or b"", 124
        meta["timeout_seconds"] = timeout
        process_state = "TIMED_OUT"
    except OSError as exc:
        raw_out, raw_err, exit_code = b"", b"", 127
        meta["exception"] = dict(type=type(exc).__name__, winerror=getattr(exc, "winerror", None),
                                 errno=exc.errno)
        process_state = "LAUNCH_FAILED"
    except BaseException:
        if name == "exact-full" and result.get("full_runner") == "STARTED":
            record_full_runner("INTERRUPTED", None, False)
        raise
    if name == "exact-full":
        record_full_runner(process_state, exit_code if process_state == "COMPLETED" else None,
                           process_state == "COMPLETED")
    for stream, raw in (("stdout", raw_out), ("stderr", raw_err)):
        spans = (runner_provenance.aggregate_spans(raw)
                 if name == "exact-full" and stream == "stdout" and runner_provenance is not None else ())
        stored = protect(raw, public=public_stdout if stream == "stdout" else None, extra_spans=spans)
        (OUT / (name + "." + stream + ".bin")).write_bytes(stored)
        meta[stream + "_sha256"] = sha(stored)
        meta[stream + "_raw_bytes_retained"] = stored == raw
    meta.update(native_exit_code=exit_code if process_state == "COMPLETED" else None,
                execution_exit_code=exit_code, process_state=process_state,
                native_exit_observed=process_state == "COMPLETED",
                bytecode_namespace_empty=not any(prefix.iterdir()),
                completed_at=datetime.datetime.now(datetime.UTC).isoformat())
    save(name + ".command.json", meta, public={"command": public_command} if public_command is not None else None)
    need(meta["bytecode_namespace_empty"], "BYTECODE_NAMESPACE_MODIFIED:" + name)
    need(not secret_violation, "SECRET_OUTPUT_DETECTED")
    return exit_code, raw_out, raw_err


def preflight(name, folder, manifest, manifest_pin):
    code, _, _ = run(name, [str(folder / ".venv/Scripts/python.exe"), "-B",
                           str(folder / "scripts/prepare_exact_candidate.py"), "preflight",
                           "--root", str(folder), "--manifest", str(manifest),
                           "--manifest-sha256", manifest_pin,
                           "--report", str(OUT / (name + ".inventory.json"))],
                     additions={"PYTHONPATH": str(folder / "src")}, cwd=folder)
    need(code == 0, "EXACT_CANDIDATE_PREFLIGHT_FAILED")


def check_subject():
    changed = [p for p in BINDING["subjects"]
               if file_hash(ROOT / p) != BINDING["expected_files"][p]["sha256"]]
    save("live-subject-check.json", {"changed": changed, "subject_count": len(BINDING["subjects"])})
    need(not changed, "CANONICAL_SUBJECT_CHANGED_SINCE_HARNESS_PREPARATION")
    need(git_identity(ROOT) == BINDING["canonical_git"], "CANONICAL_GIT_CHANGED_SINCE_PREPARATION")


def assert_candidate_current():
    need(safe_ancestry(candidate) and safe_ancestry(manifest_path), "CANDIDATE_LINKED_ANCESTRY")
    need(file_hash(manifest_path) == pin, "MANIFEST_PIN_MISMATCH")
    manifest = json.loads(manifest_path.read_bytes())
    (OUT / "exact-manifest.json").write_bytes(manifest_path.read_bytes())
    expected = BINDING["expected_files"]
    mismatches = []
    if set(manifest["files"]) != set(expected):
        mismatches.append("selected_path_set")
    for path, entry in expected.items():
        actual = manifest["files"].get(path, {})
        if (file_hash(candidate / path) != entry["sha256"]
                or any(actual.get(k) != entry[k] for k in ("sha256", "size", "mode"))):
            mismatches.append(path)
    save("candidate-subject-check.json", {"mismatches": mismatches, "status": "FAIL" if mismatches else "PASS"})
    need(not mismatches, "CANDIDATE_NOT_CURRENT_SUBJECT:REMATERIALIZE_REQUIRED")
    need(git_identity(candidate)["head"] == BINDING["canonical_git"]["head"], "CANDIDATE_HEAD_MISMATCH")
    save("candidate-identity.json", dict(root=str(candidate), manifest=str(manifest_path),
         manifest_sha256=pin, tree=manifest["tree"], git=git_identity(candidate),
         selected_file_count=len(expected), subject_count=len(BINDING["subjects"])))
    return manifest


def db_preflight():
    code, _, _ = run("docker-version", ["docker", "version", "--format", "{{.Server.Version}}"], timeout=30)
    need(code == 0, "DOCKER_ENGINE_UNAVAILABLE")
    fmt = '{"id":{{json .Id}},"image":{{json .Config.Image}},"project":{{json (index .Config.Labels "com.docker.compose.project")}},"service":{{json (index .Config.Labels "com.docker.compose.service")}},"state":{{json .State.Status}},"health":{{json .State.Health.Status}},"ports":{{json .NetworkSettings.Ports}},"networks":{{json .NetworkSettings.Networks}}}'
    code, stdout, _ = run("docker-identity", ["docker", "inspect", "--format", fmt, CONTAINER], timeout=30)
    need(code == 0, "DOCKER_CONTAINER_INSPECTION_FAILED")
    container = json.loads(stdout)
    need(container["state"] == "running" and container["health"] == "healthy"
         and container["project"] == "ai-lifecycle-framework" and container["service"] == "db"
         and container["image"] == "postgres:17-alpine", "DOCKER_TARGET_IDENTITY_OR_HEALTH_MISMATCH")
    ports = container["ports"].get("5432/tcp", [])
    need({"HostIp": "127.0.0.1", "HostPort": "55432"} in ports, "DOCKER_TARGET_PORT_MISMATCH")
    try:
        with socket.create_connection(("localhost", 55432), timeout=5):
            save("tcp.json", {"reachable": True, "host": "localhost", "port": 55432})
    except OSError as exc:
        save("tcp.json", dict(reachable=False, exception_type=type(exc).__name__,
                             winerror=getattr(exc, "winerror", None), errno=exc.errno))
        raise Stop("TCP_TARGET_UNAVAILABLE") from None
    # This single credential read stays in memory; never log its stdout/stderr.
    credential_format = '{{range .Config.Env}}{{$v := split . "="}}{{if or (eq (index $v 0) "POSTGRES_USER") (eq (index $v 0) "POSTGRES_PASSWORD")}}{{println .}}{{end}}{{end}}'
    proc = subprocess.run(["docker", "inspect", "--format", credential_format, container["id"]],
                          capture_output=True, timeout=30)
    save("credential-access.json", {"source": "fresh validated local container, Config.Env: POSTGRES_USER/POSTGRES_PASSWORD",
         "native_exit_code": proc.returncode, "streams_not_retained": "credentials; memory only"})
    need(proc.returncode == 0, "LOCAL_CREDENTIAL_ACCESS_FAILED")
    credentials = dict(line.split("=", 1) for line in proc.stdout.decode().splitlines() if "=" in line)
    need(bool(credentials.get("POSTGRES_USER")) and bool(credentials.get("POSTGRES_PASSWORD")),
         "LOCAL_CREDENTIAL_CONFIGURATION_MISSING")
    from sqlalchemy.engine import URL
    from urllib.parse import quote, quote_plus
    password = credentials["POSTGRES_PASSWORD"]
    url = URL.create("postgresql+pg8000", username=credentials["POSTGRES_USER"], password=password,
                     host="localhost", port=55432, database="ai_lifecycle_m2_test")
    raw_url = url.render_as_string(hide_password=False)
    for value in (password, quote(password, safe=""), quote_plus(password), raw_url):
        for representation in (value, json.dumps(value, ensure_ascii=True)[1:-1],
                               json.dumps(value, ensure_ascii=False)[1:-1]):
            encoded = [representation.encode("utf-8"), representation.encode("utf-16-le")]
            SECRET_BYTES.extend(encoded)
            if value == raw_url:
                SECRET_URL_BYTES.extend(encoded)
    db_env = dict(DATABASE_URL=raw_url, APP_ENV="test", AI_LIFECYCLE_TEST_DATABASE_TARGET=TARGET)
    # Do not set expected server address until actual SQL identity is observed.
    query = r'''
import ipaddress,json,os,sys
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine,text
from sqlalchemy.engine import make_url
report={"status":"FAIL","migration_opt_in_unset":"AI_LIFECYCLE_M2_MIGRATION_OPT_IN" not in os.environ}
try:
    assert report["migration_opt_in_unset"]
    assert "AI_LIFECYCLE_M2_SERVER_ADDRESS" not in os.environ
    assert os.environ["APP_ENV"]=="test"
    assert os.environ["AI_LIFECYCLE_TEST_DATABASE_TARGET"]=="localhost:55432/ai_lifecycle_m2_test"
    url=make_url(os.environ["DATABASE_URL"])
    assert (url.drivername,url.host,url.port,url.database)==("postgresql+pg8000","localhost",55432,"ai_lifecycle_m2_test") and not url.query
    report["candidate_heads"]=sorted(ScriptDirectory.from_config(Config("alembic.ini")).get_heads())
    engine=create_engine(url,connect_args={"timeout":5})
    try:
        with engine.connect() as conn,conn.begin():
            conn.exec_driver_sql("SET TRANSACTION READ ONLY")
            row=conn.execute(text("SELECT current_database(),host(inet_server_addr()),inet_server_port()")).one()
            report["actual_identity"]={"database":row[0],"server_address":row[1],"server_port":row[2]}
            report["actual_revisions"]=sorted(conn.execute(text("SELECT version_num FROM alembic_version")).scalars())
    finally:
        engine.dispose()
    assert row[0]=="ai_lifecycle_m2_test" and row[2]==5432
    ipaddress.ip_address(row[1])
    assert report["candidate_heads"] and report["actual_revisions"]==report["candidate_heads"]
    report["status"]="PASS"
except Exception as exc:
    report["exception_type"]=type(exc).__name__
    report["message"]="Read-only target/revision preflight failed; credential-bearing exception text omitted"
print(json.dumps(report,indent=2))
sys.exit(0 if report["status"]=="PASS" else 2)
'''
    # Independent constants, never inferred from a credential or captured stdout.
    public_identity = {"actual_identity": {"database": TARGET.split("/", 1)[1]}}
    public_query_command = [python, "-B", "-c", query]
    code, stdout, _ = run("db-readonly-preflight", public_query_command,
                         additions=db_env, timeout=60, public_stdout=public_identity,
                         public_command=public_query_command)
    report = json.loads(stdout) if stdout.strip() else {"status": "FAIL"}
    save("db-identity.json", report, public=public_identity)
    need(code == 0 and report["status"] == "PASS", "DATABASE_PREFLIGHT_FAILED")
    actual_address = ipaddress.ip_address(report["actual_identity"]["server_address"])
    container_addresses = {ipaddress.ip_address(v[k]) for v in container["networks"].values()
                           for k in ("IPAddress", "GlobalIPv6Address") if v.get(k)}
    need(actual_address in container_addresses, "SQL_SERVER_NOT_VALIDATED_DOCKER_TARGET")
    db_env["AI_LIFECYCLE_M2_SERVER_ADDRESS"] = str(actual_address)
    save("database-safety.json", {"APP_ENV": "test", "target": TARGET,
         "server_address": str(actual_address), "address_source": "fresh read-only SQL host(inet_server_addr())",
         "container_address_agreement": True, "migration_opt_in_unset": True,
         "DATABASE_URL_value_omitted": True, "query_overrides": False}, public={"target": TARGET})
    guard = r'''
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/"tests/integration"))
from database_target_guard import create_test_engine
try:
    engine=create_test_engine(connect_args={"timeout":5})
    engine.dispose()
except Exception as exc:
    print(json.dumps({"status":"FAIL","exception_type":type(exc).__name__}))
    sys.exit(2)
print(json.dumps({"status":"PASS","guard":"candidate database_target_guard.create_test_engine"}))
'''
    code, _, _ = run("db-target-guard", [python, "-B", "-c", guard], additions=db_env, timeout=60)
    need(code == 0, "CANDIDATE_DB_GUARD_FAILED")
    result["db_preflight"] = "PASS"
    return db_env


def verify():
    global runner_provenance, junit_provenance
    assert_candidate_current()
    preflight("exact-preflight", candidate, manifest_path, pin)
    # Independently source-pinned test identifiers, frozen before credential access.
    junit_provenance = JUnitProvenance(candidate, json.loads(manifest_path.read_bytes()), JUNIT_REFERENCE)
    # Freeze independent DB-free diagnostic references before reading credentials.
    # This is neither a global path allowlist nor trust in credential-bearing output.
    references = {}
    for mode in ("worktree", "cached"):
        code, stdout, _ = run("public-reference-" + mode,
            [python, "-B", "scripts/check_git_whitespace.py", "--" + mode, "--json"])
        need(code == 0, "PRE_CREDENTIAL_WHITESPACE_REFERENCE_FAILED:" + mode)
        references[mode] = json.loads(stdout)
    # Freeze public provenance while the harness has read no credentials.
    runner_provenance = RunnerProvenance(json.loads(manifest_path.read_bytes()), pin,
        json.loads((OUT / "exact-preflight.inventory.json").read_bytes()), TARGET, references)
    code, _, _ = run("governance", [python, "-B", "scripts/check_agent_state.py"])
    need(code == 0, "CANDIDATE_GOVERNANCE_FAILED")
    db_env = db_preflight()
    # Recheck gates immediately before allowing any test fixture writes.
    check_subject()
    need(snapshot(paths) == before, "PRE_RUN_PRESERVATION_MISMATCH")
    junit = OUT / "full-pytest.xml"
    pytest_temp = WORK / "full-pytest"
    db_env["PYTEST_ADDOPTS"] = '--junitxml="' + str(junit) + '" --basetemp="' + str(pytest_temp) + '"'
    save("pytest-observation.json", {"PYTEST_ADDOPTS": db_env["PYTEST_ADDOPTS"],
                                   "selection_filters": [], "full_suite": True})
    result.update(full_runner="STARTED", full_runner_state="RUNNING",
                  runner_native_exit_observed=False)
    save("progress.json", result, public={"target": TARGET})
    command = ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               str(candidate / "scripts/verify.ps1"),
               "-DevelopmentTestDatabaseTarget", TARGET,
               "-ExactCandidateManifest", str(manifest_path),
               "-ExactCandidateManifestSha256", pin]
    # This command is assembled only from pinned paths, manifest hash and TARGET;
    # credentials are passed exclusively through the separate child environment.
    code, _, _ = run("exact-full", command, additions=db_env, public_command=command)
    # run() already recorded the observed subprocess outcome before scanning.
    # Always classify JUnit if present, including after a nonzero runner result.
    native_names = {
        ("tests.unit.test_agent_state", "test_symlink_escape"),
        ("tests.unit.test_git_whitespace", "test_worktree_symlink_and_directory_rejected"),
        ("tests.unit.test_git_whitespace", "test_actual_worktree_junction_rejected"),
        ("tests.unit.test_review_snapshot", "test_actual_archive_junction_rejected"),
        ("tests.unit.test_review_snapshot", "test_actual_archive_symlink_rejected"),
    }
    native_cases, skipped, failed = [], [], []
    if junit.is_file():
        for case in ET.fromstring(junit.read_bytes()).iter("testcase"):
            key = (case.get("classname"), case.get("name"))
            status = "SKIPPED" if case.find("skipped") is not None else (
                "FAIL" if case.find("failure") is not None or case.find("error") is not None else "PASS")
            item = dict(classname=key[0], name=key[1], status=status)
            if key in native_names:
                native_cases.append(item)
            if status == "SKIPPED":
                skipped.append(item)
            if status == "FAIL":
                failed.append(item)
    native_pass = (len(native_cases) == 5
                   and {(c["classname"], c["name"]) for c in native_cases} == native_names
                   and all(c["status"] == "PASS" for c in native_cases))
    # Only the intentionally unauthorized destructive migration scenario may skip.
    unexpected_skips = [c for c in skipped if (c["classname"], c["name"]) != (
        "tests.integration.test_preprocessing_migrations", "test_disposable_migration_parity_preservation_roundtrip")]
    save("pytest-assessment.json", dict(native_cases=native_cases, five_native_pass=native_pass,
         skipped=skipped, unexpected_skips=unexpected_skips, failures=failed))
    result["five_native_pass"] = native_pass
    need(code == 0, "FULL_RUNNER_FAILED")
    need(junit.is_file() and native_pass, "NATIVE_COVERAGE_MISSING_OR_SKIPPED")
    need(not unexpected_skips and not failed, "UNEXPECTED_TEST_SKIP_OR_FAILURE")
    fresh = set(candidate.parent.glob("run-*")) - original_runs
    need(len(fresh) == 1, "RUNNER_EVIDENCE_DIRECTORY_AMBIGUOUS_OR_MISSING")
    runner_folder = next(iter(fresh))
    for name in ("before.json", "after.json"):
        inventory = json.loads((runner_folder / name).read_bytes())
        need(inventory["status"] == "PASS" and inventory["exit_code"] == 0
             and inventory["manifest_sha256"] == pin, "RUNNER_INVENTORY_NOT_PASS:" + name)
    required = {"Exact-candidate-preflight", "Ruff-lint", "Ruff-format", "Mypy",
                "Alembic-heads", "Database-target-safety", "Alembic-current",
                "Pytest-full-suite", "Alembic-metadata", "Working-tree-whitespace-policy",
                "Index-whitespace-policy", "Exact-candidate-postflight"}
    records = {}
    for p in runner_folder.glob("[0-9][0-9]-*.json"):
        records[p.stem[3:]] = json.loads(p.read_bytes().decode("utf-8-sig"))
    need(set(records) == required, "REQUIRED_RUNNER_COMMAND_RECORDS_MISSING")
    need(all(v["exit_code"] == 0 and v["native_exit_code"] == 0 for v in records.values()),
         "REQUIRED_RUNNER_COMMAND_FAILED")
    for p in runner_folder.glob("[0-9][0-9]-*.json"):
        record = records[p.stem[3:]]
        need(file_hash(p.with_suffix(".log")) == record["log_sha256"].lower(), "RUNNER_LOG_HASH_MISMATCH")
    result["status"] = "PASS"


def rematerialize():
    need(candidate == OLD and pin == BINDING["old_manifest_sha256"], "REMATERIALIZATION_BASE_OVERRIDE_FORBIDDEN")
    need(file_hash(manifest_path) == pin, "OLD_MANIFEST_PIN_MISMATCH")
    old_manifest = json.loads(manifest_path.read_bytes())
    need(git_identity(OLD) == BINDING["old_candidate_git"], "OLD_CANDIDATE_GIT_DRIFT")
    need(all(file_hash(OLD / p) == v["sha256"] for p, v in old_manifest["files"].items()),
         "OLD_CANDIDATE_BYTE_DRIFT")
    source = ROOT / ".tmp/iso-typing-20261020/authorized-source"
    need(safe_ancestry(source), "OLD_SOURCE_LINKED")
    source_identity = git_identity(source)
    need(source_identity["head"] == BINDING["canonical_git"]["head"]
         and source_identity["entries_sha256"] == BINDING["old_candidate_git"]["entries_sha256"],
         "RETAINED_AUTHORIZED_SOURCE_DRIFT")
    source_before = source_identity
    helper = str(ROOT / "scripts/prepare_exact_candidate.py")
    seed = WORK / "selection-seed"
    code, _, _ = run("prepare-seed", [python, "-B", helper, "prepare",
                                    "--source", str(source), "--destination", str(seed)])
    need(code == 0, "CANONICAL_SEED_PREPARATION_FAILED")
    seed_repo = seed / "repo"
    need(seed_repo.resolve().is_relative_to(WORK.resolve()), "DISPOSABLE_SOURCE_OUT_OF_BOUNDS")
    staged_paths = []
    for path in BINDING["subjects"]:
        expected = BINDING["expected_files"][path]
        raw = (ROOT / path).read_bytes()
        need(sha(raw) == expected["sha256"], "CONCURRENT_SUBJECT_DRIFT:" + path)
        if sha((seed_repo / path).read_bytes()) == expected["sha256"]:
            continue
        (seed_repo / path).write_bytes(raw)
        blob = git(seed_repo, "hash-object", "-w", "--stdin", data=raw).decode().strip()
        # Only this newly owned disposable index is mutated.
        git(seed_repo, "update-index", "--add", "--cacheinfo", expected["mode"] + "," + blob + "," + path)
        staged_paths.append(path)
    save("disposable-selection.json", dict(root=str(seed_repo), staged_paths=staged_paths,
         recipe=BINDING["selection_recipe"], canonical_index_touched=False))
    final_envelope = WORK / "exact-candidate"
    code, _, _ = run("prepare-final", [python, "-B", helper, "prepare",
                                     "--source", str(seed_repo), "--destination", str(final_envelope)])
    need(code == 0, "CANONICAL_FINAL_PREPARATION_FAILED")
    new_repo = final_envelope / "repo"
    new_manifest = json.loads((final_envelope / "manifest.json").read_bytes())
    expected = BINDING["expected_files"]
    need(set(new_manifest["files"]) == set(expected)
         and all(file_hash(new_repo / p) == v["sha256"]
                 and all(new_manifest["files"][p][k] == v[k] for k in ("mode", "sha256", "size"))
                 for p, v in expected.items()), "REMATERIALIZED_SELECTION_MISMATCH")
    runtime = OLD / ".venv"
    need(safe_ancestry(runtime), "RUNTIME_LINKED")
    for directory, dirs, files in os.walk(runtime, followlinks=False):
        need(all(not (Path(directory) / n).is_symlink() and not (Path(directory) / n).is_junction()
                 for n in [*dirs, *files]), "LINKED_DEPENDENCY_RUNTIME")
    shutil.copytree(runtime, new_repo / ".venv")
    new_pin = sha((final_envelope / "manifest.json").read_bytes())
    # The helper executes from the new candidate; no checkout or install is used.
    preflight("new-exact-preflight", new_repo, final_envelope / "manifest.json", new_pin)
    need(git_identity(source) == source_before, "RETAINED_SOURCE_PRESERVATION_MISMATCH")
    (OUT / "new-exact-manifest.json").write_bytes((final_envelope / "manifest.json").read_bytes())
    save("new-candidate.json", dict(root=str(new_repo), manifest=str(final_envelope / "manifest.json"),
         manifest_sha256=new_pin, tree=new_manifest["tree"], git=git_identity(new_repo),
         dependency_runtime="byte copy of separately trusted existing candidate .venv; no install",
         python_sha256=file_hash(new_repo / ".venv/Scripts/python.exe")))
    result.update(status="PASS", preparation_only=True, new_candidate=str(new_repo),
                  manifest_sha256=new_pin, tree=new_manifest["tree"])


paths = sorted({p.decode() for p in git(ROOT, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split(b"\0")
                if p and not p.decode().startswith(OUT.relative_to(ROOT).as_posix() + "/")})
before = None
try:
    need(os.name == "nt" and bool(ctypes.windll.shell32.IsUserAnAdmin()), "HOST_ADMINISTRATOR_REQUIRED")
    need(MODE in {"verify", "rematerialize"}, "UNSUPPORTED_MODE")
    before = snapshot(paths)
    save("before.json", before)
    save("host-context.json", dict(administrator=bool(ctypes.windll.shell32.IsUserAnAdmin()),
                                  interpreter=sys.executable, python_version=sys.version,
                                  self_elevation=False))
    (OUT / "operator-harness.ps1").write_bytes(Path(SELF).read_bytes())
    save("selection-binding.json", BINDING)
    print("Evidence:", OUT, flush=True)
    check_subject()
    if MODE == "verify":
        verify()
    else:
        rematerialize()
except BaseException as exc:
    if result.get("full_runner") == "STARTED":
        result.update(full_runner="OUTCOME_UNKNOWN", full_runner_state="OUTCOME_UNKNOWN",
                      runner_native_exit_observed=False)
    result["status"] = "FAIL" if result.get("full_runner") != "NOT RUN" else "BLOCKED"
    result["stop"] = {"type": type(exc).__name__, "code": str(exc) if isinstance(exc, Stop) else
                      "UNEXPECTED_ERROR_DETAILS_WITHHELD"}
    # Never print exception/traceback text that might carry a URL/password.
finally:
    # Retain the runner's per-command records and before/after reports, also on FAIL.
    try:
        runner_dirs = sorted(set(candidate.parent.glob("run-*")) - original_runs)
        result["runner_directories"] = [str(p) for p in runner_dirs]
        for folder in runner_dirs:
            dest = OUT / folder.name
            dest.mkdir()
            for p in folder.iterdir():
                if p.is_file():
                    raw = p.read_bytes()
                    spans = runner_provenance.artifact_spans(p.name, raw) if runner_provenance is not None else ()
                    stored = protect(raw, extra_spans=spans)
                    if stored != raw:
                        # Prevent retaining a credential in the runner's own output artifact.
                        p.write_bytes(stored)
                    (dest / p.name).write_bytes(stored)
        if (OUT / "full-pytest.xml").is_file():
            p = OUT / "full-pytest.xml"
            p.write_bytes(protect_junit(p.read_bytes()))
        if before is not None:
            after = snapshot(paths)
            # Only pre-credential snapshot keys/values at their original JSON paths
            # are public provenance; new or changed values are scanned strictly.
            save("after.json", after, public=before)
            checks = {k: before[k] == after[k] for k in before}
            save("preservation.json", dict(checks=checks, status="PASS" if all(checks.values()) else "FAIL"))
            if not all(checks.values()):
                result.update(status="FAIL", preservation="FAIL")
            else:
                result["preservation"] = "PASS"
        else:
            result.update(status="BLOCKED", preservation="NOT_ESTABLISHED")
        if secret_violation:
            result.update(status="FAIL", secret_output_detected=True,
                          raw_evidence_complete=False)
        else:
            result["raw_evidence_complete"] = True
    except BaseException as exc:
        result.update(status="FAIL", evidence_finalization_error=type(exc).__name__)
    # Scan before deciding final status, including finalization-only violations.
    stored_result = protect((json.dumps(result, indent=2) + "\n").encode(), public={"target": TARGET})
    if secret_violation:
        result.update(status="FAIL", secret_output_detected=True, raw_evidence_complete=False)
        stored_result = protect((json.dumps(result, indent=2) + "\n").encode(), public={"target": TARGET})
    (OUT / "result.json").write_bytes(stored_result)
    sums = [sha(p.read_bytes()) + "  " + p.relative_to(OUT).as_posix()
            for p in sorted(OUT.rglob("*")) if p.is_file() and p.name != "SHA256SUMS.txt"]
    (OUT / "SHA256SUMS.txt").write_text("\n".join(sums) + "\n", encoding="ascii")
    sys.stdout.buffer.write(stored_result)
    sys.stdout.buffer.flush()
sys.exit(0 if result["status"] == "PASS" else 2)
