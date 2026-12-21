#requires -Version 5.1
# Installation locale sous Windows x64. Ne demande et ne conserve aucun mot de passe.
[CmdletBinding()]
param([switch]$Diagnostic)

$ErrorActionPreference = 'Stop'
$VmName = 'StudioMaison-HA'
$HaVersion = '18.4'
$HaSha256 = 'e46c3b9bcf437ff56e5905b29e92ebaef4a50dac376eb8d919c29fbcea33b7be'
$HaBase = "https://github.com/home-assistant/operating-system/releases/download/$HaVersion"
$HaName = "haos_ova-$HaVersion.vdi"
$MaPath = '/app/d5369777_music_assistant'

function Receive-CheckedFile {
    param([string]$Uri, [string]$Destination, [string]$Sha256)
    if ($Uri -notmatch '^https://' -or $Sha256 -notmatch '^[0-9a-f]{64}$') {
        throw 'Source ou empreinte de téléchargement invalide.'
    }
    if (Test-Path -LiteralPath $Destination) {
        if ((Get-FileHash -LiteralPath $Destination -Algorithm SHA256).Hash -ne $Sha256) {
            throw "Le fichier existant est différent du fichier officiel. Mettez-le de côté et relancez. $Destination"
        }
        return
    }
    # Le fichier incomplet, propre à cette tentative, ne sera jamais exécuté.
    $part = "$Destination.$([guid]::NewGuid().ToString('N')).part"
    $ProgressPreference = 'SilentlyContinue'
    try {
        Invoke-WebRequest -UseBasicParsing -Uri $Uri -OutFile $part -TimeoutSec 1800
        if ((Get-FileHash -LiteralPath $part -Algorithm SHA256).Hash -ne $Sha256) {
            throw 'Empreinte SHA-256 incorrecte. Téléchargement écarté.'
        }
        [IO.File]::Move($part, $Destination)
    } finally {
        if (Test-Path -LiteralPath $part) { [IO.File]::Delete($part) }
    }
}

function Get-HaSourceDisk {
    param([string]$Folder)
    Write-Host "[2/4] Image Home Assistant OS $HaVersion pour PC. Environ 560 Mo à télécharger au premier lancement."
    $zip = Join-Path $Folder "$HaName.zip"
    Receive-CheckedFile "$HaBase/$HaName.zip" $zip $HaSha256
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive = [IO.Compression.ZipFile]::OpenRead($zip)
    $source = Join-Path $Folder "source-$([guid]::NewGuid()).vdi"
    try {
        $entry = $archive.GetEntry($HaName)
        if ($null -eq $entry -or $archive.Entries.Count -ne 1) { throw 'Archive VDI inattendue.' }
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $source, $false)
    } finally {
        $archive.Dispose()
    }
    return $source
}

function Find-VBox {
    $locations = @("$env:ProgramFiles\Oracle\VirtualBox\VBoxManage.exe")
    $oracle = Get-ItemProperty -LiteralPath 'HKLM:\SOFTWARE\Oracle\VirtualBox' -ErrorAction SilentlyContinue
    if ($oracle.InstallDir) { $locations += Join-Path $oracle.InstallDir 'VBoxManage.exe' }
    foreach ($path in $locations) {
        if (Test-Path -LiteralPath $path -PathType Leaf) { return $path }
    }
}

function Assert-VBoxService {
    # Un service en mode manuel peut être arrêté tant que VBoxManage n'a pas démarré.
    $service = Get-Service -Name VBoxSDS -ErrorAction SilentlyContinue
    if ($service -and $service.StartType -eq 'Disabled') {
        throw 'Le service VirtualBox VBoxSDS est désactivé. Sur votre PC personnel, vérifiez le service Oracle dans Services Windows, réglez son démarrage sur Manuel et relancez. Aucun service modifié par le lanceur.'
    }
}

