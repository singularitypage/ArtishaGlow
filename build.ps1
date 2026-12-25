param(
    [string]$Version = "1.0.0",
    [switch]$SkipZip
)
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot
Set-Location $root
$dist = Join-Path $root "dist"
$work = Join-Path $root "build\pyinstaller"
$spec = Join-Path $root "build"
$appName = "ArtishaGlow"

if (Test-Path $dist) { Remove-Item -Recurse -Force $dist }
if (Test-Path $work) { Remove-Item -Recurse -Force $work }
New-Item -ItemType Directory -Force (Join-Path $root "build") | Out-Null

$icon = Join-Path $root "src\artisha_glow\assets\app.ico"
$dataDir = Join-Path $root "src\artisha_glow\data"
$assetsDir = Join-Path $root "src\artisha_glow\assets"
$versionInfo = Join-Path $root "packaging\version_info.txt"
$entry = Join-Path $root "run_glow.py"

python -m PyInstaller --noconfirm --clean --onedir --windowed --name $appName --icon $icon --paths (Join-Path $root "src") --add-data "$dataDir;artisha_glow\data" --add-data "$assetsDir;artisha_glow\assets" --version-file $versionInfo --distpath $dist --workpath $work --specpath $spec $entry
if ($LASTEXITCODE -ne 0) { throw "PyInstaller завершился с ошибкой" }

$appDir = Join-Path $dist $appName
foreach ($name in @("README.md", "LICENSE", "CHANGELOG.md", "THIRD_PARTY_NOTICES.md")) {
    Copy-Item (Join-Path $root $name) (Join-Path $appDir $name) -Force
}
Copy-Item (Join-Path $root "licenses") (Join-Path $appDir "licenses") -Recurse -Force
if (Test-Path (Join-Path $root "docs")) { Copy-Item (Join-Path $root "docs") (Join-Path $appDir "docs") -Recurse -Force }

$releaseDir = Join-Path $root "release"
New-Item -ItemType Directory -Force $releaseDir | Out-Null
$bundleName = "$appName-$Version-windows-x64"
$bundle = Join-Path $releaseDir $bundleName
if (Test-Path $bundle) { Remove-Item -Recurse -Force $bundle }
Copy-Item $appDir $bundle -Recurse -Force
if (-not $SkipZip) {
    $zip = Join-Path $releaseDir "$bundleName.zip"
    if (Test-Path $zip) { Remove-Item -Force $zip }
    Compress-Archive -Path $bundle -DestinationPath $zip -CompressionLevel Optimal -Force
    Write-Host "ZIP: $zip ($([math]::Round((Get-Item $zip).Length / 1MB, 1)) MB)"
}
Write-Host "EXE: $(Join-Path $bundle "$appName.exe")"
