# Export one case revision's print files from pi_tester_integrated.scad into "Rev N\".
# Usage:  .\export_rev.ps1 8
# (PowerShell 5.1 strips the inner quotes of -D part="x" when calling a native exe, hence the \" escapes.)
param([Parameter(Mandatory = $true)][int]$Rev)
# Not "Stop": OpenSCAD prints its normal progress on stderr, which PowerShell 5.1 would treat as fatal.
# Each export is checked by looking for its output file instead.
$ErrorActionPreference = "Continue"
Set-Location $PSScriptRoot
$scad = "C:\Program Files\OpenSCAD\openscad.exe"
$out = Join-Path $PSScriptRoot "Rev $Rev"
New-Item -ItemType Directory -Force $out | Out-Null

$jobs = @(
    @("integrated_front.stl",              @('-D', 'part=\"print_front\"')),
    @("integrated_front_text.stl",         @('-D', 'part=\"print_text\"')),
    @("integrated_front_no_lettering.stl", @('-D', 'part=\"print_front\"', '-D', 'label_cut=false')),
    @("integrated_back.stl",               @('-D', 'part=\"print_back\"'))
)
foreach ($j in $jobs) {
    $t = Get-Date
    Remove-Item (Join-Path $out $j[0]) -ErrorAction SilentlyContinue
    & $scad -o (Join-Path $out $j[0]) -D "rev=$Rev" @($j[1]) pi_tester_integrated.scad 2>&1 | Select-String -Pattern "ERROR|WARNING"
    if (-not (Test-Path (Join-Path $out $j[0]))) { throw "export failed: $($j[0])" }
    "{0,-36} {1,6:N0} s" -f $j[0], ((Get-Date) - $t).TotalSeconds
}
