# Windows PowerShell 5.1: & .\scripts\verify.ps1
# Database checks require -DevelopmentTestDatabaseTarget 'host:port/database'.
# Uses the existing uv environment only; no synchronization or schema/Git mutations.
[CmdletBinding()]
param([string]$DevelopmentTestDatabaseTarget)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$taskRepositoryRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
$script:VerificationExitCode = 0
$script:VerificationResults = [Collections.Generic.List[object]]::new()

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
    $taskPreviousErrorAction = $ErrorActionPreference
    try {
        # Windows PowerShell 5.1 wraps redirected stderr in ErrorRecords. Only the
        # native exit code decides PASS/FAIL; harmless stderr diagnostics can pass.
        $ErrorActionPreference = 'Continue'
        $global:LASTEXITCODE = 127
        $taskOutput = @(& $Executable @Arguments 2>&1)
        $taskCode = $LASTEXITCODE
    }
    catch {
        $taskOutput = @($_)
    }
    finally {
        $ErrorActionPreference = $taskPreviousErrorAction
    }
    foreach ($taskLine in $taskOutput) { Write-Host $taskLine }
    $taskStatus = if ($taskCode -eq 0) { 'PASS' } else { 'FAIL' }
    Add-Result $Name $taskStatus $taskCode $CommandLabel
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
        $null = Invoke-Check 'Working-tree whitespace policy' '.venv/Scripts/python.exe' @(
            '-B', 'scripts/check_git_whitespace.py', '--worktree'
        )
        $null = Invoke-Check 'Index whitespace policy' '.venv/Scripts/python.exe' @(
            '-B', 'scripts/check_git_whitespace.py', '--cached'
        )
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
    Pop-Location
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
