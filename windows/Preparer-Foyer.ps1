#requires -Version 5.1
# Une action par appel de l’application. Aucun dialogue console ou journal du foyer.
[CmdletBinding()]
param([string]$Action = 'Diagnostic', [string]$Carte = '0')

. (Join-Path $PSScriptRoot 'Studio-Maison.ps1')
. (Join-Path $PSScriptRoot 'Demarrage-Alexa.ps1')

function Get-FoyerErreur {
    param([string]$Texte, [string]$Operation)
    # Ne pas transmettre au bureau la sortie des programmes, les chemins ou les réponses HTTP.
    switch -Regex ($Texte) {
        'VBoxSDS' { return 'Le service Oracle VBoxSDS est désactivé. Vérifiez son démarrage manuel dans Services Windows.' }
        'Virtualisation matérielle' { return 'Activez la virtualisation matérielle avant de relancer la préparation.' }
        'Ressources insuffisantes' { return 'Prévoyez 8 Go de mémoire et deux processeurs logiques au minimum.' }
        'Libérez au moins' { return 'Libérez au moins 8 Go sur le disque du profil Windows.' }
        'x64' { return 'Ce lanceur nécessite Windows et PowerShell 64 bits sur un processeur x64.' }
        'Aucune carte|pont VirtualBox|Pont VirtualBox débranché' { return 'Vérifiez la connexion au réseau domestique et le pont réseau de VirtualBox.' }
        'Arrêtez proprement' { return 'Arrêtez proprement la VM avant de changer sa carte réseau.' }
        'autre installation|VM enregistrée|installation incomplète|disque SATA' { return 'La machine ou son disque ne correspond pas au foyer. Vérifiez StudioMaison-HA dans VirtualBox. Aucun remplacement automatique.' }
        'Machine arrêtée' { return 'La machine est arrêtée ou en pause. Démarrez-la ou reprenez-la dans VirtualBox.' }
        'fichier officiel|[Ee]mpreinte|signature Oracle|Archive VDI' { return 'Le téléchargement officiel ne peut pas être vérifié. Installation interrompue.' }
        'WinGet|VirtualBox est introuvable|redémarrage nécessaire' { return 'Vérifiez l''installation de VirtualBox 7 et redémarrez Windows si le programme Oracle le demande.' }
        'VirtualBox 7' { return 'VirtualBox 7 est nécessaire pour ce foyer.' }
        'VBoxManage' { return 'VirtualBox a refusé une opération. Vérifiez la machine et la disponibilité du service Oracle.' }
        'déjà utilisé|being used by another process' { return 'Préparation déjà en cours. Réessayez dans quelques instants.' }
    }
    if ($Operation -eq 'Installer') { return 'Installation interrompue. Vérifiez Internet, les droits Windows et VirtualBox, puis réessayez.' }
    if ($Operation -eq 'Detecter') { return 'Serveur indisponible. Vérifiez StudioMaison-HA et le réseau domestique.' }
    if ($Operation -eq 'Diagnostic') { return 'Vérifiez les ressources du PC et la connexion au réseau domestique.' }
    return 'Vérifiez les droits du compte Windows et le démarrage automatique de Studio Maison.'
}

function Get-FoyerCartes {
    # Lecture rapide avant installation. La sélection est revérifiée par GUID avec
    # les ponts de VirtualBox au moment de créer ou de modifier la machine.
    try {
        $routes = @(Get-CimInstance -Namespace root/StandardCimv2 -ClassName MSFT_NetRoute -Filter "DestinationPrefix='0.0.0.0/0'")
        $cartes = @(Get-CimInstance -Namespace root/StandardCimv2 -ClassName MSFT_NetAdapter -Filter 'HardwareInterface=TRUE AND InterfaceOperationalStatus=1')
        $actives = @($cartes | Where-Object { $_.InterfaceIndex -in $routes.InterfaceIndex })
        if ($actives.Count) {
            foreach ($c in $actives) { [pscustomobject]@{index=[int]$c.InterfaceIndex; nom=[string]$c.Name} }
            return
        }
    } catch { }
    Get-StudioAdapters | ForEach-Object { [pscustomobject]@{index=[int]$_.ifIndex; nom=[string]$_.Name} }
}

function Get-FoyerAccueil {
    param([string]$Mac)
    if ($Mac -notmatch '^[a-f0-9]{12}$') { return }
    $adresses = @(Get-StudioNeighbors $Mac | Sort-Object -Unique)
    if (-not $adresses.Count) {
        Update-StudioNeighbors
        $adresses = @(Get-StudioNeighbors $Mac | Sort-Object -Unique)
    }
    # Une seule tentative. Ne pas choisir arbitrairement entre deux adresses.
    if ($adresses.Count -ne 1 -or -not (Test-PrivateIPv4 $adresses[0])) { return }
    $url = Get-HomePage $adresses[0] -TimeoutSec 1
    if ($url -and $adresses[0] -in @(Get-StudioNeighbors $Mac)) {
        return [pscustomobject]@{ adresse=$adresses[0]; port=([uri]$url).Port }
    }
}

