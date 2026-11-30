# One-time GitHub setup. Usage:
#   ./publish_setup.ps1 https://github.com/<id>/<repo>.git
# Secrets (.env, school_state.json) are excluded by .gitignore.
param([Parameter(Mandatory = $true)][string]$RepoUrl)
Set-Location -Path $PSScriptRoot

if ($null -eq (Get-Command git -ErrorAction SilentlyContinue)) {
    if (Test-Path "C:\Program Files\Git\cmd\git.exe") {
        $env:Path = "C:\Program Files\Git\cmd;" + $env:Path
    } else {
        Write-Host "git is not installed. Install Git for Windows first: https://git-scm.com/download/win"
        exit 1
    }
}
if ($RepoUrl -notmatch '\.git$') { $RepoUrl = $RepoUrl.TrimEnd('/') + ".git" }
$owner = ($RepoUrl -split '/')[3]

if (-not (Test-Path ".git")) { git init -b main }
# Commit author for this repo only (GitHub noreply address, keeps your email private)
if (-not (git config user.name)) { git config user.name $owner }
if (-not (git config user.email)) { git config user.email "$owner@users.noreply.github.com" }
git add .
Write-Host "--- files to upload ---"
git diff --cached --name-only
git commit -m "IPTV job board: initial upload"
git remote remove origin 2>$null
git remote add origin $RepoUrl
git push -u origin main
if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "Done. Now on GitHub: Settings > Pages > Branch: main, folder: /docs > Save."
}
