<#
PowerShell helper to push this repository to https://github.com/fckdsn/GENTESTS.git
Usage:
  - Create a `.env` file from `.env.example` with GITHUB_TOKEN=your_token (PAT with `repo` scope), or set environment variable GITHUB_TOKEN.
  - Optionally set GIT_USER and GIT_EMAIL in `.env` or environment.
  - Run: `.	ools\push.ps1 -Message "Update from local"`

Security: embedding tokens in remote URL is convenient but exposes token in process args and Git config. Prefer running from a secure environment and remove remote after use.
#>
param(
    [string]$Message = "Update from local",
    [string]$RemoteRepo = "https://github.com/fckdsn/GENTESTS.git"
)

# load .env if present
$envFile = Join-Path (Get-Location) ".env"
if (Test-Path $envFile) {
    Get-Content $envFile | ForEach-Object {
        if ($_ -match "^\s*([^#=\s]+)\s*=\s*(.*)\s*$") {
            $k = $matches[1]; $v = $matches[2]
            if ($k -eq 'GITHUB_TOKEN') { $env:GITHUB_TOKEN = $v }
            if ($k -eq 'GIT_USER') { $env:GIT_USER = $v }
            if ($k -eq 'GIT_EMAIL') { $env:GIT_EMAIL = $v }
        }
    }
}

if (-not $env:GITHUB_TOKEN -or $env:GITHUB_TOKEN -eq '') {
    Write-Error "GITHUB_TOKEN not set. Add it to .env or set environment variable GITHUB_TOKEN."
    exit 1
}

# configure git user if provided
if ($env:GIT_USER) { git config user.name "$env:GIT_USER" }
if ($env:GIT_EMAIL) { git config user.email "$env:GIT_EMAIL" }

# find current branch
$branch = git rev-parse --abbrev-ref HEAD
if ($LASTEXITCODE -ne 0) { Write-Error "Failed to detect current branch"; exit 1 }

# set remote temporarily with token
$remoteWithToken = $RemoteRepo -replace 'https://', "https://$($env:GITHUB_TOKEN)@"
# Save old URL to restore
$oldUrl = ''
$hasOrigin = (git remote get-url origin) 2>$null
if ($?) { $oldUrl = (git remote get-url origin) }

Write-Host "Using remote: $RemoteRepo on branch $branch"

# set-url origin
git remote set-url origin $remoteWithToken
if ($LASTEXITCODE -ne 0) { Write-Error "Failed to set remote URL"; exit 1 }

# add, commit, push
git add -A
git commit -m "$Message" || Write-Host "No changes to commit"

git push origin $branch
$pushCode = $LASTEXITCODE

# restore old remote URL if we changed it
if ($oldUrl -ne '') {
    git remote set-url origin $oldUrl
}

if ($pushCode -ne 0) {
    Write-Error "Push failed with code $pushCode"
    exit $pushCode
}

Write-Host "Push succeeded. Remote restored."