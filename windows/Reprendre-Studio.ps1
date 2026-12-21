#requires -Version 5.1
# Une seule tentative, sans navigateur, installation ni changement réseau.
[CmdletBinding()]
param([switch]$VerificationSeule)

. (Join-Path $PSScriptRoot 'Studio-Maison.ps1')

function Get-StudioMusicAddress {
    param([string]$VMmac)
    if ($VMmac -notmatch '^[a-f0-9]{12}$') { return }
    $adresses = @(Get-StudioNeighbors $VMmac | Sort-Object -Unique)
    foreach ($adresse in $adresses) {
        try {
            # Aucun accès authentifié. Le relais Python vérifiera ensuite le server_id enregistré.
            $info = Invoke-RestMethod -UseBasicParsing -Uri "http://${adresse}:8095/info" `
                -MaximumRedirection 0 -TimeoutSec 3 -ErrorAction Stop
            if ($info.server_id -and $info.homeassistant_addon -eq $true -and
                $info.onboard_done -eq $true -and $info.status -eq 'running' -and
                $adresse -in @(Get-StudioNeighbors $VMmac)) {
                return $adresse
            }
        } catch { continue }
    }
    # Après démarrage ou changement DHCP, amorcer le cache pour le prochain passage.
    Update-StudioNeighbors
}

function Resume-Studio {
    param([string]$Folder, [switch]$Verifier)
    if (-not (Test-Path -LiteralPath (Join-Path $Folder 'machine.id') -PathType Leaf)) {
        throw 'Installation Studio Maison manquante.'
    }
    $script:VBox = Find-VBox
    if (-not $script:VBox) { throw 'VirtualBox introuvable.' }
    Assert-VBoxService
    if ((Invoke-VBox @('--version')) -notmatch '^7\.') { throw 'VirtualBox 7.x requis.' }
    $mode = if ($Verifier) { 'Verification' } else { 'Reprise' }
    # Le lanceur manuel a déjà créé ce verrou. Ne pas modifier le dossier de la VM.
    $lock = [IO.File]::Open((Join-Path $Folder 'installation.lock'), 'Open', 'ReadWrite', 'None')
    try { $mac = Start-StudioVM $Folder $VmName -Mode $mode }
    finally { $lock.Dispose() }
    if ($mac) { Get-StudioMusicAddress $mac }
}

if ($MyInvocation.InvocationName -ne '.') {
    $ProgressPreference = 'SilentlyContinue'
    try {
        $dossier = Join-Path $env:LOCALAPPDATA 'StudioMaison'
        $ip = Resume-Studio $dossier -Verifier:$VerificationSeule 2>$null 3>$null 6>$null
        if (-not $ip) {
            [Console]::Error.WriteLine('STUDIO_WAIT: VM ou API Music Assistant en preparation.')
            exit 2
        }
        [Console]::Out.WriteLine("STUDIO_IP=$ip")
    } catch {
        [Console]::Error.WriteLine('STUDIO_VM: verifier VirtualBox, les fichiers du kit, le pont et la VM.')
        exit 1
    }
}
