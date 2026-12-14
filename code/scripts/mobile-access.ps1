function Get-WenmaiBindHost {
    param([switch]$Lan)

    if ($Lan) {
        return "0.0.0.0"
    }
    return "127.0.0.1"
}

function Test-WenmaiPrivateIPv4 {
    param([string]$Address)

    $parsed = $null
    if (-not [System.Net.IPAddress]::TryParse($Address, [ref]$parsed)) {
        return $false
    }
    $bytes = $parsed.GetAddressBytes()
    if ($bytes.Length -ne 4) {
        return $false
    }
    if ($bytes[0] -eq 10) {
        return $true
    }
    if ($bytes[0] -eq 172 -and $bytes[1] -ge 16 -and $bytes[1] -le 31) {
        return $true
    }
    if ($bytes[0] -eq 192 -and $bytes[1] -eq 168) {
        return $true
    }
    return $false
}

function Select-WenmaiLanIPv4 {
    param([string[]]$Addresses = @())

    $privateAddresses = @(
        $Addresses |
            Where-Object {
                $_ -and (Test-WenmaiPrivateIPv4 -Address $_)
            } |
            Select-Object -Unique
    )
    foreach ($prefix in @("192.168.", "10.", "172.")) {
        $match = $privateAddresses |
            Where-Object { $_.StartsWith($prefix) } |
            Select-Object -First 1
        if ($null -ne $match) {
            return $match
        }
    }
    return $null
}

function Get-WenmaiLanIPv4 {
    $physicalIndexes = @(
        Get-NetAdapter `
            -Physical `
            -ErrorAction SilentlyContinue |
            Where-Object { $_.Status -eq "Up" } |
            ForEach-Object { [int]$_.ifIndex }
    )
    $defaultRoutes = @(
        Get-NetRoute `
            -AddressFamily IPv4 `
            -DestinationPrefix "0.0.0.0/0" `
            -ErrorAction SilentlyContinue |
            Where-Object {
                $_.NextHop -ne "0.0.0.0" -and
                $physicalIndexes -contains [int]$_.InterfaceIndex
            } |
            Sort-Object InterfaceMetric, RouteMetric
    )
    foreach ($route in $defaultRoutes) {
        $routeAddresses = @(
            Get-NetIPAddress `
                -InterfaceIndex $route.InterfaceIndex `
                -AddressFamily IPv4 `
                -ErrorAction SilentlyContinue |
                ForEach-Object { [string]$_.IPAddress }
        )
        $selected = Select-WenmaiLanIPv4 -Addresses $routeAddresses
        if ($null -ne $selected) {
            return $selected
        }
    }

    $configurationAddresses = @(
        Get-NetIPConfiguration `
            -ErrorAction SilentlyContinue |
            Where-Object {
                $null -ne $_.IPv4DefaultGateway -and
                $null -ne $_.IPv4Address
            } |
            Sort-Object `
                @{ Expression = {
                    $physicalIndexes -contains [int]$_.InterfaceIndex
                }; Descending = $true } |
            ForEach-Object {
                $_.IPv4Address |
                    ForEach-Object { [string]$_.IPAddress }
            }
    )
    $selected = Select-WenmaiLanIPv4 -Addresses $configurationAddresses
    if ($null -ne $selected) {
        return $selected
    }

    $fallbackAddresses = @(
        [System.Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces() |
            Where-Object {
                $_.OperationalStatus -eq
                    [System.Net.NetworkInformation.OperationalStatus]::Up -and
                $_.NetworkInterfaceType -ne
                    [System.Net.NetworkInformation.NetworkInterfaceType]::Loopback
            } |
            ForEach-Object {
                $_.GetIPProperties().UnicastAddresses |
                    Where-Object {
                        $_.Address.AddressFamily -eq
                            [System.Net.Sockets.AddressFamily]::InterNetwork
                    } |
                    ForEach-Object { [string]$_.Address.IPAddressToString }
            }
    )
    return Select-WenmaiLanIPv4 -Addresses $fallbackAddresses
}

