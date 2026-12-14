[CmdletBinding()]
param(
    [switch]$Dev,
    [switch]$Lan,
    [switch]$SkipInstall,
    [switch]$Build,
    [switch]$StopBackendOnExit,
    [switch]$ServeBuilt
)

$ErrorActionPreference = "Stop"
$codeRoot = $PSScriptRoot
$apiVersion = "batch-32"
$frontendDir = Join-Path $codeRoot "frontend"
$runtimeDir = Join-Path $codeRoot ".runtime"
$backendLog = Join-Path $runtimeDir "backend.stdout.log"
$backendErrorLog = Join-Path $runtimeDir "backend.stderr.log"
$backendPidFile = Join-Path $runtimeDir "backend.pid"
$distIndex = Join-Path $codeRoot "web\static\dist\index.html"
. (Join-Path $codeRoot "scripts\health.ps1")
. (Join-Path $codeRoot "scripts\mobile-access.ps1")

if ($Dev -and $ServeBuilt) {
    throw "-Dev 与兼容参数 -ServeBuilt 不能同时使用。默认已启用生产单端口模式。"
}
if ($Dev -and $Lan) {
    throw "-Lan 仅用于生产单端口模式；-Dev 仍只监听 127.0.0.1。"
}
if (-not $Dev -and $StopBackendOnExit) {
    throw "-StopBackendOnExit 仅用于 -Dev；生产模式启动后由后台进程继续服务。"
}

