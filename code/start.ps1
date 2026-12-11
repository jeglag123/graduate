[CmdletBinding()]
param(
    [switch]$ServeBuilt,
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$codeRoot = $PSScriptRoot
$frontendDir = Join-Path $codeRoot "frontend"
$runtimeDir = Join-Path $codeRoot ".runtime"
$backendLog = Join-Path $runtimeDir "backend.stdout.log"
$backendErrorLog = Join-Path $runtimeDir "backend.stderr.log"
$distIndex = Join-Path $codeRoot "web\static\dist\index.html"

function Show-NetworkGuidance {
    Write-Host ""
    Write-Host "网络提示：" -ForegroundColor Yellow
    Write-Host "  WinError 10013 表示当前环境限制了套接字访问。"
    Write-Host "  请把项目放在允许本地应用访问网络的非受限环境中运行。"
    Write-Host "  离线演示使用仓库内 fixture，不访问外部学术 API；应用启动后始终可用。"
    Write-Host ""
}

function Assert-Command {
    param(
        [string]$Name,
        [string]$InstallHint
    )
    $command = Get-Command $Name -ErrorAction SilentlyContinue
    if ($null -eq $command) {
        throw "未找到 $Name。$InstallHint"
    }
    return $command
}

$python = Assert-Command -Name "python" -InstallHint "请安装 Python 3.11+ 并加入 PATH。"

if ($ServeBuilt) {
    if (-not (Test-Path -LiteralPath $distIndex -PathType Leaf)) {
        throw "尚未构建前端。请先运行：cd frontend; npm install; npm run build"
    }
    Write-Host "文脉 Research Atlas"
    Write-Host "生产模式：http://127.0.0.1:8000"
    Write-Host "FastAPI 将直接服务 web/static/dist。"
    Show-NetworkGuidance
    & $python.Source -m uvicorn web.app:app --host 127.0.0.1 --port 8000
    exit $LASTEXITCODE
}

$npm = Assert-Command -Name "npm.cmd" -InstallHint "请安装 Node.js 22+ 并加入 PATH。"
New-Item -ItemType Directory -Force -Path $runtimeDir | Out-Null

$nodeModules = Join-Path $frontendDir "node_modules"
if (-not (Test-Path -LiteralPath $nodeModules -PathType Container)) {
    if ($SkipInstall) {
        throw "frontend/node_modules 不存在。请先运行 npm install，或去掉 -SkipInstall。"
    }
    Write-Host "首次运行，正在安装前端依赖……"
    Push-Location $frontendDir
    try {
        & $npm.Source install
        if ($LASTEXITCODE -ne 0) {
            throw "npm install 失败。"
        }
    }
    finally {
        Pop-Location
    }
}

$backendWasRunning = $false
try {
    $health = Invoke-RestMethod `
        -Uri "http://127.0.0.1:8000/api/health" `
        -TimeoutSec 2
    $backendWasRunning = $health.status -eq "ok"
}
catch {
    $backendWasRunning = $false
}

$backendProcess = $null
if (-not $backendWasRunning) {
    $backendProcess = Start-Process `
        -FilePath $python.Source `
        -ArgumentList @(
            "-m",
            "uvicorn",
            "web.app:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000"
        ) `
        -WorkingDirectory $codeRoot `
        -RedirectStandardOutput $backendLog `
        -RedirectStandardError $backendErrorLog `
        -WindowStyle Hidden `
        -PassThru

    Start-Sleep -Milliseconds 900
    if ($backendProcess.HasExited) {
        $combinedLog = @()
        if (Test-Path -LiteralPath $backendLog) {
            $combinedLog += Get-Content -LiteralPath $backendLog -Raw
        }
        if (Test-Path -LiteralPath $backendErrorLog) {
            $combinedLog += Get-Content -LiteralPath $backendErrorLog -Raw
        }
        $backendOutput = $combinedLog -join "`n"
        if ($backendOutput -match "10013|access permissions") {
            Show-NetworkGuidance
        }
        throw "后端启动失败。日志：$backendErrorLog"
    }
}

try {
    Write-Host "文脉 Research Atlas"
    Write-Host "前端开发地址：http://127.0.0.1:5173"
    Write-Host "FastAPI 地址： http://127.0.0.1:8000"
    Write-Host "API 文档：    http://127.0.0.1:8000/docs"
    if ($backendWasRunning) {
        Write-Host "检测到 8000 端口已有健康后端，将复用该服务。"
    }
    Show-NetworkGuidance

    Push-Location $frontendDir
    try {
        & $npm.Source run dev -- --host 127.0.0.1 --port 5173
    }
    finally {
        Pop-Location
    }
}
finally {
    if ($null -ne $backendProcess -and -not $backendProcess.HasExited) {
        Stop-Process -Id $backendProcess.Id -ErrorAction SilentlyContinue
    }
}
