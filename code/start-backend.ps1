[CmdletBinding()]
param(
    [int]$Port = 8000,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"
$codeRoot = $PSScriptRoot
$apiVersion = "batch-25"
. (Join-Path $codeRoot "scripts\health.ps1")

function Show-NetworkGuidance {
    param([string]$LogText = "")
    $externalFailure = $LogText -match "api\.|HTTPSConnectionPool|NewConnectionError|semanticscholar|crossref|openalex|arxiv"
    $localBindFailure = $LogText -match "bind|address already in use|10048|error while attempting to bind"
    Write-Host ""
    Write-Host "网络/端口提示：" -ForegroundColor Yellow
    if ($externalFailure) {
        Write-Host "  日志更接近外部学术 API 连接失败；请检查 DNS、代理或系统网络策略。"
    }
    elseif ($localBindFailure) {
        Write-Host "  日志更接近本地端口绑定失败；请检查端口占用和套接字权限。"
    }
    else {
        Write-Host "  WinError 10013 可能来自本地端口绑定，也可能来自外部网络策略；请结合日志判断。"
    }
    Write-Host ""
}

$python = Get-Command python -ErrorAction SilentlyContinue
if ($null -eq $python) {
    throw "未找到 python。请安装 Python 3.11+ 并加入 PATH。"
}

$existingHealth = Get-WenmaiBackendHealth -Port $Port
if (Test-WenmaiBackendHealth -Port $Port -ExpectedVersion $apiVersion) {
    Write-Host "端口 $Port 已运行正式 $apiVersion FastAPI，无需重复启动。"
    return
}
if ($null -ne $existingHealth) {
    throw (
        "端口 $Port 已有 wenmai-api，但版本=$($existingHealth.version)、" +
        "runtime=$($existingHealth.runtime)。请停止该服务后再启动正式 " +
        "$apiVersion 后端。"
    )
}

$existingListener = Get-NetTCPConnection `
    -LocalPort $Port `
    -State Listen `
    -ErrorAction SilentlyContinue |
    Select-Object -First 1
if ($null -ne $existingListener) {
    $owner = Get-CimInstance `
        -ClassName Win32_Process `
        -Filter "ProcessId = $($existingListener.OwningProcess)" `
        -ErrorAction SilentlyContinue
    throw (
        "端口 $Port 已被 PID $($existingListener.OwningProcess) 占用，" +
        "且不是正式 $apiVersion 后端。拒绝启动。`n" +
        "命令：$($owner.CommandLine)"
    )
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
    Show-NetworkGuidance -LogText "$Error"
    exit $exitCode
}
