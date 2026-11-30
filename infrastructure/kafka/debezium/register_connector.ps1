
$ErrorActionPreference = "Stop"

$connectUrl = "http://localhost:8083"
$connectorName = "banking-postgres-connector"


$envFile = Join-Path (Get-Location) ".env"

if (-not (Test-Path $envFile)) {
    throw ".env file not found. Run this script from the project root."
}

$envContent = Get-Content $envFile

$dbPasswordLine = $envContent | Where-Object {
    $_ -match '^POSTGRES_PASSWORD='
} | Select-Object -First 1

if (-not $dbPasswordLine) {
    throw "POSTGRES_PASSWORD not found in .env"
}

$dbPassword = $dbPasswordLine.Substring("POSTGRES_PASSWORD=".Length).Trim()

$config = @{
    "connector.class" = "io.debezium.connector.postgresql.PostgresConnector"
    "tasks.max" = "1"
    "database.hostname" = "postgres"
    "database.port" = "5432"
    "database.user" = "postgres"
    "database.password" = $dbPassword
    "database.dbname" = "banking_source"
    "topic.prefix" = "banking"
    "plugin.name" = "pgoutput"
    "decimal.handling.mode" = "string"
    "slot.name" = "banking_slot"
    "publication.name" = "banking_publication"
    "publication.autocreate.mode" = "disabled"
    "schema.include.list" = "banking"
    "table.include.list" = "banking.customers,banking.accounts,banking.transfers,banking.ledger_transactions,banking.ledger_entries"
    "snapshot.mode" = "initial"
}

$body = @{
    name = $connectorName
    config = $config
} | ConvertTo-Json -Depth 5


try {
    Invoke-RestMethod -Method Get `
        -Uri "$connectUrl/connectors/$connectorName" | Out-Null

    Write-Host "Connector exists. Updating configuration..."

    Invoke-RestMethod -Method Put `
        -Uri "$connectUrl/connectors/$connectorName/config" `
        -ContentType "application/json" `
        -Body ($config | ConvertTo-Json -Depth 5)

    Write-Host "Connector configuration updated."
}
catch {
    if ($_.Exception.Response.StatusCode.value__ -eq 404) {
        Write-Host "Connector not found. Registering..."

        Invoke-RestMethod -Method Post `
            -Uri "$connectUrl/connectors" `
            -ContentType "application/json" `
            -Body $body

        Write-Host "Connector registered."
    }
    else {
        throw
    }
}


Write-Host "`nChecking connector status..."

Invoke-RestMethod -Method Get `
    -Uri "$connectUrl/connectors/$connectorName/status" |
    ConvertTo-Json -Depth 5