function Show-NetworkGuidance {
    param([string]$LogText = "")
    $externalFailure = $LogText -match "api\.|HTTPSConnectionPool|NewConnectionError|crossref|openalex|arxiv"
    $localBindFailure = $LogText -match "bind|address already in use|10048|error while attempting to bind"
    Write-Host ""
    Write-Host "网络/端口提示：" -ForegroundColor Yellow
    if ($externalFailure) {
        Write-Host "  日志更接近外部学术 API 连接失败；可能是 DNS、代理或系统网络策略限制。"
        Write-Host "  可在普通 PowerShell 中重试，或使用“打开离线演示”完成离线验收。"
    }
    elseif ($localBindFailure) {
        Write-Host "  日志更接近本地端口绑定失败；请检查 8000 端口占用和本机套接字权限。"
    }
    else {
        Write-Host "  WinError 10013 既可能来自本地端口绑定权限，也可能来自外部网络策略，不能仅凭错误码判断。"
        Write-Host "  请结合完整日志确认失败目标是 127.0.0.1:8000 还是外部学术 API。"
    }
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

function Test-FrontendBuildStale {
    param(
        [string]$FrontendDir,
        [string]$DistIndex
    )
    if (-not (Test-Path -LiteralPath $DistIndex -PathType Leaf)) {
        return $true
    }
    $distAssets = Join-Path (Split-Path -Parent $DistIndex) "assets"
    if (
        -not (Test-Path -LiteralPath $distAssets -PathType Container) -or
        $null -eq (
            Get-ChildItem `
                -LiteralPath $distAssets `
                -File `
                -ErrorAction SilentlyContinue |
                Select-Object -First 1
        )
    ) {
        return $true
    }
    $buildTime = (Get-Item -LiteralPath $DistIndex).LastWriteTimeUtc
    $inputs = @(
        (Join-Path $FrontendDir "src"),
        (Join-Path $FrontendDir "public"),
        (Join-Path $FrontendDir "index.html"),
        (Join-Path $FrontendDir "vite.config.ts"),
        (Join-Path $FrontendDir "tsconfig.json"),
        (Join-Path $FrontendDir "package.json"),
        (Join-Path $FrontendDir "package-lock.json")
    )
    foreach ($inputPath in $inputs) {
        if (Test-Path -LiteralPath $inputPath -PathType Leaf) {
            if (
                (Get-Item -LiteralPath $inputPath).LastWriteTimeUtc -gt
                $buildTime
            ) {
                return $true
            }
            continue
        }
        if (Test-Path -LiteralPath $inputPath -PathType Container) {
            $newerFile = Get-ChildItem `
                -LiteralPath $inputPath `
                -Recurse `
                -File |
                Where-Object {
                    $_.LastWriteTimeUtc -gt $buildTime
                } |
                Select-Object -First 1
            if ($null -ne $newerFile) {
                return $true
            }
        }
    }
    return $false
}

function Install-FrontendDependencies {
    param(
        [object]$Npm,
        [string]$FrontendDir,
        [switch]$SkipInstall
    )
    $nodeModules = Join-Path $FrontendDir "node_modules"
    if (Test-Path -LiteralPath $nodeModules -PathType Container) {
        return
    }
    if ($SkipInstall) {
        throw "frontend/node_modules 不存在。请先运行 npm ci，或去掉 -SkipInstall。"
    }
    Write-Host "首次运行，正在安装前端依赖……"
    Push-Location $FrontendDir
    try {
        $lockFile = Join-Path $FrontendDir "package-lock.json"
        if (Test-Path -LiteralPath $lockFile -PathType Leaf) {
            & $Npm.Source ci
        }
        else {
            & $Npm.Source install
        }
        if ($LASTEXITCODE -ne 0) {
            throw "前端依赖安装失败。"
        }
    }
    finally {
        Pop-Location
    }
}

function Build-Frontend {
    param(
        [object]$Npm,
        [string]$FrontendDir
    )
    Write-Host "正在构建 React 前端……"
    Push-Location $FrontendDir
    try {
        & $Npm.Source run build
        if ($LASTEXITCODE -ne 0) {
            throw "前端构建失败。"
        }
    }
    finally {
        Pop-Location
    }
}

function Start-WenmaiBackend {
    param(
        [object]$Python,
        [string]$CodeRoot,
        [string]$RuntimeDir,
        [string]$BackendLog,
        [string]$BackendErrorLog,
        [string]$BackendPidFile,
        [string]$ApiVersion,
        [string]$ListenHost = "127.0.0.1"
    )
    $existingHealth = Get-WenmaiBackendHealth -Port 8000
    if (
        Test-WenmaiBackendHealth `
            -Port 8000 `
            -ExpectedVersion $ApiVersion
    ) {
        if (
            $ListenHost -eq "0.0.0.0" -and
            -not (
                Test-WenmaiListenerHost `
                    -Addresses (Get-WenmaiListenerAddresses -Port 8000) `
                    -HostAddress $ListenHost
            )
        ) {
            throw (
                "端口 8000 的现有正式后端只监听本机回环地址，" +
                "无法供手机访问。请先停止该服务，再用 -Lan 重新启动。"
            )
        }
        Write-Host "检测到 8000 端口已有健康的 $ApiVersion 后端，将复用该服务。"
        return $null
    }
    if ($null -ne $existingHealth) {
        throw (
            "端口 8000 已有 wenmai-api，但版本=$($existingHealth.version)、" +
            "runtime=$($existingHealth.runtime)。拒绝复用；请先停止该服务，" +
            "再启动正式 $ApiVersion 后端。"
        )
    }

    $backendListener = Get-NetTCPConnection `
        -LocalPort 8000 `
        -State Listen `
        -ErrorAction SilentlyContinue |
        Select-Object -First 1
    if ($null -ne $backendListener) {
        $backendOwner = Get-CimInstance `
            -ClassName Win32_Process `
            -Filter "ProcessId = $($backendListener.OwningProcess)" `
            -ErrorAction SilentlyContinue
        throw (
            "端口 8000 已被非 Wenmai PID $($backendListener.OwningProcess) 占用，" +
            "拒绝覆盖。`n命令：$($backendOwner.CommandLine)"
        )
    }

    New-Item -ItemType Directory -Force -Path $RuntimeDir | Out-Null
    $backendProcess = Start-Process `
        -FilePath $Python.Source `
        -ArgumentList @(
            "-m",
            "uvicorn",
            "web.app:app",
            "--host",
            $ListenHost,
            "--port",
            "8000"
        ) `
        -WorkingDirectory $CodeRoot `
        -RedirectStandardOutput $BackendLog `
        -RedirectStandardError $BackendErrorLog `
        -WindowStyle Hidden `
        -PassThru

    $backendReady = $false
    for ($attempt = 0; $attempt -lt 40; $attempt++) {
        if (
            Test-WenmaiBackendHealth `
                -Port 8000 `
                -ExpectedVersion $ApiVersion
        ) {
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
        if (Test-Path -LiteralPath $BackendLog) {
            $combinedLog += Get-Content -LiteralPath $BackendLog -Raw
        }
        if (Test-Path -LiteralPath $BackendErrorLog) {
            $combinedLog += Get-Content `
                -LiteralPath $BackendErrorLog `
                -Raw
        }
        $backendOutput = $combinedLog -join "`n"
        Show-NetworkGuidance -LogText $backendOutput
        if (-not $backendProcess.HasExited) {
            Stop-Process -Id $backendProcess.Id -ErrorAction SilentlyContinue
        }
        throw "后端未能通过健康检查。请查看日志：$BackendErrorLog"
    }
    Set-Content `
        -LiteralPath $BackendPidFile `
        -Value $backendProcess.Id `
        -Encoding ascii
    return $backendProcess
}

$python = Assert-Command `
    -Name "python" `
    -InstallHint "请安装 Python 3.11+ 并加入 PATH。"
$listenHost = Get-WenmaiBindHost -Lan:$Lan
$needsDevServer = $Dev
$needsNpm = $Dev -or $Build
$needsBuild = $Build

if (-not $Dev) {
    $needsBuild = $Build -or (
        Test-FrontendBuildStale `
            -FrontendDir $frontendDir `
            -DistIndex $distIndex
    )
}
elseif (-not (Test-Path -LiteralPath $distIndex -PathType Leaf)) {
    $needsBuild = $true
}
$needsNpm = $needsNpm -or $needsBuild

$npm = $null
if ($needsNpm) {
    $npm = Assert-Command `
        -Name "npm.cmd" `
        -InstallHint "请安装 Node.js 22+ 并加入 PATH。"
    Install-FrontendDependencies `
        -Npm $npm `
        -FrontendDir $frontendDir `
        -SkipInstall:$SkipInstall
}
if ($needsBuild) {
    Build-Frontend -Npm $npm -FrontendDir $frontendDir
}

