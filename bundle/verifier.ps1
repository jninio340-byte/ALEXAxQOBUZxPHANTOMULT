#requires -Version 5.1
# powershell.exe -STA -NoProfile -ExecutionPolicy RemoteSigned -File .\bundle\verifier.ps1
# Vérification locale de l’EXE livré. Le point d’entrée graphique n’est jamais invoqué.
[CmdletBinding()]
param(
    [string]$Executable,
    [switch]$ComparerSources,
    [switch]$VerifierFoyer,
    [Parameter(DontShow=$true)][Guid]$Extraction = [Guid]::Empty
)
$ErrorActionPreference = 'Stop'
if ($PSVersionTable.PSEdition -ne 'Desktop' -or -not [Environment]::Is64BitProcess -or
    [Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') {
    throw 'Utilisez Windows PowerShell 5.1 x64 avec -STA.'
}
if (-not $Executable) { $Executable = Join-Path (Split-Path -Parent $PSScriptRoot) 'dist\StudioMaison.exe' }
$exe = (Resolve-Path -LiteralPath $Executable).ProviderPath
$temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\')
if ($Extraction -ne [Guid]::Empty) {
    # Processus séparé pour que le verrou du programme soit libéré avant le nettoyage.
    [AppContext]::SetSwitch('Switch.System.IO.UseLegacyPathHandling', $false)
    [AppContext]::SetSwitch('Switch.System.IO.BlockLongPaths', $false)
    Add-Type -AssemblyName System.IO.Compression
    $dest = [IO.Path]::Combine($temp, 'StudioMaison-test-' + $Extraction.ToString('N'))
    if (Test-Path -LiteralPath $dest) { throw 'Dossier de test déjà présent.' }
    $app = [Reflection.Assembly]::LoadFile($exe)
    $classe = $app.GetType('StudioMaison.Deploiement', $true)
    $installer = $classe.GetMethod('InstallerPourTest', [Reflection.BindingFlags]'Static,NonPublic')
    if (-not $installer) { throw 'Déploiement de test non disponible.' }
    $resultat = $installer.Invoke($null, @($dest, $null))
    if ($resultat -ne $dest) { throw 'Destination inattendue.' }
    return
}

$id = [Guid]::NewGuid().ToString('N')
$app = Join-Path $temp "StudioMaison-test-$id"
$profil = Join-Path $temp "StudioMaison-profil-test-$id"
$utf = [Text.UTF8Encoding]::new($false)
$systeme = [Environment]::SystemDirectory
$ps = Join-Path $systeme 'WindowsPowerShell\v1.0\powershell.exe'

function Invoke-StudioVerification {
    param([string]$Nom, [string]$Binaire, [string]$Arguments, [string]$Entree = '', [int]$Secondes = 45)
    $info = [Diagnostics.ProcessStartInfo]::new($Binaire, $Arguments)
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.WorkingDirectory = if ($Nom -eq 'Extraction') { $profil } else { $app }
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.StandardOutputEncoding = $utf
    $info.StandardErrorEncoding = $utf
    $vars = $info.EnvironmentVariables
    $vars.Clear()
    foreach ($cle in @('SystemRoot','windir','ComSpec','PATHEXT','OS','SystemDrive','ProgramFiles',
            'ProgramFiles(x86)','ProgramW6432','PROCESSOR_ARCHITECTURE','NUMBER_OF_PROCESSORS')) {
        $valeur = [Environment]::GetEnvironmentVariable($cle)
        if ($valeur) { $vars[$cle] = $valeur }
    }
    $vars['PATH'] = "$systeme;$systeme\WindowsPowerShell\v1.0"
    $vars['PSModulePath'] = "$systeme\WindowsPowerShell\v1.0\Modules"
    $vars['HOME'] = $vars['USERPROFILE'] = $profil
    $vars['APPDATA'] = Join-Path $profil 'Roaming'
    $vars['LOCALAPPDATA'] = Join-Path $profil 'Local'
    $vars['TEMP'] = $vars['TMP'] = if ($Nom -eq 'Extraction') { $temp } else { Join-Path $profil 'Temp' }
    $vars['NODE_PATH'] = Join-Path $app 'runtime\alexa\pc\node_modules'
    $processus = [Diagnostics.Process]::Start($info)
    try {
        $sortie = $processus.StandardOutput.ReadToEndAsync()
        $erreurs = $processus.StandardError.ReadToEndAsync()
        if ($Entree) {
            $octets = $utf.GetBytes($Entree + [Environment]::NewLine)
            $processus.StandardInput.BaseStream.Write($octets, 0, $octets.Length)
        }
        $processus.StandardInput.Close()
        if (-not $processus.WaitForExit($Secondes * 1000)) {
            $processus.Kill()
            $processus.WaitForExit()
            throw "Délai dépassé pendant le test $Nom."
        }
        $texte = $sortie.GetAwaiter().GetResult().Trim()
        $err = $erreurs.GetAwaiter().GetResult().Trim()
        if ($processus.ExitCode -ne 0) { throw "Échec du test $Nom ($($processus.ExitCode)). $err" }
        return $texte
    } finally { $processus.Dispose() }
}

if ((Test-Path -LiteralPath $app) -or (Test-Path -LiteralPath $profil)) { throw 'Collision temporaire.' }
$null = New-Item -ItemType Directory -Path $profil
try {
    foreach ($nom in 'Roaming','Local','Temp') { $null = [IO.Directory]::CreateDirectory((Join-Path $profil $nom)) }
    $params = '-NoLogo -NoProfile -NonInteractive -STA -ExecutionPolicy RemoteSigned'
    $null = Invoke-StudioVerification 'Extraction' $ps "$params -File ""$PSCommandPath"" -Executable ""$exe"" -Extraction $id" -Secondes 420
    $somme = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
    if ((Get-FileHash -LiteralPath "$app\StudioMaison.exe" -Algorithm SHA256).Hash -ne $somme) {
        throw 'La copie installée diffère du fichier de distribution.'
    }
    $fichiers = [IO.File]::ReadAllLines("$app\manifest.sha256")
    if ($fichiers -match '  (?:.*/)?(?:\.ask|\.aws|\.git|.*\.dpapi|\.env(?:\..*)?|machine\.id|.*\.vdi(?:\.zip)?|.*\.vbox|.*\.log|studio-maison-.*\.json)(?:/|$)') {
        throw 'Fichier local non distribuable dans le programme.'
    }
    if ($ComparerSources) {
        $racine = Split-Path -Parent $PSScriptRoot
        foreach ($ligne in $fichiers) {
            $relatif = $ligne.Substring(66)
            if ($relatif.StartsWith('runtime/')) { continue }
            $chemin = Join-Path $racine $relatif
            if ((Get-FileHash -LiteralPath $chemin -Algorithm SHA256).Hash -ne $ligne.Substring(0, 64)) {
                throw "Source modifiée depuis la création du programme. Recompilez le bundle pour inclure $relatif."
            }
        }
    }
    Write-Output "Déploiement vérifié. $($fichiers.Length) fichiers. SHA-256 $somme"
    $python = "$app\runtime\python\python.exe"
    $node = "$app\runtime\node\node.exe"
    $verificationPython = @'
from pathlib import Path
import os, shutil, socket, sys
def hors_ligne(*a, **k):
    raise AssertionError("Accès réseau inattendu")
socket.socket.connect = socket.getaddrinfo = hors_ligne
import acces_pc, alexa_console, alexa_pc, assistant_alexa, bureau, connexion_pc, console_pc
import controle_pc, lambda_function, processus_pc, sendspin_pc, simulateur, simulation, surveillance_pc
import pieces_pc, tunnel_pc
import modele_pieces, groupes_pc, zones_ha
import commandes_pc, lexique_pc, memoire_pc, options_pc, testeur_vocal, transfert_pc
import dialogue_pc, interruption_pc, raccourcis_pc
import preuve_alexa, installation_alexa, foyer_prive, smart_home, scripts_ha, ecoute_ha
assert not bureau.executer({"action":"diagnostic_alexa"})["autorise"]
assert not preuve_alexa.creation_locale("amzn1.ask.skill.exemple")
assert callable(ecoute_ha.surveiller_ha) and callable(smart_home.executer_script)
assert not dialogue_pc.etat_dialogue({})["conversation"]["enchainer"]
assert dialogue_pc.etat_dialogue({})["conversation"]["mode"] == "aucun"
assert callable(interruption_pc.surveiller_interruptions)
assert any(a["action"] == "Pause" for a in raccourcis_pc.actions_raccourcis())
zones = zones_ha.importer_zones({},'["Salon","Cuisine","Bureau"]')
assert zones == ["Bureau","Cuisine","Salon"]
personnalise = modele_pieces.generer(zones)["interactionModel"]
assert 0 < testeur_vocal._local(personnalise, zones) <= 250
assert personnalise["languageModel"]["types"][0]["name"] == "STUDIO_PIECE"
assert modele_pieces.decoder({"name":"MuetPiece","slots":{"zone":{"value":"bureau"}}}, zones)["action"] == "Muet"
assert modele_pieces.exemple("Bureau").startswith("joue au bureau")
assert callable(groupes_pc.commande_groupe)
assert tunnel_pc.etat_tunnel({}) == {"fixe": False, "hote": ""}
assert bureau.executer({"action":"bilan"})["pret"] is False
app = Path.cwd()
assert sys.flags.isolated and Path(sys.executable) == app/"runtime/python/python.exe"
assert (app/"runtime/python/pythonw.exe").is_file()
assert all(shutil.which(n) is None for n in ("python","py","node","ask"))
assert Path.home() == Path(os.environ["USERPROFILE"])
assert connexion_pc.dossier_pc() == Path(os.environ["LOCALAPPDATA"])/"StudioMaison/Alexa/pc"
assert connexion_pc.runtime_alexa() == app/"runtime/alexa"
assert Path(connexion_pc.node_pc()) == app/"runtime/node/node.exe"
assert Path(alexa_console.trouver_ask()) == app/"runtime/alexa/outils/node_modules/ask-cli/dist/bin/ask.js"
assert sendspin_pc._programme() == app/"runtime/alexa/sendspin/sendspin-cli.exe"
assert connexion_pc.adresse_privee("192.168.10.8") == "192.168.10.8"
assert not assistant_alexa.profil_present()
cas = alexa_console.corpus()
assert len(cas) == 182 and {n for _,n,_,_ in cas} == set(lambda_function.NAMES)
assert simulation.Simulation().run("joue au salon le titre essai")["ok"]
print("Python", sys.version.split()[0], "-", len(cas), "phrases, simulation et chemins locaux OK.")
'@
    Invoke-StudioVerification 'Modules Python' $python '-B -X utf8 -' $verificationPython
    $etat = Invoke-StudioVerification 'Bureau' $python '-B -X utf8 pilote\bureau.py' '{"action":"etat"}' | ConvertFrom-Json
    if (-not $etat.ok -or $etat.profil -or $etat.adresse -or $etat.skill -or $etat.lecteur -or $etat.serveur -or
        $etat.qobuz -or $etat.relais -or $etat.connecte -or $etat.natif -or $etat.acces) { throw 'Profil non vierge.' }
    $ask = Invoke-StudioVerification 'Assistant Alexa' $python '-B -X utf8 pilote\assistant_alexa.py' '{"action":"etat"}' | ConvertFrom-Json
    if (-not $ask.ok -or $ask.autorise -or $ask.skill) { throw 'Autorisation Alexa inattendue.' }
    $sorties = Invoke-StudioVerification 'Sorties audio' $python '-B -X utf8 pilote\bureau.py' '{"action":"sorties"}' | ConvertFrom-Json
    if (-not $sorties.ok -or @($sorties.sorties | Where-Object { $_ -notlike 'portaudio:directsound:*' }).Count) {
        throw 'Énumération DirectSound invalide.'
    }
    Write-Output "Foyer vierge, aucun compte, $(@($sorties.sorties).Count) sortie(s) DirectSound."
    $verificationNode = @'
const assert = require("node:assert/strict");
const path = require("node:path");
assert.equal(process.execPath.toLowerCase(),path.resolve("runtime/node/node.exe").toLowerCase());
assert.equal(typeof require("./pilote/relais_pc.js").creerServeur, "function");
assert.equal(typeof WebSocket, "function");
assert.ok(require("node:fs").existsSync("./pilote/evenements_ha.js"));
assert.equal(typeof require("ask-sdk-express-adapter").TimestampVerifier, "function");
console.log("Node",process.version,"- relais et SDK locaux OK.");
'@
    Invoke-StudioVerification 'Relais Node' $node '-' $verificationNode
    $cli = 'runtime\alexa\outils\node_modules\ask-cli\dist\bin\ask.js'
    $aide = Invoke-StudioVerification 'ASK CLI' $node "$cli configure --help"
    if ($aide -notmatch 'ask configure' -or $aide -notmatch '--profile') { throw 'Aide ASK indisponible.' }
    foreach ($outil in 'pc\cloudflared.exe','sendspin\sendspin-cli.exe') {
        $version = Invoke-StudioVerification $outil "$app\runtime\alexa\$outil" '--version'
        if ($version -notmatch '\d+\.\d+\.\d+') { throw "Version indisponible pour $outil." }
    }
    $verificationWindows = @'
$ErrorActionPreference = 'Stop'
foreach ($script in (Get-ChildItem -LiteralPath .\windows -Filter '*.ps1')) { $null = [scriptblock]::Create([IO.File]::ReadAllText($script.FullName)) }
. .\windows\Demarrage-Alexa.ps1
if ((Find-AlexaPythonw) -ne (Resolve-Path .\runtime\python\pythonw.exe).ProviderPath) { exit 1 }
Write-Output 'OK'
'@
    $controle = Invoke-StudioVerification 'Scripts Windows' $ps "$params -Command -" $verificationWindows
    if ($controle -ne 'OK') { throw 'Résolution incorrecte de Python pour le démarrage.' }
    $detection = Invoke-StudioVerification 'Détection' $ps "$params -File windows\Preparer-Foyer.ps1 -Action Diagnostic" | ConvertFrom-Json
    if ($detection.vm -or -not $detection.ok) { throw 'Diagnostic sans VM incorrect.' }
    Write-Output 'OK. ASK, Cloudflare, Sendspin et diagnostic Windows hors ligne. Aucune installation du serveur.'
    if ($VerifierFoyer) {
        # Test facultatif du pont natif, en lecture seule sur le foyer déjà associé.
        $assembly = [Reflection.Assembly]::LoadFile($exe)
        $type = $assembly.GetType('StudioMaison.Services', $true)
        $flags = [Reflection.BindingFlags]'Instance,NonPublic,Public'
        $client = $type.GetConstructors($flags)[0].Invoke([object[]]@([string]$app))
        $appel = $type.GetMethod('Appel',$flags)
        $windows = $type.GetMethod('Windows',$flags)
        $courant = $appel.Invoke($client,[object[]]@('etat',$null,30,$false)).GetAwaiter().GetResult()
        if (-not ($courant['ok'] -and $courant['profil'] -and $courant['qobuz'] -and $courant['lecteur'])) {
            throw 'Le lecteur et la source du foyer ne sont pas disponibles.'
        }
        $sortiesRE = $appel.Invoke($client,[object[]]@('sorties',$null,25,$false)).GetAwaiter().GetResult()
        if ($courant['natif'] -and (-not $sortiesRE['ok'] -or $sortiesRE['sorties'] -notcontains $courant['sortie'])) {
            throw 'Sortie du foyer absente de la liste détectée par le bundle.'
        }
        $inventaire = $appel.Invoke($client,[object[]]@('enceintes',$null,30,$false)).GetAwaiter().GetResult()
        if (-not $inventaire['ok'] -or -not $inventaire['pieces'].Count -or -not $inventaire['enceintes'].Count) {
            throw 'Inventaire du foyer incomplet.'
        }
        $bilan = $appel.Invoke($client,[object[]]@('bilan',$null,70,$false)).GetAwaiter().GetResult()
        if (-not $bilan['ok'] -or $bilan['controles'].Count -lt 4) { throw 'Bilan de fin incomplet.' }
        Write-Output ("Inventaire et bilan silencieux du foyer. {0} pièce(s), {1} contrôles, résultat des services {2}." -f $inventaire['pieces'].Count,$bilan['controles'].Count,$bilan['pret'])
        $argsRecherche = [Collections.Generic.Dictionary[string,object]]::new()
        $argsRecherche.Add('intention','TitreSalon')
        $argsRecherche.Add('zones',[string[]]@($courant['piece']))
        $argsRecherche.Add('valeur','get lucky daft punk')
        $catalogue = $appel.Invoke($client,[object[]]@('rechercher',$argsRecherche,30,$false)).GetAwaiter().GetResult()
        if (-not $catalogue['ok'] -or -not $catalogue['resultats'].Count) { throw 'Recherche du bureau sans résultat.' }
        $diagnostic = $windows.Invoke($client,[object[]]@('Diagnostic',0)).GetAwaiter().GetResult()
        $demarrage = $windows.Invoke($client,[object[]]@('Demarrage',0)).GetAwaiter().GetResult()
        if (-not $diagnostic['ok'] -or -not $diagnostic['vm'] -or -not $demarrage['ok']) { throw 'Diagnostic Windows incorrect.' }
        Write-Output ("Pont C# du foyer vérifié. Lecteur actif, sortie associée, VM et {0} résultats Qobuz. Démarrage {1}." -f $catalogue['resultats'].Count,$demarrage['sourceDemarrage'])
    }
} finally {
    foreach ($dossier in $app, $profil) {
        if (-not (Test-Path -LiteralPath $dossier)) { continue }
        $cible = (Resolve-Path -LiteralPath $dossier).ProviderPath
        if ($cible -ne $dossier -or (Split-Path -Parent $cible) -ne $temp -or
            (Split-Path -Leaf $cible) -notmatch "^StudioMaison-(profil-)?test-$id$" -or
            ((Get-Item -LiteralPath $cible -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Nettoyage refusé. Dossier temporaire inattendu.'
        }
        [IO.Directory]::Delete($cible, $true)
    }
}
