# Stage 3: test the options on 2018 orders, print the results, and cross-check in Python.
# Run run_stage1.ps1 and run_stage2.ps1 first. psql asks for your PostgreSQL password.
#
#   powershell -ExecutionPolicy Bypass -File scripts\run_stage3.ps1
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

Push-Location $out   # 09_show_options.sql writes its CSV to the current folder
try {
    & "$PgBin\psql.exe" -X -q -P pager=off -h $DbHost -p $Port -U $User -d olist_delivery -v ON_ERROR_STOP=1 `
        -f "$root\sql\08_options.sql" -f "$root\sql\09_show_options.sql"
    if ($LASTEXITCODE -ne 0) { throw 'SQL step failed. See the message above.' }
} finally { Pop-Location }

Write-Host '--- Cross-check: SQL versus pandas ---'
python -W ignore (Join-Path $PSScriptRoot 'crosscheck_stage3.py') (Join-Path $root 'data\raw\olist.zip') (Join-Path $out 'option_figures.csv')
if ($LASTEXITCODE -ne 0) { throw 'Cross-check failed.' }
Write-Host 'Stage 3 tested and cross-checked.'
