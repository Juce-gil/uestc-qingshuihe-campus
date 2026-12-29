[CmdletBinding()]
param(
 [string]$OutputDir=(Join-Path $PSScriptRoot 'Build'),
 [string]$PreviewDir=''
)
$ErrorActionPreference='Stop'
$OutputDir=[IO.Path]::GetFullPath($OutputDir)
if (!(Test-Path -LiteralPath (Join-Path $OutputDir 'Guide'))){
 $assets=Join-Path $PSScriptRoot 'Guide'
 if (!(Test-Path -LiteralPath $assets)) {throw 'Place the Guide folder next to this script before building.'}
 $null=New-Item -ItemType Directory -Path $OutputDir -Force
 Copy-Item -LiteralPath $assets -Destination $OutputDir -Recurse -Force
}
$net="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319"
$wpf="$net\WPF"
$sc="$net\csc.exe"
$path=Join-Path $OutputDir '清水河漫游.exe'
if (!(Test-Path -LiteralPath $sc)) {throw 'The .NET Framework C# compiler was not found.'}
$flags=@('/target:winexe','/platform:anycpu','/nologo','/optimize+','/codepage:65001',"/out:$path","/reference:$wpf/PresentationFramework.dll","/reference:$wpf/PresentationCore.dll","/reference:$wpf/WindowsBase.dll","/reference:$net/System.Xaml.dll")
$icon=Join-Path $PSScriptRoot 'Ginkgo.ico'
if(Test-Path -LiteralPath $icon){$flags+="/win32icon:$icon"}
& $sc @flags (Join-Path $PSScriptRoot 'Welcome.cs')
if($LASTEXITCODE){throw "Compiler failed $LASTEXITCODE"}
if($PreviewDir){
 $dir=[IO.Path]::GetFullPath($PreviewDir)
 $p=Start-Process -FilePath $path -WorkingDirectory $OutputDir -ArgumentList "--preview",('"'+$dir+'"') -WindowStyle Hidden -PassThru -Wait
 if($p.ExitCode){throw "Preview failed. See $OutputDir/PreviewError.txt"}
 Write-Output "Rendered $((Get-ChildItem -Path "$dir/*.png").Count) windows. $((Get-Content -LiteralPath "$dir/landmarks.txt").Count) landmarks and $((Get-Content -LiteralPath "$dir/profiles.txt").Count) profiles."
}
Write-Output $path

