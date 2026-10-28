$ErrorActionPreference = 'Stop'
$env:PSModulePath = Join-Path $PSHOME 'Modules'
$taskWork = 'E:\source\repos\ai-lifecycle-framework\.tmp\wp-pub01-host-20261026T070906Z-39ac97c1'
$taskOut = 'E:\source\repos\ai-lifecycle-framework\docs\verification-evidence\WP-PUB-01\host-20261026T070906Z-39ac97c1'
$taskIdentity = [Security.Principal.WindowsIdentity]::GetCurrent()
$taskPrincipal = New-Object Security.Principal.WindowsPrincipal($taskIdentity)
$taskReport = [ordered]@{ administrator = $taskPrincipal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator); symlink_created = $false; security_settings_changed = $false }
try {
    $taskTarget = Join-Path $taskWork 'native-link-target'
    $taskLink = Join-Path $taskWork 'native-link-probe'
    New-Item -ItemType Directory -Path $taskTarget | Out-Null
    New-Item -ItemType SymbolicLink -Path $taskLink -Target $taskTarget | Out-Null
    $taskReport.symlink_created = $true
}
catch { $taskReport.error_type = $_.Exception.GetType().Name }
$taskReport | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $taskOut 'native-probe.json') -Encoding ASCII
