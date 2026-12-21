#requires -Version 5.1
# Tests du pont entre l’application et PowerShell. Ni installation, ni compte, ni réseau.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Preparer-Foyer.ps1')

function Assert-Foyer {
    param([bool]$Test, [string]$Detail)
    if (-not $Test) { throw "Échec de la préparation du foyer. $Detail" }
}

$ancienProfil = $env:LOCALAPPDATA
$racine = Join-Path ([IO.Path]::GetTempPath()) ('Studio-Assistant-' + [guid]::NewGuid().ToString('N'))
$dossierTest = Join-Path $racine 'StudioMaison'
$vmTest = Join-Path $dossierTest $VmName
$disqueTest = Join-Path $vmTest 'StudioMaison.vdi'
$actions = @()
$installe = $false
$serviceBloque = $false
$uuid = $null
$etatVm = 'poweroff'
$pontTest = ''
$web = $false
$macChange = $false
$visites = 0
$source = 'autre'
$automatique = $true

# Exercer le chemin Oracle du bureau avant de remplacer Install-VBox pour les essais de VM.
& {
    function Get-Command { throw 'WinGet ne doit pas être utilisé depuis le bureau.' }
    function Receive-CheckedFile {
        param($Uri, $Destination, $Sha256)
        Assert-Foyer ($Uri -like 'https://download.virtualbox.org/*' -and $Sha256 -match '^[a-f0-9]{64}$') 'Source Oracle.'
    }
    function Find-VBox { return 'Installation simulée' }
    function Get-AuthenticodeSignature {
        param($FilePath)
        return [pscustomobject]@{Status=$signatureTest; SignerCertificate=[pscustomobject]@{Subject='Oracle Corporation'}}
    }
    function Start-Process {
        param($FilePath, [switch]$Wait, [switch]$PassThru)
        Assert-Foyer ($Wait -and $PassThru -and $FilePath -like '*Win.exe' -and $signatureTest -eq 'Valid') 'Validation de la signature.'
        return [pscustomobject]@{ExitCode=0}
    }
    $signatureTest = 'Invalid'
    $refus = $false
    try { Install-VBox $racine -Bureau 6>$null } catch { $refus = $_.Exception.Message -like '*signature Oracle*' }
    Assert-Foyer $refus 'Signature invalide non refusée.'
    $signatureTest = 'Valid'
    Install-VBox $racine -Bureau 6>$null
}

