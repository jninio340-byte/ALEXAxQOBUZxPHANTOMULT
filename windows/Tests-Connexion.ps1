#requires -Version 5.1
# Aucune requête, ouverture de navigateur ou installation réelle pendant ces essais.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Studio-Maison.ps1')
function Assert-Ok {
    param([bool]$Test, [string]$Detail)
    if (-not $Test) { throw "Échec : $Detail" }
}

foreach ($ip in '192.168.10.8','172.16.0.1','172.31.0.1','10.22.1.1') {
    Assert-Ok (Test-PrivateIPv4 $ip) "Adresse privée refusée $ip."
}
foreach ($ip in 'https://example.org','127.0.0.1','169.254.169.254','198.51.100.1','172.32.0.1','10.0.0.1/24',
                '192.168.2.1:8123','::1','', '10.0.0.1#abc','10.0.0.999', '10.2.3') {
    Assert-Ok (-not (Test-PrivateIPv4 $ip)) "Adresse incorrecte acceptée $ip."
}

function Get-NetNeighbor {
    param($AddressFamily,$ErrorAction)
    @(
        [pscustomobject]@{ LinkLayerAddress='08-00-27-AA-BB-CC'; State='Reachable'; IPAddress='192.168.1.10' }
        [pscustomobject]@{ LinkLayerAddress='08-00-27-AB-CD-EF'; State='Unreachable'; IPAddress='192.168.1.11' }
        [pscustomobject]@{ LinkLayerAddress='08:00:27:ab:cd:ef'; State='Reachable'; IPAddress='192.168.1.12' }
        [pscustomobject]@{ LinkLayerAddress='08:00:27:ab:cd:ef'; State='Reachable'; IPAddress='203.0.113.8' }
    )
}
$adresses = @(Get-StudioNeighbors '080027ABCDEF')
Assert-Ok ($adresses.Count -eq 1 -and $adresses[0] -eq '192.168.1.12') 'Adresse de VM ambiguë.'

$requetes = @()
$bonPort = '80'
$premierDemarrage = $true
function Invoke-WebRequest {
    param($Uri,$TimeoutSec,$MaximumRedirection,[switch]$UseBasicParsing,$OutFile)
    $script:requetes += $Uri
    if ($OutFile) {
        [IO.File]::WriteAllText($OutFile,'abc')
        return
    }
    if ($MaximumRedirection -ne 0) { throw 'Les redirections doivent être désactivées.' }
    if ($Uri -like '*/api/onboarding') {
        if (-not $script:premierDemarrage -or ([uri]$Uri).Port -ne $script:bonPort) { throw '404' }
        return [pscustomobject]@{StatusCode=200; Content='[{"step":"user","done":false},{"step":"core_config","done":false}]'}
    }
    if ($script:premierDemarrage) { throw '302 /onboarding.html' }
    $page = if (([uri]$Uri).Port -eq $script:bonPort) { '<title>Home Assistant</title>' } else { 'Autre logiciel' }
    return [pscustomobject]@{StatusCode=200; Content=$page}
}
Assert-Ok ((Get-HomePage '192.168.1.12') -eq 'http://192.168.1.12') 'Premier démarrage sans compte.'
Assert-Ok ($requetes.Count -eq 1 -and $requetes[0] -eq 'http://192.168.1.12/api/onboarding') 'Vérification publique initiale.'
$premierDemarrage = $false
Assert-Ok ((Get-HomePage '192.168.1.12') -eq 'http://192.168.1.12') 'Port par défaut.'
$bonPort = '8123'
Assert-Ok ((Get-HomePage '192.168.1.12') -eq 'http://192.168.1.12:8123') 'Port secondaire.'
$bonPort = '8888'
Assert-Ok ($null -eq (Get-HomePage '192.168.1.12')) 'Une page sans Home Assistant est acceptée.'
Assert-Ok ($null -eq (Get-HomePage '192.0.2.99')) 'Adresse externe atteinte.'
Assert-Ok ($requetes.Count -eq 11) 'Nombre de tentatives de connexion.'

$temp = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$null = [IO.Directory]::CreateDirectory($temp)
try {
    $sha = 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'
    $file = Join-Path $temp 'fichier.zip'
    $url = 'https://example.invalid/essai.zip'
    Receive-CheckedFile $url $file $sha
    Receive-CheckedFile $url $file $sha
    Assert-Ok ($requetes.Count -eq 12) 'Le cache vérifié doit éviter un second téléchargement.'
    foreach ($testPath in @($file, (Join-Path $temp 'autre.zip'))) {
        $refus = $false
        try { Receive-CheckedFile $url $testPath ('0' * 64) } catch { $refus = $true }
        Assert-Ok $refus 'Empreinte invalide non refusée.'
    }
    Assert-Ok (((Get-FileHash -LiteralPath $file).Hash -eq $sha) -and
               @(Get-ChildItem -LiteralPath $temp).Count -eq 1) 'Le fichier initial doit rester intact.'
} finally { [IO.Directory]::Delete($temp, $true) }

$choix = [Collections.Queue]::new()
foreach ($c in @('', '2', '3', '4', '5', 'Q')) { $choix.Enqueue($c) }
$pages = @()
function Read-Host { param($Prompt) return $script:choix.Dequeue() }
function Start-Process { param($FilePath) $script:pages += $FilePath }
Open-StudioAssistant 'http://192.168.1.12:8123' 6>$null
Assert-Ok ($pages.Count -eq 6) 'Nombre de fenêtres.'
Assert-Ok ($pages[1] -eq 'http://192.168.1.12:8123/_my_redirect/config_flow_start/?domain=music_assistant') 'Installation MA.'
Assert-Ok ($pages[3] -eq 'http://192.168.1.12:8123/app/d5369777_music_assistant/settings/music') 'Sources.'
Assert-Ok ($pages[4] -match 'settings/profile/device$') 'Profil du lecteur web.'

# Deux cartes physiques avec passerelle, une déconnectée et une sans route.
function Get-NetAdapter {
    param([switch]$Physical)
    if (-not $Physical) { throw 'Les cartes virtuelles doivent rester exclues.' }
    foreach ($n in 1..4) {
        $state = if ($n -eq 3) { 'Disconnected' } else { 'Up' }
        [pscustomobject]@{ Name="Ethernet $n"; ifIndex=$n; InterfaceGuid="00000000-0000-0000-0000-00000000000$n"; Status=$state }
    }
}
function Get-NetIPConfiguration {
    param($InterfaceIndex)
    if ($InterfaceIndex -ne 4) { [pscustomobject]@{IPv4DefaultGateway='192.168.1.1'} }
}
function Invoke-VBox {
    param([string[]]$Arguments)
    if (($Arguments -join ' ') -ne 'list bridgedifs') { throw 'Commande réseau inattendue.' }
    foreach ($n in 1..4) {
        "Name: Carte fictive $n"
        "GUID: 00000000-0000-0000-0000-00000000000$n"
    }
}
Assert-Ok (@(Get-ActiveBridges).Count -eq 2) 'Filtrage des cartes déconnectées ou sans passerelle.'
$choix.Enqueue('2')
$selection = Select-StudioBridge 6>$null
Assert-Ok ($selection.Index -eq 2 -and $selection.Bridge -eq 'Carte fictive 2') 'Choix du second pont.'
$choix.Enqueue('3')
$refus = $false
try { $null = Select-StudioBridge 6>$null } catch { $refus = $_.Exception.Message -like '*Aucune carte*' }
Assert-Ok $refus 'Choix hors limites.'
Write-Host 'OK. Réseaux, accueil, détection du serveur, empreintes et navigation vérifiés en simulation.'
