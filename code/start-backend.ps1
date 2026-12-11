[CmdletBinding()]
param(
    [int]$Port = 8000,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"
$codeRoot = $PSScriptRoot

function Show-NetworkGuidance {
    Write-Host ""
    Write-Host "网络提示：" -ForegroundColor Yellow
    Write-Host "  若日志出现 WinError 10013，当前执行环境限制了套接字访问。"
    Write-Host "  请在普通 PowerShell 中运行 code\start.ps1，或使用离线 demo。"
    Write-Host ""
}

function Test-BackendHealth {
    param([int]$TargetPort)
    try {
        $health = Invoke-RestMethod `
            -Uri "http://127.0.0.1:$TargetPort/api/health" `
            -TimeoutSec 2
        return $health.status -eq "ok"
    }
    catch {
        return $false
    }
}

$python = Get-Command python -ErrorAction SilentlyContinue
if ($null -eq $python) {
    throw "未找到 python。请安装 Python 3.11+ 并加入 PATH。"
}

if (Test-BackendHealth -TargetPort $Port) {
    Write-Host "端口 $Port 已有健康 FastAPI，无需重复启动。"
    return
}

$uvicornArgs = @(
    "-m",
    "uvicorn",
    "web.app:app",
    "--host",
    "127.0.0.1",
    "--port",
    "$Port"
)
if ($Reload) {
    $uvicornArgs += "--reload"
}

Write-Host "文脉 Research Atlas API"
Write-Host "地址：http://127.0.0.1:$Port"
Write-Host "文档：http://127.0.0.1:$Port/docs"
Show-NetworkGuidance

Push-Location $codeRoot
try {
    & $python.Source @uvicornArgs
    $exitCode = $LASTEXITCODE
}
finally {
    Pop-Location
}

if ($exitCode -ne 0) {
    Show-NetworkGuidance
    exit $exitCode
}
