[CmdletBinding()]
param(
    [switch]$ServeBuilt,
    [switch]$SkipInstall,
    [switch]$Build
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
    Write-Host "  若任务或日志出现 WinError 10013，表示当前环境限制了套接字访问。"
    Write-Host "  请关闭当前受限宿主环境，在普通 PowerShell 中从仓库根目录运行 code\start.ps1。"
    Write-Host "  若普通 PowerShell 仍无法访问外部学术 API，请使用“打开离线演示”完成验收。"
    Write-Host ""
}

function Test-BackendHealth {
    param([int]$Port = 8000)
    try {
        $health = Invoke-RestMethod `
            -Uri "http://127.0.0.1:$Port/api/health" `
            -TimeoutSec 2
        return $health.status -eq "ok"
    }
    catch {
        return $false
    }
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

$needsDevServer = -not $ServeBuilt
$needsBuild = $Build -or (
    $ServeBuilt -and
    -not (Test-Path -LiteralPath $distIndex -PathType Leaf)
)
$npm = $null

if ($needsDevServer -or $needsBuild) {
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
}

if ($needsBuild) {
    Write-Host "正在构建 React 前端……"
    Push-Location $frontendDir
    try {
        & $npm.Source run build
        if ($LASTEXITCODE -ne 0) {
            throw "前端构建失败。"
        }
    }
    finally {
        Pop-Location
    }
}

if ($ServeBuilt) {
    if (-not (Test-Path -LiteralPath $distIndex -PathType Leaf)) {
        throw "尚未构建前端。请运行：.\start.ps1 -ServeBuilt -Build"
    }
    Write-Host "文脉 Research Atlas"
    Write-Host "生产模式：http://127.0.0.1:8000"
    Write-Host "FastAPI 将直接服务 web/static/dist。"
    Show-NetworkGuidance
    & $python.Source -m uvicorn web.app:app --host 127.0.0.1 --port 8000
    exit $LASTEXITCODE
}

$backendWasRunning = $false
$backendWasRunning = Test-BackendHealth -Port 8000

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

    $backendReady = $false
    for ($attempt = 0; $attempt -lt 32; $attempt++) {
        if (Test-BackendHealth -Port 8000) {
            $backendReady = $true
            break
        }
        if ($backendProcess.HasExited) {
            break
        }
        Start-Sleep -Milliseconds 250
    }

    if (-not $backendReady) {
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
        if (-not $backendProcess.HasExited) {
            Stop-Process -Id $backendProcess.Id -ErrorAction SilentlyContinue
        }
        throw "后端未能通过健康检查。请查看日志：$backendErrorLog"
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