$backendProcess = Start-WenmaiBackend `
    -Python $python `
    -CodeRoot $codeRoot `
    -RuntimeDir $runtimeDir `
    -BackendLog $backendLog `
    -BackendErrorLog $backendErrorLog `
    -BackendPidFile $backendPidFile `
    -ApiVersion $apiVersion `
    -ListenHost $listenHost

if (-not $Dev) {
    Write-Host "文脉 Research Atlas"
    Write-Host "最终入口：http://127.0.0.1:8000"
    if ($Lan) {
        $lanIPv4 = Get-WenmaiLanIPv4
        if ($null -eq $lanIPv4) {
            Write-Host ""
            Write-Host "局域网访问：" -ForegroundColor Yellow
            Write-Host "  未识别到带默认网关的实际内网 IPv4；服务仍在运行。"
            Write-Host "  请运行 ipconfig 检查当前 Wi-Fi/以太网地址后手动访问。"
        }
        else {
            $lanWorkbenchUrl = Get-WenmaiLanUrl `
                -IPv4 $lanIPv4 `
                -Port 8000 `
                -Path "/"
            $lanMobileUrl = Get-WenmaiLanUrl `
                -IPv4 $lanIPv4 `
                -Port 8000 `
                -Path "/mobile"
            $qrPath = Get-WenmaiQrOutputPath -CodeRoot $codeRoot
            $qrResult = New-WenmaiQrCode `
                -Uri $lanMobileUrl `
                -OutputPath $qrPath `
                -PythonCommand $python.Source
            Write-Host ""
            Write-Host "局域网访问：" -ForegroundColor Yellow
            Write-Host "  本机内网 IPv4：$lanIPv4"
            Write-Host "  手机工作台：$lanWorkbenchUrl"
            Write-Host "  手机自检页：$lanMobileUrl"
            if ($qrResult.Status -eq "generated") {
                Write-Host "  二维码：$($qrResult.Path)"
            }
            else {
                Write-Host "  $($qrResult.Message)" -ForegroundColor Yellow
                if ($qrResult.InstallHint) {
                    Write-Host "  $($qrResult.InstallHint)" -ForegroundColor Yellow
                }
                Write-Host "  回退：在手机浏览器直接打开上方“手机自检页” URL。"
            }
            Write-Host (
                '  防火墙（管理员 PowerShell）：New-NetFirewallRule ' +
                '-DisplayName "Wenmai-8000" -Direction Inbound ' +
                '-LocalPort 8000 -Protocol TCP -Action Allow'
            )
            $publicProfiles = @(
                Get-NetConnectionProfile `
                    -ErrorAction SilentlyContinue |
                    Where-Object { $_.NetworkCategory -eq "Public" }
            )
            if ($publicProfiles.Count -gt 0) {
                Write-Host (
                    "  当前网络配置文件为 Public；需改为 Private，" +
                    "否则 Windows 防火墙可能拦截手机入站访问。"
                ) -ForegroundColor Yellow
            }
            Write-Host "  仅用于可信局域网短时演示，用后停止服务。"
        }
    }
    Show-NetworkGuidance
    if ($null -ne $backendProcess) {
        Write-Host "后台服务 PID：$($backendProcess.Id)"
    }
    return
}

try {
    Write-Host "文脉 Research Atlas"
    Write-Host "开发模式（非最终入口）：http://127.0.0.1:5173"
    Write-Host "最终入口：http://127.0.0.1:8000"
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
    if (
        $null -ne $backendProcess -and
        -not $backendProcess.HasExited -and
        $StopBackendOnExit
    ) {
        Stop-Process `
            -Id $backendProcess.Id `
            -ErrorAction SilentlyContinue
        Remove-Item `
            -LiteralPath $backendPidFile `
            -ErrorAction SilentlyContinue
    }
    elseif (
        $null -ne $backendProcess -and
        -not $backendProcess.HasExited
    ) {
        Write-Host ""
        Write-Host "后端进程仍在运行，PID：$($backendProcess.Id)" -ForegroundColor Yellow
        Write-Host "为避免中断后台任务，本脚本默认保留该进程。"
        Write-Host "停止后端：Stop-Process -Id $($backendProcess.Id)"
    }
}
