#requires -Version 5.1
# Essais hors ligne de la machine, sans VirtualBox, Pester ni téléchargement.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Studio-Maison.ps1')

function Assert-Studio {
    param([bool]$Condition, [string]$Message)
    if (-not $Condition) { throw "Échec du test. $Message" }
}

function Assert-Appels {
    param([string]$Attendus)
    $obtenus = $script:appels -join ','
    Assert-Studio ($obtenus -ceq $Attendus) "Appels attendus [$Attendus], reçus [$obtenus]."
    $script:appels = @()
}

function Assert-RefusMachine {
    param([string]$Dossier, [string]$Motif, [string]$AppelsAttendus)
    $erreur = ''
    try { $null = Start-StudioVM $Dossier $VmName }
    catch { $erreur = $_.Exception.Message }
    Assert-Studio ($erreur -match $Motif) "Refus attendu [$Motif], reçu [$erreur]."
    Assert-Appels $AppelsAttendus
}

function Get-ValeurOption {
    param([string[]]$Liste, [string]$Option)
    $index = [Array]::IndexOf($Liste, $Option)
    Assert-Studio ($index -ge 0 -and $index + 1 -lt $Liste.Count) "Option manquante $Option."
    return $Liste[$index + 1]
}

# Ces fonctions remplacent uniquement les interfaces externes du script importé.
function Get-Service {
    param($Name, $ErrorAction)
    if ($Name -ne 'VBoxSDS') { throw 'Service inattendu.' }
    if ($script:modeService) { [pscustomobject]@{StartType=$script:modeService; Status='Stopped'} }
}

foreach ($modeService in @($null, 'Manual', 'Automatic', 'Disabled')) {
    $refus = $false
    try { Assert-VBoxService } catch {
        if ($_.Exception.Message -notlike '*VBoxSDS*Manuel*') { throw }
        $refus = $true
    }
    Assert-Studio ($refus -eq ($modeService -eq 'Disabled')) 'Diagnostic du service VirtualBox.'
}

function Get-ActiveBridges {
    return [pscustomobject]@{ Alias = 'Ethernet 3'; Bridge = 'Carte fictive 1'; Index = 42 }
}

function Select-StudioBridge {
    $script:appels += 'pont'
    return [pscustomobject]@{ Alias = 'Ethernet 3'; Bridge = 'Carte fictive 1'; Index = 42 }
}

function Get-HaSourceDisk {
    param([string]$Folder)
    $script:appels += 'source'
    Assert-Studio ($Folder -ceq $script:racine) 'Dossier source inattendu.'
    [IO.File]::WriteAllText($script:sourceTest, 'VDI simulé')
    return $script:sourceTest
}

