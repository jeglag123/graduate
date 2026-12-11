function Test-WenmaiBackendHealth {
    param([int]$Port = 8000)
    try {
        $health = Invoke-RestMethod `
            -Uri "http://127.0.0.1:$Port/api/health" `
            -TimeoutSec 2
        return (
            $health.status -eq "ok" -and
            $health.service -eq "wenmai-api"
        )
    }
    catch {
        return $false
    }
}