function Test-FoyerInstalle {
    param([string]$Dossier)
    $identite = Join-Path $Dossier 'machine.id'
    $temoin = Join-Path $Dossier 'configuree.id'
    $disque = Join-Path (Join-Path $Dossier $VmName) 'StudioMaison.vdi'
    if (-not (Test-Path -LiteralPath $identite -PathType Leaf)) { return $false }
    $id = [guid]::Empty
    if (-not (Test-Path -LiteralPath $temoin -PathType Leaf) -or
        -not (Test-Path -LiteralPath $disque -PathType Leaf) -or
        -not [guid]::TryParse([IO.File]::ReadAllText($identite).Trim(), [ref]$id) -or
        [IO.File]::ReadAllText($temoin).Trim() -ne $id.ToString()) {
        throw 'Installation incomplète.'
    }
    return $true
}

function Invoke-FoyerDemarrage {
    param([string]$Operation)
    $etat = Get-AlexaEtatBureau
    if ($Operation -in 'Demarrage','Etat') { return $etat }
    if (-not $etat.ok -or $etat.sourceDemarrage -eq 'autre') {
        $etat.ok = $false
        return $etat
    }
    $null = Set-AlexaDemarrage -Mode $Operation
    $etat = Get-AlexaEtatBureau
    if ($etat.sourceDemarrage -eq 'autre' -or $etat.demarrage -ne ($Operation -eq 'Activer')) {
        $etat.ok = $false
        $etat.message = 'Modification du démarrage non confirmée. Vérifiez les inscriptions existantes.'
    }
    return $etat
}

function Invoke-Foyer {
    param([string]$Operation, [string]$Interface = '0')
    $resultat = [ordered]@{ok=$false; message='Action inconnue.'}
    try {
        if ($Operation -in 'Demarrage','Etat','Activer','Desactiver') {
            return Invoke-FoyerDemarrage $Operation
        }
        if ($Operation -notin 'Diagnostic','Installer','Detecter') { return $resultat }
        $index = 0
        if (-not [int]::TryParse($Interface, [ref]$index) -or $index -lt 0) {
            $resultat.message = 'Numéro de carte réseau invalide.'
            return $resultat
        }
        $dossier = Join-Path $env:LOCALAPPDATA 'StudioMaison'
        $script:VBox = Find-VBox
        $resultat.virtualbox = [bool]$script:VBox
        $resultat.vm = $false
        $resultat.vm = Test-FoyerInstalle $dossier

        if ($Operation -eq 'Detecter') {
            if (-not $resultat.virtualbox -or -not $resultat.vm) {
                $resultat.message = 'Aucune VM du kit détectée. Préparez le serveur ou saisissez son adresse.'
                return $resultat
            }
            Assert-VBoxService
            $mac = Start-StudioVM $dossier $VmName -Mode Verification
        } else {
            Assert-StudioComputer $dossier
            $resultat.cartes = @(Get-FoyerCartes)
            if ($resultat.virtualbox) { Assert-VBoxService }
            if ($Operation -eq 'Diagnostic') {
                $resultat.ok = $true
                $resultat.message = if ($resultat.vm) { 'VM du kit détectée.' } else { 'PC compatible avec la préparation du serveur.' }
                return $resultat
            }
            if (($index -and $index -notin $resultat.cartes.index) -or
                (-not $index -and -not $resultat.vm -and $resultat.cartes.Count -gt 1)) {
                $resultat.message = 'Choisissez la carte de votre réseau domestique et relancez la préparation.'
                return $resultat
            }
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            $null = [IO.Directory]::CreateDirectory($dossier)
            $verrou = [IO.File]::Open((Join-Path $dossier 'installation.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
            try {
                if (-not $script:VBox) {
                    $null = Install-VBox $dossier -Bureau
                    $script:VBox = Find-VBox
                    $resultat.virtualbox = [bool]$script:VBox
                    if (-not $resultat.virtualbox) { throw 'VirtualBox est introuvable.' }
                    Assert-VBoxService
                }
                if ((Invoke-VBox @('--version')) -notmatch '^7\.') { throw 'VirtualBox 7 requis.' }
                $pont = $null
                if (-not $resultat.vm -or $index) {
                    $ponts = @(Get-ActiveBridges)
                    $resultat.cartes = @($ponts | ForEach-Object {
                        [pscustomobject]@{index=[int]$_.Index; nom=[string]$_.Alias}
                    })
                    $choix = @($ponts | Where-Object { -not $index -or $_.Index -eq $index })
                    if ($choix.Count -ne 1) {
                        $resultat.message = 'Choisissez une carte disponible pour le pont VirtualBox.'
                        return $resultat
                    }
                    $pont = $choix[0]
                }
                $mac = Start-StudioVM $dossier $VmName -Mode Bureau -PontBureau $pont
                $resultat.vm = $true
            } finally { $verrou.Dispose() }
        }
        $accueil = Get-FoyerAccueil $mac
        if ($accueil) {
            $resultat.adresse = $accueil.adresse
            $resultat.port = $accueil.port
            $resultat.ok = $true
            $resultat.message = 'Accueil Home Assistant disponible.'
        } else {
            $resultat.ok = $Operation -eq 'Installer'
            $resultat.message = 'VM en préparation. Réessayez la détection dans quelques instants. Le premier démarrage peut prendre 20 minutes.'
        }
    } catch {
        $resultat.message = Get-FoyerErreur $_.Exception.Message $Operation
    }
    return $resultat
}

if ($MyInvocation.InvocationName -ne '.') {
    [Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
    $ProgressPreference = 'SilentlyContinue'
    $reponse = Invoke-Foyer $Action $Carte 3>$null 4>$null 5>$null 6>$null
    [Console]::Out.WriteLine(($reponse | ConvertTo-Json -Depth 4 -Compress))
    if (-not $reponse.ok) { exit 1 }
}
