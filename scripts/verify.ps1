# Windows PowerShell 5.1: & .\scripts\verify.ps1
# Database checks require -DevelopmentTestDatabaseTarget 'host:port/database'.
# Uses the existing uv environment only; no synchronization or schema/Git mutations.
[CmdletBinding()]
param(
    [string]$DevelopmentTestDatabaseTarget,
    [string]$ExactCandidateManifest,
    [string]$ExactCandidateManifestSha256
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$taskRepositoryRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$script:VerificationExitCode = 0
$script:VerificationResults = [Collections.Generic.List[object]]::new()
$script:ExactEvidenceDirectory = $null
$taskExactPreflightAttempted = $false

function Add-Result {
    param([string]$Name, [string]$Status, [int]$Code, [string]$Detail)
    $script:VerificationResults.Add([pscustomobject]@{
        Check = $Name; Status = $Status; ExitCode = $Code; Detail = $Detail
    })
    if ($Code -ne 0 -and $script:VerificationExitCode -eq 0) {
        $script:VerificationExitCode = $Code
    }
}

function Invoke-Check {
    param(
        [string]$Name, [string]$Executable, [string[]]$Arguments,
        [string]$CommandLabel
    )
    if (-not $CommandLabel) { $CommandLabel = "$Executable $($Arguments -join ' ')" }
    Write-Host "Running: $CommandLabel"
    $taskOutput = @()
    $taskCode = 127
    $taskNativeCode = 127
    $taskBytecodePrefix = $null
    $taskPreviousPrefix = [Environment]::GetEnvironmentVariable('PYTHONPYCACHEPREFIX', 'Process')
    $taskPreviousNoBytecode = [Environment]::GetEnvironmentVariable('PYTHONDONTWRITEBYTECODE', 'Process')
    $taskPreviousErrorAction = $ErrorActionPreference
    try {
        if ($script:ExactEvidenceDirectory) {
            # -B only disables writes. An unused namespace also prevents reads
            # of stale adjacent/ambient pyc files, including preflight imports.
            # Every native check gets its own namespace, inherited by children.
            $taskBytecodePrefix = Join-Path $script:ExactEvidenceDirectory ('python-cache-' + [Guid]::NewGuid().ToString('N'))
            $null = New-Item -ItemType Directory -Path $taskBytecodePrefix
            $env:PYTHONPYCACHEPREFIX = $taskBytecodePrefix
            $env:PYTHONDONTWRITEBYTECODE = '1'
        }
        # Windows PowerShell 5.1 wraps redirected stderr in ErrorRecords. Only the
        # native exit code decides PASS/FAIL; harmless stderr diagnostics can pass.
        $ErrorActionPreference = 'Continue'
        $global:LASTEXITCODE = 127
        $taskOutput = @(& $Executable @Arguments 2>&1)
        $taskCode = $LASTEXITCODE
        $taskNativeCode = $taskCode
    }
    catch {
        $taskOutput = @($_)
    }
    finally {
        $ErrorActionPreference = $taskPreviousErrorAction
        [Environment]::SetEnvironmentVariable('PYTHONPYCACHEPREFIX', $taskPreviousPrefix, 'Process')
        [Environment]::SetEnvironmentVariable('PYTHONDONTWRITEBYTECODE', $taskPreviousNoBytecode, 'Process')
    }
    if ($taskBytecodePrefix) {
        $taskCache = Get-Item -LiteralPath $taskBytecodePrefix -Force
        if (($taskCache.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
            @(Get-ChildItem -LiteralPath $taskBytecodePrefix -Force).Count -ne 0) {
            $taskOutput += 'FAIL: isolated bytecode namespace was modified; evidence retained.'
            if ($taskCode -eq 0) { $taskCode = 2 }
        }
    }
    foreach ($taskLine in $taskOutput) { Write-Host $taskLine }
    $taskStatus = if ($taskCode -eq 0) { 'PASS' } else { 'FAIL' }
    Add-Result $Name $taskStatus $taskCode $CommandLabel
    if ($script:ExactEvidenceDirectory) {
        $taskLogName = ('{0:D2}-{1}' -f $script:VerificationResults.Count, ($Name -replace '[^A-Za-z0-9]', '-'))
        $taskLogPath = Join-Path $script:ExactEvidenceDirectory ($taskLogName + '.log')
        [IO.File]::WriteAllLines($taskLogPath, [string[]]$taskOutput, [Text.UTF8Encoding]::new($false))
        [ordered]@{
            command = $CommandLabel; exit_code = $taskCode
            native_exit_code = $taskNativeCode; bytecode_prefix = $taskBytecodePrefix
            log_sha256 = (Get-FileHash -LiteralPath $taskLogPath -Algorithm SHA256).Hash
        } | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $script:ExactEvidenceDirectory ($taskLogName + '.json')) -Encoding ASCII
    }
    return [pscustomobject]@{ ExitCode = $taskCode; Output = $taskOutput }
}

function Get-Revisions {
    param([object[]]$OutputLines)
    foreach ($taskLine in $OutputLines) {
        if ([string]$taskLine -match '^([0-9a-f]+)(?:\s|$)') { $Matches[1] }
    }
}

Push-Location -LiteralPath $taskRepositoryRoot
try {
    Write-Host "Repository: $taskRepositoryRoot"
    Write-Host 'Verification scope: ordinary working tree (unless exact preflight passes below).'
    $taskPrerequisitesReady = $true
    foreach ($taskTool in @('uv', 'git')) {
        if (-not (Get-Command $taskTool -CommandType Application -ErrorAction SilentlyContinue)) {
            Add-Result "Tool $taskTool" 'FAIL' 127 'Required tool is unavailable; nothing installed.'
            $taskPrerequisitesReady = $false
        }
    }
    if (-not (Test-Path -LiteralPath '.venv/Scripts/python.exe')) {
        Add-Result 'Existing uv environment' 'FAIL' 127 '.venv is missing; nothing synchronized.'
        $taskPrerequisitesReady = $false
    }
    if ($ExactCandidateManifest -or $ExactCandidateManifestSha256) {
        if (-not $ExactCandidateManifest -or $ExactCandidateManifestSha256 -notmatch '^[0-9a-fA-F]{64}$') {
            Add-Result 'Exact candidate preflight' 'FAIL' 2 'Both manifest path and externally pinned SHA-256 are required.'
            $taskPrerequisitesReady = $false
        }
        elseif ($taskPrerequisitesReady) {
            $ExactCandidateManifest = [IO.Path]::GetFullPath($ExactCandidateManifest)
            $taskEnvelope = Split-Path -Parent $ExactCandidateManifest
            $script:ExactEvidenceDirectory = Join-Path $taskEnvelope ('run-' + [Guid]::NewGuid().ToString('N'))
            $null = New-Item -ItemType Directory -Path $script:ExactEvidenceDirectory
            $taskExactPreflightAttempted = $true
            $taskPreflight = Invoke-Check 'Exact candidate preflight' '.venv/Scripts/python.exe' @(
                '-B', 'scripts/prepare_exact_candidate.py', 'preflight', '--root', $taskRepositoryRoot,
                '--manifest', $ExactCandidateManifest, '--manifest-sha256', $ExactCandidateManifestSha256,
                '--report', (Join-Path $script:ExactEvidenceDirectory 'before.json')
            )
            $taskPrerequisitesReady = $taskPreflight.ExitCode -eq 0
            if ($taskPrerequisitesReady) { Write-Host 'Verification scope: byte-exact selected candidate; preflight PASS.' }
        }
    }
    if ($taskPrerequisitesReady) {
        # --no-sync preserves the existing environment and lockfile/dependencies.
        $null = Invoke-Check 'Ruff lint' 'uv' @('run', '--no-sync', 'ruff', 'check', '.')
        $null = Invoke-Check 'Ruff format' 'uv' @('run', '--no-sync', 'ruff', 'format', '--check', '.')
        $null = Invoke-Check 'Mypy' 'uv' @('run', '--no-sync', 'mypy', 'src', 'migrations', 'tests')
        $taskHeads = Invoke-Check 'Alembic heads' 'uv' @('run', '--no-sync', 'alembic', 'heads')
        # Read exactly the same Settings/.env/environment precedence as pytest,
        # without creating an engine or opening a connection. No URL is printed.
        $taskDatabaseSafetyCode = @'
import re
import sys
from ai_lifecycle.infrastructure.config import get_settings
from sqlalchemy.engine import make_url

def reject(message):
    print('Database target safety: ' + message)
    sys.exit(2)

try:
    settings = get_settings()
    url = make_url(settings.database_url or '')
    host = (url.host or '').lower()
    port = 5432 if url.port is None else url.port
    database = url.database or ''
except Exception:
    reject('configuration could not be safely read; no connection attempted')

permission = sys.argv[1] if len(sys.argv) > 1 else ''
if not permission:
    reject('explicit -DevelopmentTestDatabaseTarget permission is required')
if 'app_env' not in settings.model_fields_set or settings.app_env not in {'development', 'test'}:
    reject('APP_ENV must explicitly designate development or test')
if url.drivername != 'postgresql+pg8000' or url.query:
    reject('require the repository PostgreSQL driver with no URL query overrides')
if host not in {'localhost', '127.0.0.1', '::1'} or not 1 <= port <= 65535:
    reject('only an explicitly permitted loopback PostgreSQL target is supported')
if not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_-]*', database):
    reject('database identity is missing or unsupported')
target = ('[' + host + ']' if ':' in host else host) + ':' + str(port) + '/' + database
if permission != target:
    reject('configured identity does not match the explicit development/test permission')
print('Permitted development/test target: ' + target)
'@
        $taskSafety = Invoke-Check 'Database target safety' '.venv/Scripts/python.exe' @(
            '-c', $taskDatabaseSafetyCode, [string]$DevelopmentTestDatabaseTarget
        ) 'Existing Python environment (configuration-only target safety check)'
        $taskCurrent = $null
        if ($taskSafety.ExitCode -eq 0) {
            $taskCurrent = Invoke-Check 'Alembic current' 'uv' @('run', '--no-sync', 'alembic', 'current')
        }
        else {
            Add-Result 'Alembic current' 'SKIPPED' 0 'Database target permission/safety rejected; no connection attempted.'
        }
        $taskMigrationAgreementPassed = $false
        if ($null -ne $taskCurrent -and $taskHeads.ExitCode -eq 0 -and $taskCurrent.ExitCode -eq 0) {
            $taskHeadRevisions = @(Get-Revisions $taskHeads.Output | Sort-Object -Unique)
            $taskCurrentRevisions = @(Get-Revisions $taskCurrent.Output | Sort-Object -Unique)
            $taskAgree = $taskHeadRevisions.Count -gt 0 -and $taskCurrentRevisions.Count -gt 0
            if ($taskAgree) {
                $taskAgree = @(Compare-Object $taskHeadRevisions $taskCurrentRevisions).Count -eq 0
            }
            $taskDetail = "current=[$($taskCurrentRevisions -join ',')]; heads=[$($taskHeadRevisions -join ',')]"
            if ($taskAgree) {
                Add-Result 'Migration agreement' 'PASS' 0 $taskDetail
                $taskMigrationAgreementPassed = $true
                Write-Host "Alembic current and head agree: $taskDetail"
            }
            else {
                Add-Result 'Migration agreement' 'FAIL' 1 $taskDetail
                Write-Host "Alembic current and head disagree: $taskDetail"
            }
        }
        else {
            Add-Result 'Migration agreement' 'SKIPPED' 0 'Cannot determine agreement; revision read failed.'
        }
        if ($taskSafety.ExitCode -eq 0 -and $taskHeads.ExitCode -eq 0 -and
            $null -ne $taskCurrent -and $taskCurrent.ExitCode -eq 0 -and
            $taskMigrationAgreementPassed) {
            $null = Invoke-Check 'Pytest full suite' 'uv' @('run', '--no-sync', 'python', '-m', 'pytest', '-q', '--tb=short')
            $null = Invoke-Check 'Alembic metadata' 'uv' @('run', '--no-sync', 'alembic', 'check')
        }
        else {
            Write-Host 'Database safety/revision preflight failed; no database setup performed.'
            Add-Result 'Pytest full suite' 'SKIPPED' 0 'Database target safety, revision reads, and migration agreement must all PASS.'
            Add-Result 'Alembic metadata' 'SKIPPED' 0 'Database target safety, revision reads, and migration agreement must all PASS.'
        }
        # GOV-WS-001 policy adopted in the canonical plan (2026-10-17).
        # The gate retains raw diagnostics and exits; only policy exits aggregate.
        # Do not invoke unguarded raw diff separately (attributes/filters may run).
        $taskWorktreeGateArguments = @(
            '-B', 'scripts/check_git_whitespace.py', '--worktree'
        )
        $taskCachedGateArguments = @(
            '-B', 'scripts/check_git_whitespace.py', '--cached'
        )
        if ($script:ExactEvidenceDirectory) {
            # Structured logs retain native diagnostic bytes in base64, even
            # through Windows PowerShell 5.1 redirection or a narrow code page.
            $taskWorktreeGateArguments += '--json'
            $taskCachedGateArguments += '--json'
        }
        $null = Invoke-Check 'Working-tree whitespace policy' '.venv/Scripts/python.exe' $taskWorktreeGateArguments
        $null = Invoke-Check 'Index whitespace policy' '.venv/Scripts/python.exe' $taskCachedGateArguments
    }
    else {
        Add-Result 'Standard checks' 'SKIPPED' 0 'Prerequisite tool/environment failure; see FAIL entries.'
    }
}
catch {
    Write-Host $_
    Add-Result 'Verification runner' 'FAIL' 1 $_.Exception.Message
}
finally {
    try {
        if ($taskExactPreflightAttempted) {
            $null = Invoke-Check 'Exact candidate postflight' '.venv/Scripts/python.exe' @(
                '-B', 'scripts/prepare_exact_candidate.py', 'preflight', '--root', $taskRepositoryRoot,
                '--manifest', $ExactCandidateManifest, '--manifest-sha256', $ExactCandidateManifestSha256,
                '--report', (Join-Path $script:ExactEvidenceDirectory 'after.json')
            )
        }
    }
    catch { Add-Result 'Exact candidate evidence' 'FAIL' 2 $_.Exception.Message }
    finally { Pop-Location }
}

$script:VerificationResults | Format-Table -AutoSize -Wrap | Out-Host
if ($script:VerificationExitCode -eq 0 -and
    @($script:VerificationResults | Where-Object { $_.Status -ne 'PASS' }).Count -eq 0) {
    Write-Host 'Overall: PASS'
}
else {
    if ($script:VerificationExitCode -eq 0) { $script:VerificationExitCode = 1 }
    Write-Host "Overall: FAIL (exit $script:VerificationExitCode); required checks failed or were skipped."
}
exit $script:VerificationExitCode
