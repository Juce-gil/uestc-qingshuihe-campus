[CmdletBinding()]
param(
  [string]$Editor = '',
  [ValidateSet('Day','Dusk','Night','Campus')][string]$Scene = 'Day',
  [switch]$Play,
  [switch]$Flight,
  [switch]$CheckOnly,
  [ValidateSet('Auto','Economy','Quality')][string]$Quality='Auto'
)
$ErrorActionPreference='Stop'
$Root=$PSScriptRoot
$project=Join-Path $Root 'QingCampus.uproject'
$map=Join-Path $Root ("Content/Qing/Maps/"+$Scene+".umap")
if (-not (Test-Path -LiteralPath $project -PathType Leaf)) { throw 'Missing QingCampus.uproject' }
if (-not (Test-Path -LiteralPath $map -PathType Leaf)) { throw "Missing native map $Scene in Content/Qing/Maps" }
$body=Get-ChildItem -LiteralPath (Join-Path $Root 'Content/Qing/Geometry') -File -Recurse -Filter '*.uasset'
if ($body.Count -lt 372) {throw "Campus mesh inventory is incomplete ($($body.Count)). Extract the entire archive."}
Write-Output "Verified $Scene level and $($body.Count) Unreal mesh assets."
if ($Editor -eq '') {
  $candidates = [System.Collections.Generic.List[string]]::new()
  if ($env:UE_EDITOR) { $candidates.Add($env:UE_EDITOR) }
  $candidates.Add('E:\Epic Games\UE_5.5\Engine\Binaries\Win64\UnrealEditor.exe')
  $registered = Get-ChildItem 'HKLM:\SOFTWARE\EpicGames\Unreal Engine' -ErrorAction SilentlyContinue | Sort-Object PSChildName -Descending
  foreach ($key in $registered) {
    $e = Get-ItemProperty -LiteralPath $key.PSPath
    if ($e.InstalledDirectory) { $candidates.Add((Join-Path $e.InstalledDirectory 'Engine/Binaries/Win64/UnrealEditor.exe')) }
  }
  $custom = Get-Item 'HKCU:\SOFTWARE\Epic Games\Unreal Engine\Builds' -ErrorAction SilentlyContinue
  if ($custom) {
    foreach ($k in $custom.GetValueNames()) {
      if ($custom.GetValue($k)) { $candidates.Add((Join-Path $custom.GetValue($k) 'Engine/Binaries/Win64/UnrealEditor.exe')) }
    }
  }
  foreach ($drive in Get-PSDrive -PSProvider FileSystem) {
    foreach ($base in @('Program Files/Epic Games','Epic Games','')) {
      $loc = Join-Path $drive.Root $base
      $list = Get-ChildItem -Path $loc -Filter 'UE_5.*' -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending
      foreach ($item in $list) { $candidates.Add((Join-Path $item.FullName 'Engine/Binaries/Win64/UnrealEditor.exe')) }
    }
  }
  $Editor = $candidates | Where-Object {Test-Path -LiteralPath $_ -PathType Leaf} | Select-Object -First 1
}
if (-not $Editor -or -not (Test-Path -LiteralPath $Editor -PathType Leaf)) {
  $msg='UnrealEditor.exe not found. Specify -Editor "D:\Epic Games\UE_5.5\Engine\Binaries\Win64\UnrealEditor.exe".'
  throw $msg
}
Write-Output "Unreal Editor $Editor"
if ($CheckOnly) { return }
$localCache = Join-Path $Root 'Saved/LocalCache'
$temp = Join-Path $Root 'Saved/SessionTemp'
$null=New-Item -ItemType Directory -Force -Path $localCache,$temp
[Environment]::SetEnvironmentVariable('UE-LocalDataCachePath',$localCache,'Process')
$env:TEMP=$temp
$env:TMP=$temp
$env:PYTHONPATH=$null
$env:PYTHONHOME=$null
$flags = @(('"'+$project+'"'),"/Game/Qing/Maps/$Scene",'-d3d11','-NoLiveCoding','-NoSourceControl','-NoP4')
if ($Flight) {
  $Play=$true
  $flags[1]+='?game=/Game/Qing/Flight/BP_GlideMode.BP_GlideMode_C'
}
if ($Play) {
  $flags += @('-game','-windowed','-ResX=1600','-ResY=900','-NoSplash','-NoScreenMessages')
  if ($Quality -eq 'Economy') {
    $flags += '-ExecCmds="sg.ShadowQuality 1,sg.EffectsQuality 1,sg.PostProcessQuality 1,r.ScreenPercentage 80,t.MaxFPS 60"'
  } elseif ($Quality -eq 'Quality') {
    $flags += '-ExecCmds="sg.ShadowQuality 3,sg.EffectsQuality 3,sg.PostProcessQuality 3,r.ScreenPercentage 100,t.MaxFPS 60"'
  } else {
    $flags += '-ExecCmds="sg.ShadowQuality 2,sg.EffectsQuality 2,sg.PostProcessQuality 3,r.ScreenPercentage 100,r.Shadow.CSM.MaxCascades 2,r.Shadow.MaxCSMResolution 1536,r.Shadow.DistanceScale 0.72,r.SSR.Quality 2,r.AmbientOcclusionLevels 1,t.MaxFPS 60"'
  }
}
Start-Process -FilePath $Editor -ArgumentList $flags -WorkingDirectory $Root -WindowStyle Normal
