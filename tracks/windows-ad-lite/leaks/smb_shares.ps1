Write-Verbose "audit"
$ErrorActionPreference = 'Stop'
$share_name = "AuditPublic"
$share = Get-SmbShare -Name $share_name -ErrorAction SilentlyContinue
if ($null -ne $share) {
    $share | Select-Object Name, Path, Description
} else {
    Write-Output "Compartilhamento em revisao: $share_name"
}
