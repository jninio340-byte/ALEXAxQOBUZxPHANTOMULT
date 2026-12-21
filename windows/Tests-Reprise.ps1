#requires -Version 5.1
# Simulation entièrement locale, sans exécuter VirtualBox ni contacter un serveur.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Reprendre-Studio.ps1')

function Assert-Reprise {
    param([bool]$Test, [string]$Detail)
    if (-not $Test) { throw "Échec de la reprise. $Detail" }
}

function Find-VBox { return 'VirtualBox simulé' }
function Assert-VBoxService { }
function Get-ActiveBridges { [pscustomobject]@{ Bridge = 'Carte fictive'; Index = 42 } }
function Update-StudioNeighbors { $script:resolutions++ }
function Get-NetNeighbor {
    param($AddressFamily, $ErrorAction)
    [pscustomobject]@{LinkLayerAddress='08-00-27-AA-BB-CC'; State='Reachable'; IPAddress='192.168.10.5'}
    [pscustomobject]@{LinkLayerAddress='08-00-27-AB-CD-EF'; State='Stale'; IPAddress='203.0.113.8'}
    if ($script:present) {
        [pscustomobject]@{LinkLayerAddress='08-00-27-AB-CD-EF'; State='Reachable'; IPAddress='192.168.10.6'}
    }
}

function Invoke-RestMethod {
    param($Uri, [switch]$UseBasicParsing, $MaximumRedirection, $TimeoutSec, $ErrorAction)
    $script:requetes += $Uri
    Assert-Reprise ($UseBasicParsing -and $MaximumRedirection -eq 0 -and $TimeoutSec -eq 3) 'Options HTTP.'
    if ($script:api -eq 'indisponible') { throw 'Aucune réponse' }
    if ($script:api -eq 'changement') { $script:present = $false }
    if ($script:api -eq 'autre') { return [pscustomobject]@{status='running'} }
    return [pscustomobject]@{server_id='essai'; homeassistant_addon=$true; onboard_done=$true; status='running'}
}

function Get-CimInstance {
    param($ClassName)
    if ($ClassName -ne 'Win32_OperatingSystem') { throw 'Classe inattendue.' }
    return [PSCustomObject]@{ LastBootUpTime = [DateTimeOffset]::Parse('2026-01-02T10:00:00Z').UtcDateTime }
}

function Invoke-VBox {
    param([string[]]$Arguments)
    $commande = $Arguments[0]
    $script:appels += $commande
    switch ($commande) {
        '--version' { '7.0.10' }
        'list' { '"{0}" {{{1}}}' -f $VmName, $script:uuid }
        'showvminfo' {
            'name="{0}"' -f $VmName
            'UUID="{0}"' -f $script:uuid
            'VMState="{0}"' -f $script:etat
            if ($script:dateEtat) { 'VMStateChangeTime="{0}"' -f $script:dateEtat }
            'nic1="bridged"'
            'bridgeadapter1="{0}"' -f $script:pont
            'cableconnected1="{0}"' -f $script:cable
            'macaddress1="080027ABCDEF"'
            '"SATA-0-0"="{0}"' -f $script:attache.Replace('\','\\')
        }
        'startvm' {
            Assert-Reprise (($Arguments -join ' ') -eq "startvm $script:uuid --type headless") 'Lancement silencieux incorrect.'
            $script:etat = 'starting'
            'Sortie VirtualBox à masquer'
        }
        default { throw "Commande inattendue $commande." }
    }
}

function Assert-RefusReprise {
    param([switch]$Verifier)
    $script:appels = @()
    $refus = $false
    try { $null = Resume-Studio $script:racine -Verifier:$Verifier }
    catch { $refus = $true }
    Assert-Reprise $refus 'Configuration incorrecte acceptée.'
    Assert-Reprise (-not ($script:appels | Where-Object { $_ -notin '--version','list','showvminfo' })) 'Modification pendant le refus.'
}

$racine = Join-Path ([IO.Path]::GetTempPath()) ('Studio-Reprise-' + [guid]::NewGuid().ToString('N'))
$disque = Join-Path (Join-Path $racine $VmName) 'StudioMaison.vdi'
$attache = $disque
$uuid = '00000000-0000-0000-0000-000000000001'
$pont = 'Carte fictive'
$cable = 'on'
$etat = 'poweroff'
$requetes = @()
$resolutions = 0
$present = $true
$api = 'ok'
$null = [IO.Directory]::CreateDirectory((Split-Path -Parent $disque))
try {
    Assert-RefusReprise
    [IO.File]::WriteAllText((Join-Path $racine 'machine.id'), $uuid)
    [IO.File]::WriteAllText((Join-Path $racine 'installation.lock'), '')
    Assert-RefusReprise
    [IO.File]::WriteAllText((Join-Path $racine 'configuree.id'), $uuid)
    Assert-RefusReprise
    [IO.File]::WriteAllText($disque, 'Données fictives')
    Assert-RefusReprise -Verifier
    $attache = 'disque-étranger.vdi'
    Assert-RefusReprise
    $attache = $disque
    $cable = 'off'
    Assert-RefusReprise
    $cable = 'on'
    foreach ($pont in @('Autre carte','')) { Assert-RefusReprise }
    $pont = 'Carte fictive'
    foreach ($etat in @('paused','aborted')) { Assert-RefusReprise }
    $etat = 'aborted'
    $dateEtat = '2026-01-02T10:10:00Z'
    Assert-RefusReprise
    $dateEtat = '2026-01-02T09:59:00Z'
    Assert-RefusReprise -Verifier
    foreach ($etat in @('poweroff','saved','aborted')) {
        $appels = @()
        Assert-Reprise ($null -eq (Resume-Studio $racine)) 'Attente du démarrage.'
        Assert-Reprise (($appels -join ',') -eq '--version,list,showvminfo,startvm') 'Démarrage non exclusif.'
        Assert-Reprise ($null -eq (Resume-Studio $racine)) 'Démarrage en cours.'
        Assert-Reprise (($appels -join ',') -eq '--version,list,showvminfo,startvm,--version,list,showvminfo') 'Double démarrage.'
    }
    Assert-Reprise ($requetes.Count -eq 0) 'Requête prématurée.'
    $etat = 'running'
    $appels = @()
    Assert-Reprise ((Resume-Studio $racine -Verifier) -ceq '192.168.10.6') 'Adresse de la VM.'
    Assert-Reprise (($appels -join ',') -eq '--version,list,showvminfo') 'VM en marche modifiée.'
    foreach ($api in @('indisponible','autre','changement')) {
        Assert-Reprise ($null -eq (Resume-Studio $racine)) "Réponse incorrecte acceptée ($api)."
    }
    Assert-Reprise ($null -eq (Resume-Studio $racine)) 'Adresse sans preuve MAC.'
    Assert-Reprise ($resolutions -eq 4 -and $requetes.Count -eq 4 -and
        ($requetes | Sort-Object -Unique) -ceq 'http://192.168.10.6:8095/info') 'Cible ou nombre de requêtes.'
    $uuid = '00000000-0000-0000-0000-000000000002'
    Assert-RefusReprise
    Assert-Reprise ([IO.File]::ReadAllText($disque) -ceq 'Données fictives') 'Disque modifié.'
} finally {
    if ((Resolve-Path -LiteralPath $racine).ProviderPath -eq $racine -and
        (Split-Path -Leaf $racine) -match '^Studio-Reprise-[a-f0-9]{32}$') {
        [IO.Directory]::Delete($racine, $true)
    }
}
Write-Host 'OK. Reprise silencieuse, identité, pont, adresse par MAC et API locale testés en simulation.'
