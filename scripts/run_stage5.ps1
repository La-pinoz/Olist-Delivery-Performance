# Stage 5: export the dashboard data and check it against the SQL metrics.
# Run the scripts for Stages 1 to 4 first. psql asks for your PostgreSQL password.
#
#   powershell -ExecutionPolicy Bypass -File scripts\run_stage5.ps1
#
# Then open dashboard\Olist.pbip in Power BI Desktop and press Refresh.
param(
    [string]$User = 'postgres',
    [string]$DbHost = 'localhost',
    [int]$Port = 5432,
    [string]$PgBin = 'C:\Program Files\PostgreSQL\18\bin'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$out  = Join-Path $root 'data\processed'

Push-Location $out   # the export is written to the current folder
try {
    & "$PgBin\psql.exe" -X -q -h $DbHost -p $Port -U $User -d olist_delivery -v ON_ERROR_STOP=1 -f "$root\sql\12_dashboard_export.sql"
    if ($LASTEXITCODE -ne 0) { throw 'SQL step failed. See the message above.' }
} finally { Pop-Location }

python -W ignore (Join-Path $PSScriptRoot 'check_dashboard_data.py') $out (Join-Path $root 'model\options_model.xlsx')
if ($LASTEXITCODE -ne 0) { throw 'Check failed.' }
Write-Host 'Dashboard data exported and checked.'