function Install-VBox {
    param([string]$Folder, [switch]$Bureau)
    Write-Host 'Installation de VirtualBox. Validez la demande Windows si elle concerne le logiciel attendu.'
    # Dans l’application, les accords et demandes d’élévation restent visibles
    # dans le programme officiel Oracle, y compris au premier lancement de Windows.
    $winget = if (-not $Bureau) { Get-Command winget.exe -CommandType Application -ErrorAction SilentlyContinue }
    if ($winget) {
        $options = @('install','--id','Oracle.VirtualBox','--exact','--source','winget','--silent')
        & $winget.Source @options
        if ($LASTEXITCODE -ne 0) {
            throw 'WinGet signale une erreur ou un redémarrage nécessaire. Consultez le message ci-dessus. Relancez le kit après résolution.'
        }
    } else {
        # Solution de secours pour les PC sans App Installer. Empreinte du manifeste Microsoft WinGet.
        $file = 'VirtualBox-7.2.24-175303-Win.exe'
        $installer = Join-Path $Folder $file
        Receive-CheckedFile "https://download.virtualbox.org/virtualbox/7.2.24/$file" $installer '689ce8e01977ebbc083ff2b7ba330f827d96e4a2d571738ef7882edf2a454bb5'
        $signature = Get-AuthenticodeSignature -FilePath $installer
        if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch 'Oracle') {
            throw 'La signature Oracle ne peut pas être validée. Installation interrompue.'
        }
        $process = Start-Process -FilePath $installer -Wait -PassThru
        if ($process.ExitCode -ne 0) { throw 'Installation interrompue ou redémarrage nécessaire. Relancez le kit après résolution.' }
    }
    if (-not (Find-VBox)) { throw 'VirtualBox est introuvable. Redémarrez Windows si nécessaire, puis relancez le kit.' }
}

function Invoke-VBox {
    param([string[]]$Arguments)
    $lines = & $script:VBox @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Échec de VBoxManage $($Arguments[0]) (code $LASTEXITCODE). Consultez le message de VirtualBox." }
    return $lines
}

function Get-BridgeList {
    param([string[]]$Lines, [object[]]$Adapters)
    # Le nom Windows « Ethernet 3 » peut être différent de celui attendu par VirtualBox.
    # Le GUID identifie la même carte dans les deux listes, quelle que soit la langue.
    for ($i = 1; $i -lt $Lines.Count; $i++) {
        if ($Lines[$i] -notmatch '^\s*GUID\s*:\s*\{?([0-9a-f-]{36})\}?\s*$') { continue }
        $guid = [guid]$Matches[1]
        $name = ($Lines[$i - 1] -replace '^[^:]*:\s*', '').Trim()
        if (-not $name) { continue }
        foreach ($adapter in $Adapters) {
            if ($guid -eq [guid]$adapter.InterfaceGuid) {
                [pscustomobject]@{ Bridge = $name; Alias = $adapter.Name; Index = $adapter.ifIndex }
            }
        }
    }
}

function Get-StudioAdapters {
    $cards = @(Get-NetAdapter -Physical | Where-Object { $_.Status -eq 'Up' })
    $up = @($cards | Where-Object { (Get-NetIPConfiguration -InterfaceIndex $_.ifIndex).IPv4DefaultGateway })
    if ($up.Count -eq 0) { throw 'Aucune carte physique active avec passerelle IPv4. Vérifiez le réseau domestique.' }
    return $up
}

function Get-ActiveBridges {
    $up = @(Get-StudioAdapters)
    $bridges = @(Get-BridgeList @(Invoke-VBox @('list','bridgedifs')) $up)
    if ($bridges.Count -eq 0) {
        throw 'Le pont VirtualBox ne voit pas la carte active. Après installation, redémarrez Windows puis réessayez. Vérifiez le pilote Bridged Networking de VirtualBox.'
    }
    return $bridges
}

function Select-StudioBridge {
    $bridges = @(Get-ActiveBridges)
    if ($bridges.Count -eq 1) { return $bridges[0] }
    for ($i = 0; $i -lt $bridges.Count; $i++) {
        Write-Host "$($i + 1). $($bridges[$i].Alias) - $($bridges[$i].Bridge)"
    }
    $choice = Read-Host 'Plusieurs réseaux actifs. Numéro de la carte du réseau domestique'
    if ($choice -notmatch '^[1-9][0-9]?$' -or [int]$choice -gt $bridges.Count) { throw 'Aucune carte choisie.' }
    return $bridges[[int]$choice - 1]
}

function Read-VBoxInfo {
    param([string[]]$Lines)
    $data = @{}
    foreach ($line in $Lines) {
        if ($line -match '^"?([^"=]+)"?="(.*)"$') { $data[$Matches[1]] = $Matches[2] }
    }
    return $data
}

