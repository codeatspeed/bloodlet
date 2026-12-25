# Installs the bloodlet binary for Windows from its GitHub release.
#
#   irm https://codeatspeed.github.io/bloodlet/install.ps1 | iex
#
# It downloads one archive and the release's checksums, compares them, and puts one file into
# %LOCALAPPDATA%\Programs\bloodlet. It needs no administrator and changes nothing else. Two variables
# change what it does:
#   BLOODLET_DIR       where to put the binary instead
#   BLOODLET_VERSION   a release such as v0.2.0, instead of the latest
# To uninstall, delete that file.

# Everything is in a function, so that a download cut short runs nothing, and `throw` leaves the
# window open.
function Install-Bloodlet {
  $ErrorActionPreference = 'Stop'
  $ProgressPreference = 'SilentlyContinue'
  # Windows PowerShell 5.1 may still offer older protocols first.
  [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

  # Windows on ARM runs the x64 build by itself.
  if (-not [Environment]::Is64BitOperatingSystem) { throw 'bloodlet: it needs 64-bit Windows.' }

  $releases = 'https://github.com/codeatspeed/bloodlet/releases'
  $from = if ($env:BLOODLET_VERSION) { "$releases/download/$env:BLOODLET_VERSION" } else { "$releases/latest/download" }
  $archive = 'bloodlet-windows-x64.zip'
  $dir = if ($env:BLOODLET_DIR) { $env:BLOODLET_DIR } else { Join-Path $env:LOCALAPPDATA 'Programs\bloodlet' }

  $tmp = Join-Path ([IO.Path]::GetTempPath()) ([IO.Path]::GetRandomFileName())
  New-Item -ItemType Directory -Path $tmp | Out-Null
  try {
    foreach ($file in $archive, 'SHA256SUMS') {
      Invoke-WebRequest -UseBasicParsing -Uri "$from/$file" -OutFile (Join-Path $tmp $file)
    }
    $want = Get-Content (Join-Path $tmp 'SHA256SUMS') | ForEach-Object { , ($_ -split '\s+') } | Where-Object { $_[1] -eq $archive } | ForEach-Object { $_[0] }
    $got = (Get-FileHash -Algorithm SHA256 (Join-Path $tmp $archive)).Hash
    if (-not $want -or $want -ne $got) { throw "bloodlet: the checksum of $archive is wrong. Nothing was installed." }

    Expand-Archive -Path (Join-Path $tmp $archive) -DestinationPath (Join-Path $tmp 'out')
    $exe = Join-Path $tmp 'out\bloodlet.exe'
    $version = & $exe --version
    if ($LASTEXITCODE -ne 0) { throw 'bloodlet: the binary does not run on this machine. Nothing was installed.' }
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $to = Join-Path $dir 'bloodlet.exe'
    try { Copy-Item -Force $exe $to } catch { throw "bloodlet: cannot replace $to. If bloodlet is running, quit it first." }
  } finally {
    Remove-Item -Recurse -Force $tmp
  }

  Write-Output "Installed $version as $to"
  if (($env:PATH -split ';') -contains $dir) { Write-Output 'Try it: bloodlet --demo' }
  else {
    Write-Output "$dir is not on your PATH yet. To add it, run this and open a new window:"
    Write-Output "  [Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path', 'User') + ';$dir', 'User')"
  }
}

Install-Bloodlet
