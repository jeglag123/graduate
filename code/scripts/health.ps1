function Get-WenmaiBackendHealth {
    param([int]$Port = 8000)
    try {
        $health = Invoke-RestMethod `
            -Uri "http://127.0.0.1:$Port/api/health" `
            -TimeoutSec 2
        if (
            $health.status -ne "ok" -or
            $health.service -ne "wenmai-api"
        ) {
            return $null
        }
        return $health
    }
    catch {
        return $null
    }
}

function Test-WenmaiBackendHealth {
    param(
        [int]$Port = 8000,
        [string]$ExpectedVersion = ""
    )
    $health = Get-WenmaiBackendHealth -Port $Port
    if ($null -eq $health) {
        return $false
    }
    $runtimeProperty = $health.PSObject.Properties["runtime"]
    if (
        $null -eq $runtimeProperty -or
        $null -eq $runtimeProperty.Value -or
        [string]$health.runtime -cne "production"
    ) {
        return $false
    }
    if (
        $ExpectedVersion -and
        $health.version -ne $ExpectedVersion
    ) {
        return $false
    }
    return $true
}
