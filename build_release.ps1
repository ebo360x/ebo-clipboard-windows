<#
.SYNOPSIS
    Build ebo clipboard and publish it as a GitHub release, in one command.

.EXAMPLE
    .\build_release.ps1 1.4
    Builds the app folder and the setup wizard (ebo-clipboard-setup.exe), plus a
    single-file exe zipped as ebo-clipboard.zip for copies older than 2.4 to update from.
    Then commits version.py, tags 1.4, pushes and publishes the release.
    Release notes default to the commit subjects since the previous release.

.EXAMPLE
    .\build_release.ps1 1.4 -Notes "Fixed sync"
    Same, with your own release notes.

.EXAMPLE
    .\build_release.ps1 1.4 -DryRun
    Builds and zips only. No commit, tag, push or release.
#>
param(
    [Parameter(Mandatory = $true, Position = 0)][string]$Version,
    [string]$Notes = "",
    [switch]$DryRun
)

$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root

$python = Join-Path $root ".venv\Scripts\python.exe"
$appName = "ebo clipboard"
$distDir = Join-Path $root "build\release\$Version"
$workDir = Join-Path $root "build\release-work"
$folderDist = Join-Path $distDir "folder"
$appDir = Join-Path $folderDist $appName
$exePath = Join-Path $appDir "$appName.exe"
$legacyDist = Join-Path $distDir "legacy"
$legacyExe = Join-Path $legacyDist "$appName.exe"
$zipPath = Join-Path $distDir "ebo-clipboard.zip"
$setupPath = Join-Path $distDir "ebo-clipboard-setup.exe"
$icoPath = Join-Path $workDir "icon.ico"
$iscc = @(
    (Join-Path $env:LOCALAPPDATA "Programs\Inno Setup 6\ISCC.exe"),
    (Join-Path ${env:ProgramFiles(x86)} "Inno Setup 6\ISCC.exe"),
    (Join-Path $env:ProgramFiles "Inno Setup 6\ISCC.exe")
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
$versionFile = Join-Path $root "version.py"
$utf8NoBom = New-Object System.Text.UTF8Encoding $false

function Step($text) { Write-Host "`n==> $text" -ForegroundColor Cyan }
function Assert-Ok($what) { if ($LASTEXITCODE -ne 0) { throw "$what failed (exit code $LASTEXITCODE)" } }

# ---------------------------------------------------------------- checks
Step "Checking"
if ($Version -notmatch '^\d+\.\d+(\.\d+)?$') { throw "Version must look like 1.4 or 1.4.1 (got '$Version')" }
if (-not (Test-Path $python)) { throw ".venv not found. Run: python -m venv .venv" }
if (-not (Test-Path (Join-Path $root "google_client.json"))) { throw "google_client.json is missing (Google sign-in needs it; it is not in git)" }
if (-not $iscc) { throw "Inno Setup 6 is not installed. Run: winget install JRSoftware.InnoSetup" }
$running = Get-Process -Name $appName -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$distDir*" }
if ($running) { throw "A build in $distDir is running. Close the app from the tray first." }

$previousTag = $null
if (-not $DryRun) {
    if (-not (Get-Command gh -ErrorAction SilentlyContinue)) { throw "GitHub CLI (gh) is not installed" }
    $branch = (git rev-parse --abbrev-ref HEAD).Trim(); Assert-Ok "git rev-parse"
    if ($branch -ne "master") { throw "Releases are made from master (you are on '$branch')" }
    $dirty = git status --porcelain; Assert-Ok "git status"
    if ($dirty) { throw "Uncommitted changes. Commit or stash them first:`n$($dirty -join "`n")" }
    git fetch --quiet --tags origin; Assert-Ok "git fetch"
    if (git tag --list $Version) { throw "Tag $Version already exists" }
    try { $previousTag = git describe --tags --abbrev=0 2>$null } catch { $previousTag = $null }
    if ($LASTEXITCODE -ne 0) { $previousTag = $null }
}

# ---------------------------------------------------------------- build
Step "Installing build tools"
& $python -m pip install --quiet --disable-pip-version-check -r requirements-build.txt; Assert-Ok "pip install"

$originalVersionFile = [System.IO.File]::ReadAllText($versionFile)
$newVersionFile = $originalVersionFile -replace '__version__\s*=\s*"[^"]*"', "__version__ = `"$Version`""
[System.IO.File]::WriteAllText($versionFile, $newVersionFile, $utf8NoBom)

try {
    if (Test-Path $distDir) { Remove-Item $distDir -Recurse -Force }
    $common = @(
        "--noconfirm", "--clean", "--log-level", "WARN", "--noconsole", "--name", $appName,
        "--icon", (Join-Path $root "icon.png"),
        "--add-data", "$(Join-Path $root 'fonts');fonts",
        "--add-data", "$(Join-Path $root 'icon.png');.",
        "--add-data", "$(Join-Path $root 'google_client.json');.",
        "--workpath", $workDir, "--specpath", $workDir
    )

    Step "Building $appName $Version (app folder)"
    & $python -m PyInstaller @common --onedir --distpath $folderDist (Join-Path $root "main.py")
    Assert-Ok "PyInstaller (folder)"
    & $python (Join-Path $root "tools\check_bundle.py") $exePath $Version; Assert-Ok "Bundle check (folder)"

    Step "Building $appName $Version (single exe for copies older than 2.4)"
    & $python -m PyInstaller @common --onefile --distpath $legacyDist (Join-Path $root "main.py")
    Assert-Ok "PyInstaller (single exe)"
    & $python (Join-Path $root "tools\check_bundle.py") $legacyExe $Version; Assert-Ok "Bundle check (single exe)"

    Step "Building the setup wizard"
    & $python -c "import sys; from PIL import Image; Image.open(sys.argv[1]).save(sys.argv[2], sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])" (Join-Path $root "icon.png") $icoPath
    Assert-Ok "Icon conversion"
    & $iscc /Q "/DAppVersion=$Version" "/DSourceDir=$appDir" "/DOutDir=$distDir" "/DIconFile=$icoPath" (Join-Path $root "installer.iss")
    Assert-Ok "Inno Setup"

    Step "Zipping the single exe"
    Compress-Archive -Path $legacyExe, (Join-Path $root "SYNC_SETUP.md") -DestinationPath $zipPath -CompressionLevel Optimal
    foreach ($file in @($setupPath, $zipPath)) {
        $sizeMb = [math]::Round((Get-Item $file).Length / 1MB, 1)
        Write-Host "Created $file ($sizeMb MB)"
    }
}
catch {
    [System.IO.File]::WriteAllText($versionFile, $originalVersionFile, $utf8NoBom)
    throw
}

if ($DryRun) {
    [System.IO.File]::WriteAllText($versionFile, $originalVersionFile, $utf8NoBom)
    Step "Dry run done. Nothing was committed or published."
    Write-Host "Setup: $setupPath"
    Write-Host "App folder: $appDir"
    exit 0
}

# ---------------------------------------------------------------- publish
if (-not $Notes) {
    $range = if ($previousTag) { "$previousTag..HEAD" } else { "HEAD" }
    $subjects = git log $range --no-merges --pretty=format:"- %s"; Assert-Ok "git log"
    $Notes = if ($subjects) { ($subjects -join "`n") } else { "Release $Version" }
}
$notesFile = Join-Path $workDir "release-notes.md"
[System.IO.File]::WriteAllText($notesFile, $Notes, $utf8NoBom)

Step "Committing version $Version"
if ($newVersionFile -ne $originalVersionFile) {
    git add version.py; Assert-Ok "git add"
    git commit --quiet -m "Release $Version"; Assert-Ok "git commit"
}
git tag $Version; Assert-Ok "git tag"

Step "Pushing"
git push --quiet origin master $Version; Assert-Ok "git push"

Step "Publishing GitHub release $Version"
gh release create $Version $setupPath $zipPath --title $Version --notes-file $notesFile --verify-tag; Assert-Ok "gh release create"

Step "Done"
gh release view $Version --json url --jq .url
