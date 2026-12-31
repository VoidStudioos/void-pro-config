<#
.SYNOPSIS
  Apply or restore Iranian DNS resolvers (Shecan / Electro / Radar) on Windows.
.DESCRIPTION
  Saves previous DNS settings before changing anything so you can restore anytime.
  Must be run in an Administrator PowerShell window.
.EXAMPLE
  .\set-dns-windows.ps1 -Mode apply
  .\set-dns-windows.ps1 -Mode restore
  .\set-dns-windows.ps1 -Mode apply -Adapter "Wi-Fi" -Servers "178.22.122.100","185.51.200.2"
#>
param(
    [ValidateSet("apply", "restore", "status")]
    [string]$Mode = "apply",
    [string]$Adapter = "Wi-Fi",
    [string[]]$Servers = @("178.22.122.100", "185.51.200.2", "78.157.42.100", "10.202.10.202")
)

$BackupFile = Join-Path $PSScriptRoot "dns-backup.json"

function Assert-Admin {
    $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $isAdmin) {
        Write-Host "[!] Please run PowerShell as Administrator to modify DNS settings." -ForegroundColor Yellow
        exit 1
    }
}

if ($Mode -eq "status") {
    Get-DnsClientServerAddress -AddressFamily IPv4 -InterfaceAlias $Adapter | ForEach-Object {
        Write-Host "$($_.InterfaceAlias): $($_.ServerAddresses -join ', ')"
    }
    exit 0
}

Assert-Admin

if ($Mode -eq "apply") {
    $cur = (Get-DnsClientServerAddress -AddressFamily IPv4 -InterfaceAlias $Adapter).ServerAddresses
    @{ adapter = $Adapter; previous = @($cur) } | ConvertTo-Json | Set-Content -Path $BackupFile -Encoding UTF8
    Set-DnsClientServerAddress -InterfaceAlias $Adapter -ServerAddresses $Servers
    Clear-DnsClientCache
    Write-Host "[+] Backup saved to $BackupFile (previous: $($cur -join ', '))" -ForegroundColor Green
    Write-Host "[+] Applied DNS resolvers on '$Adapter': $($Servers -join ', ')" -ForegroundColor Green
} elseif ($Mode -eq "restore") {
    if (Test-Path $BackupFile) {
        $bak = Get-Content -Raw -Path $BackupFile | ConvertFrom-Json
        if ($bak.previous -and $bak.previous.Count -gt 0 -and $bak.previous[0] -ne "192.168.1.1") {
            Set-DnsClientServerAddress -InterfaceAlias $Adapter -ServerAddresses $bak.previous
            Write-Host "[+] Restored DNS on '$Adapter': $($bak.previous -join ', ')" -ForegroundColor Green
        } else {
            Set-DnsClientServerAddress -InterfaceAlias $Adapter -ResetServerAddresses
            Write-Host "[+] Reset DNS on '$Adapter' back to DHCP (automatic)." -ForegroundColor Green
        }
    } else {
        Set-DnsClientServerAddress -InterfaceAlias $Adapter -ResetServerAddresses
        Write-Host "[+] Reset DNS on '$Adapter' back to DHCP (automatic)." -ForegroundColor Green
    }
    Clear-DnsClientCache
}