function Read-Host { throw 'Invite console interdite.' }
function Start-Process { throw 'Processus réel interdit.' }
function Invoke-WebRequest { throw 'Réseau interdit.' }
function Get-CimInstance {
    param($Namespace, $ClassName, $Filter, $Property)
    switch ($ClassName) {
        'Win32_ComputerSystem' { [pscustomobject]@{HypervisorPresent=$true; TotalPhysicalMemory=16GB; NumberOfLogicalProcessors=4} }
        'Win32_Processor' { [pscustomobject]@{VirtualizationFirmwareEnabled=$false} }
        'MSFT_NetRoute' { foreach ($i in 8,42) { [pscustomobject]@{InterfaceIndex=$i} } }
        'MSFT_NetAdapter' { foreach ($i in 8,42,99) { [pscustomobject]@{InterfaceIndex=$i; Name="Réseau $i"} } }
        default { throw 'Classe non simulée.' }
    }
}
function Get-PSDrive { param($Name) [pscustomobject]@{Free=64GB} }
function Get-StudioAdapters { throw 'Le diagnostic devait filtrer directement les cartes actives.' }
function Find-VBox { if ($script:installe) { 'Installation simulée' } }
function Assert-VBoxService { if ($script:serviceBloque) { throw 'VBoxSDS désactivé' } }
function Install-VBox {
    param($Folder, [switch]$Bureau)
    Assert-Foyer ($Bureau -and $Folder -eq $script:dossierTest) 'Mode installation incorrect.'
    $script:actions += 'installer'
    $script:installe = $true
    'Bruit de WinGet à ne pas renvoyer en JSON'
}
function Get-ActiveBridges {
    foreach ($i in 8,42) { [pscustomobject]@{Index=$i; Alias="Réseau $i"; Bridge="Pont $i"} }
}
function Get-HaSourceDisk {
    param($Folder)
    Assert-Foyer ($Folder -eq $script:dossierTest) 'Répertoire inattendu.'
    $chemin = Join-Path $Folder 'fictif.vdi'
    [IO.File]::WriteAllText($chemin, 'source fictive')
    return $chemin
}
function Invoke-VBox {
    param([string[]]$Arguments)
    $operation = $Arguments[0]
    $script:actions += $operation
    switch ($operation) {
        '--version' { '7.2.0' }
        'list' { if ($script:uuid) { '"{0}" {{{1}}}' -f $VmName,$script:uuid } }
        'createvm' {
            $script:uuid = $Arguments[([Array]::IndexOf($Arguments,'--uuid')+1)]
            $null = [IO.Directory]::CreateDirectory($script:vmTest)
            'Sortie du gestionnaire de VM'
        }
        'modifyvm' {
            $script:pontTest = $Arguments[([Array]::IndexOf($Arguments,'--bridgeadapter1')+1)]
        }
        'storagectl' { }
        'clonemedium' { [IO.File]::WriteAllText($script:disqueTest,'disque simulé') }
        'storageattach' { }
        'showvminfo' {
            'name="{0}"' -f $VmName
            'UUID="{0}"' -f $script:uuid
            'VMState="{0}"' -f $script:etatVm
            'nic1="bridged"'
            'bridgeadapter1="{0}"' -f $script:pontTest
            'cableconnected1="on"'
            'macaddress1="080027ABCDEF"'
            '"SATA-0-0"="{0}"' -f $script:disqueTest.Replace('\','\\')
        }
        'startvm' {
            Assert-Foyer (($Arguments -join ' ') -eq "startvm $script:uuid --type headless") 'Lancement silencieux attendu.'
            $script:etatVm = 'running'
        }
        default { throw 'Commande interdite.' }
    }
}
function Update-StudioNeighbors { throw 'Résolution non simulée interdite.' }
function Get-StudioNeighbors {
    param($VMmac)
    Assert-Foyer ($VMmac -eq '080027ABCDEF') 'Mauvaise carte virtuelle.'
    $script:visites++
    if ($script:macChange -and $script:visites -gt 1) { return }
    return '192.168.10.8'
}
function Get-HomePage {
    param($Address, $TimeoutSec)
    Assert-Foyer ($Address -eq '192.168.10.8' -and $TimeoutSec -eq 1) 'Contrôle web non borné.'
    if ($script:web) { return "http://${Address}:8123" }
}
function Get-AlexaEtatBureau {
    return [pscustomobject]@{ok=$true; message='Simulation'; demarrage=$script:automatique; sourceDemarrage=$script:source}
}
function Set-AlexaDemarrage {
    param($Mode)
    $script:actions += $Mode
    $script:automatique = $Mode -eq 'Activer'
    $script:source = if ($script:automatique) { 'tache' } else { 'aucun' }
}
function Appeler-Foyer {
    param([string]$Operation, [string]$Interface='0')
    $resultat = @(Invoke-Foyer $Operation $Interface 3>$null 6>$null)
    Assert-Foyer ($resultat.Count -eq 1) 'Une seule réponse attendue.'
    $json = $resultat[0] | ConvertTo-Json -Compress -Depth 4
    Assert-Foyer (-not ($json.Contains($script:racine) -or $json.Contains('WinGet') -or $json -match '[\r\n]')) 'Réponse non nettoyée.'
    return ($json | ConvertFrom-Json)
}

try {
    $env:LOCALAPPDATA = $racine
    $pc = Appeler-Foyer Diagnostic
    Assert-Foyer ($pc.ok -and -not $pc.virtualbox -and -not $pc.vm -and $pc.cartes.Count -eq 2) 'Diagnostic initial.'
    Assert-Foyer ($pc.cartes[1].index -eq 42 -and $pc.cartes[1].nom -eq 'Réseau 42') 'Identifiants réels des interfaces.'
    foreach ($idx in '0','-1','abc','99') {
        Assert-Foyer (-not (Appeler-Foyer Installer $idx).ok) 'Choix du réseau obligatoire ou index invalide.'
    }
    Assert-Foyer (-not (Appeler-Foyer Detecter).ok) 'VM manquante.'
    Assert-Foyer (-not (Appeler-Foyer Inconnue).ok) 'Action inconnue.'
    Assert-Foyer ((Appeler-Foyer Demarrage).sourceDemarrage -eq 'autre') 'Conflit de copie.'
    foreach ($mode in 'Activer','Desactiver') {
        Assert-Foyer (-not (Appeler-Foyer $mode).ok) 'Copie étrangère modifiée.'
    }
    Assert-Foyer ($actions.Count -eq 0 -and -not (Test-Path -LiteralPath $racine)) 'Mutation avant validation.'

    $reponse = Appeler-Foyer Installer 42
    Assert-Foyer ($reponse.ok -and $reponse.vm -and $reponse.virtualbox -and -not $reponse.adresse) 'Création sans attente.'
    Assert-Foyer ($pontTest -eq 'Pont 42' -and $etatVm -eq 'running') 'Choix du pont.'
    $actions = @()
    Assert-Foyer (-not (Appeler-Foyer Detecter).ok) 'Serveur encore indisponible.'
    Assert-Foyer (-not (Appeler-Foyer Installer 8).ok) 'Changement de carte avec machine en marche.'
    $web = $true
    $accueil = Appeler-Foyer Detecter
    Assert-Foyer ($accueil.ok -and $accueil.adresse -eq '192.168.10.8' -and $accueil.port -eq 8123) 'Détection du serveur.'
    Assert-Foyer ((Appeler-Foyer Installer).ok) 'Relance avec pont existant.'
    Assert-Foyer (-not ($actions | Where-Object { $_ -notin 'list','showvminfo','--version' })) 'Modification pendant la reprise.'
    $visites = 0
    $macChange = $true
    Assert-Foyer (-not (Appeler-Foyer Detecter).ok) 'Perte de la correspondance MAC.'
    $macChange = $false
    $serviceBloque = $true
    $refus = Appeler-Foyer Diagnostic
    Assert-Foyer (-not $refus.ok -and $refus.message -match 'VBoxSDS') 'Service désactivé.'
    $serviceBloque = $false
    $source = 'aucun'
    $automatique = $false
    Assert-Foyer ((Appeler-Foyer Activer).demarrage) 'Activation non confirmée.'
    Assert-Foyer (-not (Appeler-Foyer Desactiver).demarrage) 'Désactivation non confirmée.'
    $uuid = '00000000-0000-0000-0000-000000000001'
    Assert-Foyer (-not (Appeler-Foyer Installer 42).ok) 'Machine homonyme non refusée.'
    Assert-Foyer (-not (Appeler-Foyer Detecter).ok) 'Machine étrangère consultée.'
    [IO.File]::WriteAllText((Join-Path $dossierTest 'configuree.id'), $uuid)
    $incomplet = Appeler-Foyer Diagnostic
    Assert-Foyer (-not $incomplet.ok -and -not $incomplet.vm) 'Identité incomplète déclarée installée.'
} finally {
    $env:LOCALAPPDATA = $ancienProfil
    if ((Test-Path -LiteralPath $racine) -and (Resolve-Path -LiteralPath $racine).ProviderPath -eq $racine -and
        (Split-Path -Leaf $racine) -match '^Studio-Assistant-[a-f0-9]{32}$' -and
        (Split-Path -Parent $racine) -eq [IO.Path]::GetTempPath().TrimEnd('\')) {
        [IO.Directory]::Delete($racine, $true)
    }
}
Write-Host 'OK. Assistant hors ligne, choix du pont, VM, détection et démarrage vérifiés par simulation.'
