# Let WireHound reach an iperf3 server on this Windows PC: inbound TCP 5201, from your own LAN only,
# on private networks only. Run in an elevated PowerShell, giving your LAN, e.g.:
#   .\iperf3_firewall_rule.ps1 -Lan 192.168.1.0/24
# Remove later with:  Remove-NetFirewallRule -DisplayName "iperf3 server (WireHound LAN test)"
param(
    [Parameter(Mandatory = $true)] [string] $Lan,
    # iperf3 installed with:  winget install ar51an.iPerf3
    [string] $Exe = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\ar51an.iPerf3_Microsoft.Winget.Source_8wekyb3d8bbwe\iperf3.exe"
)
Remove-NetFirewallRule -DisplayName "iperf3 server (WireHound LAN test)" -ErrorAction SilentlyContinue
New-NetFirewallRule -DisplayName "iperf3 server (WireHound LAN test)" -Direction Inbound -Protocol TCP -LocalPort 5201 `
    -RemoteAddress $Lan -Profile Private -Program $Exe -Action Allow | Out-Null
"Firewall rule added for $Lan"
