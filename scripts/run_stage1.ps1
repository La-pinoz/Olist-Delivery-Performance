# Rebuilds Stage 1: load the data, run the checks, print the metrics, cross-check in Python.
# psql asks for your PostgreSQL password; this script never sees or stores it.
#
#   powershell -ExecutionPolicy Bypass -File scripts\run_stage1.ps1
param(
    [string]$User = 'postgres',
    [string]$DbHost = 'localhost',
    [int]$Port = 5432,
    [string]$PgBin = 'C:\Program Files\PostgreSQL\18\bin'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$zip  = Join-Path $root 'data\raw\olist.zip'
$sql  = Join-Path $root 'sql'

# Unzip outside OneDrive so 126 MB of CSVs are not synced.
$csv = Join-Path $env:TEMP 'olist_delivery_csv'
New-Item -ItemType Directory -Force $csv | Out-Null
# Windows' built-in tar reads zip files and is much faster than Expand-Archive.
& "$env:SystemRoot\System32\tar.exe" -xf $zip -C $csv
if ($LASTEXITCODE -ne 0) { throw 'Could not unzip the data.' }

Push-Location $csv
try {
    # One session for every script, so the password is asked for once.
    & "$PgBin\psql.exe" -X -q -h $DbHost -p $Port -U $User -d postgres -v ON_ERROR_STOP=1 `
        -f "$sql\00_create_database.sql" -f "$sql\01_schema.sql" -f "$sql\02_load.sql" `
        -f "$sql\03_data_checks.sql" -f "$sql\04_metrics.sql" -f "$sql\05_show_results.sql"
    if ($LASTEXITCODE -ne 0) { throw 'SQL step failed. See the message above.' }
} finally { Pop-Location }

$out = Join-Path $root 'data\processed'
New-Item -ItemType Directory -Force $out | Out-Null
Copy-Item (Join-Path $csv 'headline_metrics.csv') $out -Force

Write-Host '--- Cross-check: SQL versus pandas ---'
python -W ignore (Join-Path $PSScriptRoot 'crosscheck.py') $zip (Join-Path $out 'headline_metrics.csv')
if ($LASTEXITCODE -ne 0) { throw 'Cross-check failed.' }
Write-Host 'Stage 1 rebuilt and cross-checked.'
