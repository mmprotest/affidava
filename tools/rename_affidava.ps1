#!/usr/bin/env pwsh
[CmdletBinding()]
param(
    [switch]$Apply
)

$root = (Resolve-Path (Join-Path $PSScriptRoot '..'))
Set-Location $root

function Require-Command {
    param([string]$Name)
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        Write-Host "Required command '$Name' not found in PATH." -ForegroundColor Red
        exit 1
    }
}

Require-Command git

function Require-CleanTree {
    $status = git status --porcelain
    if ($status) {
        Write-Host "Working tree must be clean before running the migration." -ForegroundColor Red
        exit 1
    }
}

function Require-MainBranch {
    $branch = (git rev-parse --abbrev-ref HEAD).Trim()
    if ($branch -ne 'main') {
        Write-Host "Run the migration from the main branch (current: $branch)." -ForegroundColor Red
        exit 1
    }
}

function Get-PythonCommand {
    foreach ($candidate in @('python', 'python3')) {
        $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($cmd) { return $cmd.Source }
    }
    Write-Host "Python 3.10+ is required but no interpreter was found." -ForegroundColor Red
    exit 1
}

$python = Get-PythonCommand
$versionText = & $python '-c' 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")'
$parts = $versionText.Split('.')
if ([int]$parts[0] -lt 3 -or ([int]$parts[0] -eq 3 -and [int]$parts[1] -lt 10)) {
    Write-Host "Python 3.10+ is required (found $versionText)." -ForegroundColor Red
    exit 1
}

Require-CleanTree
Require-MainBranch

Write-Host "[info] Running migration tool (dry-run by default)." -ForegroundColor Cyan
$migrationArgs = @('tools/affidava_migrate.py')
if ($Apply) {
    $migrationArgs += '--apply'
}
& $python $migrationArgs

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}

if ($Apply) {
    if (Test-Path 'pyproject.toml') {
        Write-Host "[info] Building package via python -m build" -ForegroundColor Cyan
        & $python '-m' 'build'
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        if (Test-Path 'tests') {
            Write-Host "[info] Running pytest" -ForegroundColor Cyan
            pytest -q
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
    }
    $branchName = 'rename/lexbox-to-affidava'
    Write-Host "[next] Review git status and push the branch: git push -u origin $branchName" -ForegroundColor Yellow
    if (Get-Command gh -ErrorAction SilentlyContinue) {
        Write-Host "[next] Create PR: gh pr create --fill --title 'Rename: Lexbox → Affidava' --base main --head $branchName" -ForegroundColor Yellow
    }
} else {
    Write-Host "[info] Dry-run finished. Re-run with --apply to modify files." -ForegroundColor Cyan
}