function Get-StudioVM {
    param([string]$Name)
    foreach ($line in (Invoke-VBox @('list','vms'))) {
        if ($line -match '^"(.+)"\s+\{([0-9a-f-]{36})\}$' -and $Matches[1] -eq $Name) {
            return $Matches[2]
        }
    }
}

function Start-StudioVM {
    param([string]$Folder, [string]$Name,
          [ValidateSet('Manuel','Reprise','Verification','Bureau')][string]$Mode = 'Manuel',
          $PontBureau)
    $record = Join-Path $Folder 'machine.id'
    $ready = Join-Path $Folder 'configuree.id'
    $vmDir = Join-Path $Folder $Name
    $disk = Join-Path $vmDir 'StudioMaison.vdi'
    $id = Get-StudioVM $Name
    if (Test-Path -LiteralPath $record) {
        $owned = [guid]([IO.File]::ReadAllText($record).Trim())
        if (-not $id -or [guid]$id -ne $owned) {
            throw 'La VM enregistrée ne correspond plus au kit. Aucun changement. Vérifiez la liste VirtualBox.'
        }
    } else {
        if ($Mode -notin 'Manuel','Bureau') { throw 'Aucune machine du kit à reprendre.' }
        if ($id -or (Test-Path -LiteralPath $vmDir) -or (Test-Path -LiteralPath $ready)) {
            throw "Une autre installation existe déjà pour $Name. Aucun fichier ni machine remplacé."
        }
        if ($Mode -eq 'Bureau') {
            if (-not $PontBureau.Bridge) { throw 'Choisissez la carte du réseau domestique.' }
            $bridge = $PontBureau
        } else { $bridge = Select-StudioBridge }
        Write-Host "Carte sélectionnée : $($bridge.Alias) ($($bridge.Bridge))"
        $source = Get-HaSourceDisk $Folder
        try {
            Write-Host '[3/4] Création de la machine virtuelle protégée par un identifiant unique.'
            $id = [guid]::NewGuid().ToString()
            Invoke-VBox @('createvm','--name',$Name,'--uuid',$id,'--ostype','Oracle_64','--basefolder',$Folder,'--register') | Write-Host
            [IO.File]::WriteAllText($record, $id)
            Invoke-VBox @('modifyvm',$id,'--memory','4096','--cpus','2','--ioapic','on','--firmware','efi',
                '--graphicscontroller','vmsvga','--vram','16','--boot1','disk','--boot2','none','--boot3','none','--boot4','none',
                '--nic1','bridged','--bridgeadapter1',$bridge.Bridge,'--nictype1','82540EM','--cableconnected1','on') | Write-Host
            Invoke-VBox @('storagectl',$id,'--name','SATA','--add','sata','--controller','IntelAhci') | Write-Host
            Invoke-VBox @('clonemedium','disk',$source,$disk,'--format','VDI') | Write-Host
            Invoke-VBox @('storageattach',$id,'--storagectl','SATA','--port','0','--device','0','--type','hdd','--medium',$disk) | Write-Host
            [IO.File]::WriteAllText($ready, $id)
        } finally {
            # Seule la copie temporaire extraite par ce lancement est supprimée.
            if (Test-Path -LiteralPath $source) { [IO.File]::Delete($source) }
        }
    }
    if (-not (Test-Path -LiteralPath $ready) -or [IO.File]::ReadAllText($ready).Trim() -ne $id) {
        throw 'Installation incomplète. Aucun disque ne sera remplacé. Vérifiez la configuration dans VirtualBox avant de continuer.'
    }
    $info = Read-VBoxInfo @(Invoke-VBox @('showvminfo',$id,'--machinereadable'))
    if ($info.UUID -ne $id -or $info.name -ne $Name -or $info.nic1 -ne 'bridged' -or
        $info.macaddress1 -notmatch '^[a-f0-9]{12}$' -or -not (Test-Path -LiteralPath $disk -PathType Leaf) -or
        ($info['SATA-0-0'] -replace '\\\\','\') -ne $disk) {
        throw 'Vérifiez la VM, son disque SATA et son pont réseau. Leur configuration a changé ou est incomplète.'
    }
    if ($Mode -ne 'Manuel') {
        if ($Mode -eq 'Bureau') {
            if ($PontBureau -and $PontBureau.Bridge -ne $info.bridgeadapter1) {
                if ($info.VMState -ne 'poweroff') {
                    throw 'Arrêtez proprement la VM avant de changer sa carte réseau.'
                }
                $null = Invoke-VBox @('modifyvm',$id,'--bridgeadapter1',$PontBureau.Bridge)
                $info.bridgeadapter1 = $PontBureau.Bridge
            }
            $Mode = 'Reprise'
        }
        # La reprise sans interface ne change jamais de pont et n'installe aucun composant.
        if ($info.cableconnected1 -ne 'on' -or -not $info.bridgeadapter1 -or
            $info.bridgeadapter1 -notin @(Get-ActiveBridges | ForEach-Object { $_.Bridge })) {
            throw 'Pont VirtualBox débranché ou inactif.'
        }
        if ($info.VMState -eq 'running') { return $info.macaddress1 }
        if ($info.VMState -in 'starting','restoring','saving','stopping') { return }
        $avantDemarrage = $false
        if ($Mode -eq 'Reprise' -and $info.VMState -eq 'aborted' -and $info.VMStateChangeTime) {
            # Une fermeture de Windows peut avoir interrompu la VM. Ne jamais relancer
            # en boucle une VM qui vient de planter pendant la session courante.
            $date = [DateTimeOffset]::Parse($info.VMStateChangeTime, [Globalization.CultureInfo]::InvariantCulture)
            $demarrage = (Get-CimInstance -ClassName Win32_OperatingSystem).LastBootUpTime
            $avantDemarrage = $date.UtcDateTime -lt $demarrage.ToUniversalTime()
        }
        if ($Mode -eq 'Reprise' -and ($info.VMState -in 'poweroff','saved' -or $avantDemarrage)) {
            $null = Invoke-VBox @('startvm',$id,'--type','headless')
            # Au prochain passage, vérifier de nouveau la machine et la disponibilité du serveur.
            return
        }
        throw 'Machine arrêtée ou état nécessitant une intervention manuelle.'
    }
    if ($info.cableconnected1 -eq 'off') {
        throw 'Câble virtuel débranché. Dans VirtualBox > Réseau, cochez Câble branché puis relancez.'
    }
    if ($info.bridgeadapter1) {
        $names = @(Get-ActiveBridges | ForEach-Object { $_.Bridge })
        if ($info.bridgeadapter1 -notin $names) {
            if ($info.VMState -ne 'poweroff') {
                throw 'La carte réseau du pont est inactive. Reconnectez-la ou arrêtez proprement la VM avant de relancer.'
            }
            $newBridge = Select-StudioBridge
            Write-Host "Changement de carte réseau : $($newBridge.Alias)."
            Invoke-VBox @('modifyvm',$id,'--bridgeadapter1',$newBridge.Bridge) | Out-Host
        }
    }
    switch ($info.VMState) {
        'running' { Write-Host 'La machine virtuelle fonctionne déjà.' }
        { $_ -in 'poweroff','saved' } { Invoke-VBox @('startvm',$id,'--type','gui') | Out-Host }
        default { throw "La VM est dans l'état $($info.VMState). Reprenez-la manuellement dans VirtualBox, puis relancez le kit." }
    }
    return $info.macaddress1
}

function Test-PrivateIPv4 {
    param([string]$Address)
    $parsed = $null
    if (-not [Net.IPAddress]::TryParse($Address,[ref]$parsed)) { return $false }
    return ($parsed.ToString() -eq $Address -and $Address -match '^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)')
}

function Get-StudioNeighbors {
    param([string]$VMmac)
    foreach ($entry in @(Get-NetNeighbor -AddressFamily IPv4 -ErrorAction SilentlyContinue)) {
        if (($entry.LinkLayerAddress -replace '[-:]','') -eq $VMmac -and
            $entry.State -notin @('Unreachable','Incomplete') -and (Test-PrivateIPv4 $entry.IPAddress)) {
            $entry.IPAddress
        }
    }
}

function Update-StudioNeighbors {
    # La réponse DNS ne confirme pas l'identité de la VM. Elle amorce seulement le cache ARP.
    try {
        foreach ($entry in [Net.Dns]::GetHostAddresses('homeassistant.local')) {
            if (Test-PrivateIPv4 $entry.IPAddressToString) {
                $ping = New-Object Net.NetworkInformation.Ping
                try { $null = $ping.Send($entry.IPAddressToString, 400) } finally { $ping.Dispose() }
            }
        }
    } catch { }
}

function Get-HomePage {
    param([string]$Address, [int]$TimeoutSec = 3)
    if (-not (Test-PrivateIPv4 $Address)) { return }
    foreach ($port in @(80,8123)) {
        $base = "http://$Address"
        if ($port -ne 80) { $base += ":$port" }
        try {
            # À la première ouverture, / redirige vers /onboarding.html.
            # Interroger directement les étapes publiques, sans suivre les redirections.
            $setup = Invoke-WebRequest -UseBasicParsing -Uri "$base/api/onboarding" -TimeoutSec $TimeoutSec -MaximumRedirection 0
            if ($setup.StatusCode -eq 200) {
                $steps = @($setup.Content | ConvertFrom-Json)
                if ($steps.step -contains 'user' -and $steps.step -contains 'core_config') {
                    return $base
                }
            }
        } catch { }
        try {
            # Le point d'accès de configuration peut disparaître après la création du compte.
            $page = Invoke-WebRequest -UseBasicParsing -Uri "$base/" -TimeoutSec $TimeoutSec -MaximumRedirection 0
            if ($page.StatusCode -eq 200 -and $page.Content -match 'Home Assistant|<home-assistant') {
                return $base
            }
        } catch { continue }
    }
}

function Wait-StudioHome {
    param([string]$VMmac)
    Write-Host '[4/4] Recherche de la VM. Laissez sa fenêtre ouverte. Le premier démarrage peut prendre 20 minutes.'
    $limit = (Get-Date).AddMinutes(25)
    $hint = $null
    $attempt = 0
    $lastIP = ''
    while ((Get-Date) -lt $limit) {
        if (-not $hint -and $attempt % 3 -eq 0) { Update-StudioNeighbors }
        $candidates = @(Get-StudioNeighbors $VMmac)
        if ($hint) { $candidates = @($hint) }
        foreach ($candidate in $candidates) {
            if ($lastIP -ne $candidate) {
                Write-Host "Adresse locale détectée : $candidate. Attente du serveur web…"
                $lastIP = $candidate
            }
            $base = Get-HomePage $candidate
            if ($base) { return $base }
        }
        if ($attempt -eq 18 -and -not $lastIP) {
            Write-Host "La détection automatique n'a pas trouvé la VM. Dans la fenêtre VirtualBox, cherchez IPv4 addresses."
            $hint = (Read-Host 'IPv4 de cette VM sans /24 (ou Entrée pour continuer à attendre)').Trim() -replace '/\d+$',''
            if ($hint -and -not (Test-PrivateIPv4 $hint)) { throw 'Adresse attendue : une IPv4 privée de la console VirtualBox.' }
        }
        $attempt++
        Start-Sleep -Seconds 5
    }
    throw "Délai dépassé. La VM reste démarrée. Vérifiez son IPv4, le mode pont et la connexion Internet puis relancez le kit."
}

function Open-StudioAssistant {
    param([string]$Base)
    Write-Host "Home Assistant est accessible sur $Base/." -ForegroundColor Green
    Write-Host "Vérifiez que l'adresse correspond à celle de la VM. Gardez cette fenêtre ouverte."
    Write-Host "Dans le navigateur, créez votre compte local et terminez l'accueil de Home Assistant."
    Write-Host "Aucun mot de passe dans cette console. Si la préparation est en cours, patientez."
    Start-Process -FilePath "$Base/"
    $paths = @{
        '1' = '/_my_redirect/config_flow_start/?domain=music_assistant'
        '2' = $MaPath
        '3' = "$MaPath/settings/music"
        '4' = "$MaPath/settings/profile/device"
        '5' = '/config/integrations/dashboard'
    }
    Write-Host ''
    Write-Host 'Une fois le tableau de bord visible, appuyez sur Entrée ici pour connecter Music Assistant.'
    Write-Host "Choisissez l’application officielle, validez et laissez Home Assistant installer le serveur."
    Write-Host "Ensuite, choisissez l’expérience complète et ajoutez Qobuz dans Musique."
    Write-Host 'Dans Lecteurs, activez Lire sur cet appareil et choisissez Cet appareil.'
    do {
        Write-Host ''
        Write-Host '1. Installer / connecter Music Assistant     2. Ouvrir Music Assistant'
        Write-Host '3. Ajouter une source (Qobuz)               4. Régler le lecteur Web (Sendspin)'
        Write-Host '5. Voir les intégrations Home Assistant      Q. Quitter et laisser la VM active'
        $choice = (Read-Host 'Choix').Trim()
        if (-not $choice) { $choice = '1' }
        if ($choice -eq 'q') { return }
        if ($paths.ContainsKey($choice)) {
            Start-Process -FilePath ($Base + $paths[$choice])
        } else { Write-Host 'Saisissez 1, 2, 3, 4, 5 ou Q.' }
    } while ($true)
}

function Assert-StudioComputer {
    param([string]$Folder)
    if ($env:OS -ne 'Windows_NT' -or -not [Environment]::Is64BitProcess -or $env:PROCESSOR_ARCHITECTURE -ne 'AMD64') {
        throw 'Ce lanceur requiert Windows et PowerShell 64 bits sur un processeur x64.'
    }
    $system = Get-CimInstance -ClassName Win32_ComputerSystem -Property TotalPhysicalMemory,NumberOfLogicalProcessors,HypervisorPresent
    $cpu = Get-CimInstance -ClassName Win32_Processor -Property VirtualizationFirmwareEnabled | Select-Object -First 1
    $drive = Get-PSDrive -Name ([IO.Path]::GetPathRoot($folder).Substring(0,1))
    $script:VBox = Find-VBox
    $hasVm = Test-Path -LiteralPath (Join-Path $folder 'machine.id')
    Write-Host '[1/4] Vérification du PC' -ForegroundColor Cyan
    Write-Host ("Mémoire : {0:N1} Go. Espace disponible : {1:N1} Go. VirtualBox trouvé : {2}." -f ($system.TotalPhysicalMemory/1GB),($drive.Free/1GB),[bool]$script:VBox)
    Write-Host "Dossier de la VM : $folder"
    if (-not $cpu.VirtualizationFirmwareEnabled -and -not $system.HypervisorPresent) {
        throw 'Virtualisation matérielle non détectée. Vérifiez le Gestionnaire des tâches avant de poursuivre.'
    }
    if ($system.TotalPhysicalMemory -lt 7GB -or $system.NumberOfLogicalProcessors -lt 2) {
        throw 'Ce profil réserve 4 Go et deux processeurs virtuels. Ressources insuffisantes pour cette configuration.'
    }
    if (-not $hasVm -and $drive.Free -lt 8GB) { throw 'Libérez au moins 8 Go pour ce kit avec son téléchargement et ses fichiers de travail.' }
    if (-not $hasVm -and $drive.Free -lt 35GB) { Write-Warning 'Surveillez la place disponible. Le disque dynamique de la VM peut grossir.' }
}

function Start-StudioInstall {
    $folder = Join-Path $env:LOCALAPPDATA 'StudioMaison'
    Assert-StudioComputer $folder
    if ($Diagnostic) {
        if ($script:VBox) {
            Assert-VBoxService
            Select-StudioBridge | Format-List | Out-Host
        }
        Write-Host 'Diagnostic terminé. Aucun logiciel installé, aucune VM créée ou démarrée.'
        return
    }
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $null = [IO.Directory]::CreateDirectory($folder)
    # Empêcher deux installations concurrentes dans ce même dossier.
    $lock = [IO.File]::Open((Join-Path $folder 'installation.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    try {
        if (-not $script:VBox) {
            Install-VBox $folder
            $script:VBox = Find-VBox
        }
        Assert-VBoxService
        $version = Invoke-VBox @('--version')
        if ($version -notmatch '^7\.') { throw "VirtualBox 7.x attendu. Version trouvée : $version. Aucune VM modifiée." }
        $mac = Start-StudioVM $folder $VmName
        $base = Wait-StudioHome $mac
    } finally { $lock.Dispose() }
    Open-StudioAssistant $base
}

# Le chargement par les tests n'exécute jamais l'installation.
if ($MyInvocation.InvocationName -ne '.') {
    try { Start-StudioInstall } catch {
        Write-Host "Arrêt du lanceur : $($_.Exception.Message)" -ForegroundColor Red
        exit 1
    }
}
