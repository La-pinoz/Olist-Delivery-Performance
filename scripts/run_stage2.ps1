# Stage 2: build the analysis views, print them, and cross-check in Python.
# Run scripts\run_stage1.ps1 first. psql asks for your PostgreSQL password.
#
#   powershell -ExecutionPolicy Bypass -File scripts\run_stage2.ps1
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

Push-Location $out   # 07_show_analysis.sql writes its CSV to the current folder
try {
    & "$PgBin\psql.exe" -X -q -P pager=off -h $DbHost -p $Port -U $User -d olist_delivery -v ON_ERROR_STOP=1 `
        -f "$root\sql\06_analysis.sql" -f "$root\sql\07_show_analysis.sql"
    if ($LASTEXITCODE -ne 0) { throw 'SQL step failed. See the message above.' }
} finally { Pop-Location }

Write-Host '--- Cross-check: SQL versus pandas ---'
python -W ignore (Join-Path $PSScriptRoot 'crosscheck_stage2.py') (Join-Path $root 'data\raw\olist.zip') (Join-Path $out 'stage2_figures.csv')
if ($LASTEXITCODE -ne 0) { throw 'Cross-check failed.' }
Write-Host 'Stage 2 built and cross-checked.'