function Get-WenmaiLanUrl {
    param(
        [Parameter(Mandatory = $true)]
        [string]$IPv4,
        [int]$Port = 8000,
        [string]$Path = "/mobile"
    )

    if (-not (Test-WenmaiPrivateIPv4 -Address $IPv4)) {
        throw "局域网 URL 必须使用实际 RFC1918 IPv4，不能使用回环地址。"
    }
    if ($Port -lt 1 -or $Port -gt 65535) {
        throw "端口必须在 1 到 65535 之间。"
    }
    $normalizedPath = if ($Path.StartsWith("/")) {
        $Path
    }
    else {
        "/$Path"
    }
    return "http://${IPv4}:${Port}${normalizedPath}"
}

function Get-WenmaiQrOutputPath {
    param([string]$CodeRoot)

    return Join-Path $CodeRoot ".tmp\wenmai-mobile-qr.png"
}

function Test-WenmaiListenerHost {
    param(
        [string[]]$Addresses = @(),
        [Parameter(Mandatory = $true)]
        [string]$HostAddress
    )

    if ($HostAddress -eq "0.0.0.0") {
        return [bool](
            $Addresses |
                Where-Object { $_ -in @("0.0.0.0", "::", "[::]") } |
                Select-Object -First 1
        )
    }
    return [bool](
        $Addresses |
            Where-Object {
                $_ -eq $HostAddress -or
                $_ -eq "::ffff:$HostAddress"
            } |
            Select-Object -First 1
    )
}

function Get-WenmaiListenerAddresses {
    param([int]$Port = 8000)

    return @(
        Get-NetTCPConnection `
            -LocalPort $Port `
            -State Listen `
            -ErrorAction SilentlyContinue |
            ForEach-Object { [string]$_.LocalAddress } |
            Select-Object -Unique
    )
}

function New-WenmaiQrCode {
    param(
        [Parameter(Mandatory = $true)]
        [string]$Uri,
        [Parameter(Mandatory = $true)]
        [string]$OutputPath,
        [string]$PythonCommand = "python",
        [string]$GeneratorPath = (
            Join-Path $PSScriptRoot "generate_qr.py"
        )
    )

    $outputDirectory = Split-Path -Parent $OutputPath
    if ($outputDirectory) {
        New-Item `
            -ItemType Directory `
            -Force `
            -Path $outputDirectory |
            Out-Null
    }

    $commandOutput = @()
    $exitCode = 1
    try {
        $commandOutput = @(
            & $PythonCommand @(
                $GeneratorPath,
                "--url",
                $Uri,
                "--output",
                $OutputPath
            ) 2>&1
        )
        $exitCode = $LASTEXITCODE
    }
    catch {
        $commandOutput = @("$($_.Exception.Message)")
    }
    $combinedOutput = ($commandOutput | ForEach-Object { "$_" }) -join "`n"

    if ($exitCode -eq 0 -and (Test-Path -LiteralPath $OutputPath -PathType Leaf)) {
        return [pscustomobject]@{
            Status = "generated"
            Path = $OutputPath
            Message = "二维码已重新生成。"
            InstallHint = ""
        }
    }
    if ($combinedOutput -match "QR_DEPENDENCY_MISSING") {
        return [pscustomobject]@{
            Status = "dependency_missing"
            Path = $null
            Message = "二维码依赖缺失，正常服务不受影响。"
            InstallHint = '安装：python -m pip install "qrcode[pil]"'
        }
    }
    return [pscustomobject]@{
        Status = "failed"
        Path = $null
        Message = "二维码生成失败，正常服务不受影响。"
        InstallHint = (
            '可安装 qrcode[pil] 后重试，或直接在手机浏览器打开上方 URL。'
        )
    }
}
