# Stage 4: build the flag rule, run its acceptance tests, and cross-check in Python.
# Run the scripts for Stages 1 to 3 first. psql asks for your PostgreSQL password.
#
#   powershell -ExecutionPolicy Bypass -File scripts\run_stage4.ps1
param(
    [string]$User = 'postgres',
    [string]$DbHost = 'localhost',
    [int]$Port = 5432,
    [string]$PgBin = 'C:\Program Files\PostgreSQL\18\bin'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
$out  = Join-Path $root 'data\processed'
New-Item -ItemType Directory -Force $out | Out-Null

Push-Location $out   # 11_show_flag_rule.sql writes its CSV to the current folder
try {
    & "$PgBin\psql.exe" -X -q -P pager=off -h $DbHost -p $Port -U $User -d olist_delivery -v ON_ERROR_STOP=1 `
        -f "$root\sql\10_flag_rule.sql" -f "$root\sql\11_show_flag_rule.sql"
    if ($LASTEXITCODE -ne 0) { throw 'SQL step failed. See the message above.' }
} finally { Pop-Location }

Write-Host '--- Cross-check: SQL versus pandas ---'
python -W ignore (Join-Path $PSScriptRoot 'crosscheck_stage4.py') (Join-Path $root 'data\raw\olist.zip') (Join-Path $out 'pilot_figures.csv')
if ($LASTEXITCODE -ne 0) { throw 'Cross-check failed.' }
Write-Host 'Stage 4 tested and cross-checked.'