function Invoke-VBox {
    param([string[]]$Arguments)
    $commande = $Arguments[0]
    $script:appels += $commande
    if ($commande -in 'modifyvm','storagectl','storageattach','showvminfo','startvm') {
        Assert-Studio ($Arguments[1] -eq $script:uuidTest) "Mauvaise cible pour $commande."
    }
    switch ($commande) {
        'list' {
            Assert-Studio ($Arguments[1] -eq 'vms') 'Liste VirtualBox inattendue.'
            '"Autre VM" {00000000-0000-0000-0000-000000000001}'
            if ($script:uuidTest) { '"{0}" {{{1}}}' -f $VmName, $script:uuidTest }
        }
        'createvm' {
            Assert-Studio (-not $script:uuidTest) 'Une machine existe déjà.'
            Assert-Studio ((Get-ValeurOption $Arguments '--basefolder') -ceq $script:racine) 'Dossier de VM incorrect.'
            Assert-Studio ((Get-ValeurOption $Arguments '--name') -ceq $VmName) 'Nom de VM incorrect.'
            $script:uuidTest = ([guid](Get-ValeurOption $Arguments '--uuid')).ToString()
            [void][IO.Directory]::CreateDirectory($script:repertoireVm)
        }
        'modifyvm' {
            if ($Arguments.Count -eq 4 -and $Arguments[2] -eq '--bridgeadapter1') {
                $script:pontTeste = $Arguments[3]
                return
            }
            $options = @{'--firmware'='efi'; '--nic1'='bridged'; '--bridgeadapter1'='Carte fictive 1'
                         '--cpus'='2'; '--memory'='4096'; '--boot1'='disk'}
            foreach ($option in $options.Keys) {
                Assert-Studio ((Get-ValeurOption $Arguments $option) -eq $options[$option]) "Réglage incorrect $option."
            }
        }
        'storagectl' {
            Assert-Studio ((Get-ValeurOption $Arguments '--name') -eq 'SATA') 'Contrôleur incorrect.'
        }
        'clonemedium' {
            Assert-Studio ($Arguments[2] -ceq $script:sourceTest -and $Arguments[3] -ceq $script:disqueTest) 'Clonage inattendu.'
            [IO.File]::Copy($script:sourceTest, $script:disqueTest, $false)
        }
        'storageattach' {
            Assert-Studio ((Get-ValeurOption $Arguments '--medium') -ceq $script:disqueTest) 'Disque incorrect.'
            Assert-Studio ((Get-ValeurOption $Arguments '--storagectl') -eq 'SATA') 'Connexion SATA manquante.'
            $script:disqueAttache = $script:disqueTest
        }
        'showvminfo' {
            Assert-Studio ($Arguments -contains '--machinereadable') 'Format de sortie inattendu.'
            'name="{0}"' -f $VmName
            'UUID="{0}"' -f $script:uuidTest
            'VMState="{0}"' -f $script:etatTest
            'nic1="bridged"'
            'bridgeadapter1="{0}"' -f $script:pontTeste
            'cableconnected1="{0}"' -f $script:cableTeste
            'macaddress1="080027ABCDEF"'
            '"SATA-0-0"="{0}"' -f $script:disqueAttache.Replace('\','\\')
        }
        'startvm' {
            Assert-Studio ($script:etatTest -in 'poweroff','saved') 'Tentative de redémarrage non autorisée.'
            $script:etatTest = 'running'
        }
        default { throw "Commande VirtualBox inattendue $commande." }
    }
}

$infos = Read-VBoxInfo @('name="Studio Maison"', 'VMState="running"', 'texte ignoré',
                         '"SATA-0-0"="C:\\Essai = 1\\StudioMaison.vdi"', 'memory=4096')
Assert-Studio ($infos.name -ceq 'Studio Maison' -and $infos.VMState -eq 'running') 'Lecture des propriétés simples.'
Assert-Studio ($infos['SATA-0-0'] -ceq 'C:\\Essai = 1\\StudioMaison.vdi') 'Clé entre guillemets ou chemin mal lu.'

$guidTest = 'b7ff5235-9452-48c7-8ed9-a2210be11ef3'
$cartes = @([pscustomobject]@{ InterfaceGuid = $guidTest; Name = 'Ethernet 3'; ifIndex = 42 })
$lignes = @('Name: Carte déconnectée', 'GUID: 00000000-0000-0000-0000-000000000002', '',
            'Nom : Carte fictive 1', (' GUID : {' + $guidTest.ToUpperInvariant() + '}'))
$ponts = @(Get-BridgeList $lignes $cartes)
Assert-Studio ($ponts.Count -eq 1 -and $ponts[0].Alias -eq 'Ethernet 3' -and $ponts[0].Index -eq 42 -and
               $ponts[0].Bridge -eq 'Carte fictive 1') 'Association du pont par GUID.'
Assert-Studio (@(Get-BridgeList $lignes @()).Count -eq 0) 'Pont sans carte active.'

$racine = Join-Path ([IO.Path]::GetTempPath()) ('Studio Maison - essai ' + [guid]::NewGuid().ToString('N'))
$repertoireVm = Join-Path $racine $VmName
$disqueTest = Join-Path $repertoireVm 'StudioMaison.vdi'
$sourceTest = Join-Path $racine 'copie source.vdi'
$appels = @()
$pontTeste = 'Carte fictive 1'
$cableTeste = 'on'
$etatTest = 'poweroff'
$uuidTest = '00000000-0000-0000-0000-000000000003'
$null = New-Item -ItemType Directory -Path $racine
try {
    Assert-RefusMachine $racine 'autre installation' 'list'
    Assert-Studio (@(Get-ChildItem -LiteralPath $racine -Force).Count -eq 0) 'Écriture malgré un homonyme.'

    $uuidTest = $null
    $mac = Start-StudioVM $racine $VmName
    Assert-Appels 'list,pont,source,createvm,modifyvm,storagectl,clonemedium,storageattach,showvminfo,startvm'
    Assert-Studio ($mac -ceq '080027ABCDEF' -and $etatTest -eq 'running') 'Premier démarrage.'
    foreach ($fichier in 'machine.id','configuree.id') {
        Assert-Studio ([IO.File]::ReadAllText((Join-Path $racine $fichier)) -eq $uuidTest) "Identifiant incorrect dans $fichier."
    }
    Assert-Studio (-not (Test-Path -LiteralPath $sourceTest)) 'Copie temporaire conservée.'
    [IO.File]::WriteAllText($disqueTest, 'Données fictives après démarrage')

    $mac = Start-StudioVM $racine $VmName
    Assert-Appels 'list,showvminfo'
    Assert-Studio ($mac -ceq '080027ABCDEF') 'VM déjà en marche.'
    $etatTest = 'poweroff'
    $mac = Start-StudioVM $racine $VmName
    Assert-Appels 'list,showvminfo,startvm'
    Assert-Studio ($mac -ceq '080027ABCDEF' -and $etatTest -eq 'running') 'Relance de la VM arrêtée.'

    $etatTest = 'poweroff'
    $disqueAttache = Join-Path $repertoireVm 'Autre.vdi'
    Assert-RefusMachine $racine 'disque SATA' 'list,showvminfo'
    $disqueAttache = $disqueTest
    $etatTest = 'saved'
    $mac = Start-StudioVM $racine $VmName
    Assert-Appels 'list,showvminfo,startvm'
    Assert-Studio ($etatTest -eq 'running') 'Reprise de la machine enregistrée.'
    $pontTeste = 'Carte remplacée'
    Assert-RefusMachine $racine 'carte réseau' 'list,showvminfo'
    $etatTest = 'poweroff'
    $mac = Start-StudioVM $racine $VmName
    Assert-Appels 'list,showvminfo,pont,modifyvm,startvm'
    Assert-Studio ($pontTeste -eq 'Carte fictive 1') 'Changement de carte, VM éteinte.'
    $cableTeste = 'off'
    Assert-RefusMachine $racine 'Câble virtuel' 'list,showvminfo'
    $cableTeste = 'on'
    $etatTest = 'paused'
    Assert-RefusMachine $racine 'manuellement' 'list,showvminfo'
    $uuidTest = [guid]::NewGuid().ToString()
    Assert-RefusMachine $racine 'ne correspond plus' 'list'
    Assert-Studio ([IO.File]::ReadAllText($disqueTest) -ceq 'Données fictives après démarrage') 'Disque modifié à la relance.'
} finally {
    [IO.Directory]::Delete($racine, $true)
}
Write-Host 'OK. Lecture VirtualBox, pont, création, relances et refus vérifiés en simulation.'
