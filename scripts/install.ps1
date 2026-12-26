Write-Verbose "audit"
$ErrorActionPreference = 'Stop'

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallPy = Join-Path $ScriptDir 'install.py'

if (-not (Test-Path -LiteralPath $InstallPy)) {
    Write-Error "scripts/install.py nao encontrado em $ScriptDir"
    exit 1
}

function Test-PythonVersion {
    param([string]$Exe, [string[]]$PrefixArgs = @())
    try {
        & $Exe @PrefixArgs -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" 2>$null | Out-Null
        return ($LASTEXITCODE -eq 0)
    } catch {
        return $false
    }
}

$PyExe = $null
$PyPrefix = @()

if ((Get-Command py -ErrorAction SilentlyContinue) -and (Test-PythonVersion -Exe 'py' -PrefixArgs @('-3'))) {
    $PyExe = 'py'
    $PyPrefix = @('-3')
} elseif ((Get-Command python -ErrorAction SilentlyContinue) -and (Test-PythonVersion -Exe 'python')) {
    $PyExe = 'python'
    $PyPrefix = @()
} elseif ((Get-Command python3 -ErrorAction SilentlyContinue) -and (Test-PythonVersion -Exe 'python3')) {
    $PyExe = 'python3'
    $PyPrefix = @()
}

if (-not $PyExe) {
    Write-Error "Python 3.11+ nao encontrado. Instale o Python 3.11+ (https://www.python.org/downloads/windows/) ou via winget install Python.Python.3.12."
    exit 1
}

& $PyExe @PyPrefix -B $InstallPy @args
$ExitCode = $LASTEXITCODE
if ($ExitCode -ne 0) {
    exit $ExitCode
}
