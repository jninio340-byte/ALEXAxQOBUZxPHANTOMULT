#requires -Version 5.1
# Faux chargeur et fausses archives dans deux répertoires temporaires neufs. Aucun raccourci.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.IO.Compression
$id = [guid]::NewGuid().ToString('N')
$temp = [IO.Path]::GetFullPath([IO.Path]::GetTempPath()).TrimEnd('\')
$travail = Join-Path $temp "StudioMaison-test-source-$id"
$cible = Join-Path $temp "StudioMaison-test-app-$id"
$utf = [Text.UTF8Encoding]::new($false)
$fx = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319'
$sdk = (& dotnet --list-sdks | Select-Object -Last 1)
if ($sdk -notmatch '^(\S+) \[([^\]]+)\]') { throw 'SDK .NET non détecté.' }
$csc = Join-Path $Matches[2] "$($Matches[1])\Roslyn\bincore\csc.dll"
$source = Join-Path $PSScriptRoot 'app\Deploiement.cs'
$fichiers = @('pilote/bureau.py','pilote/assistant_alexa.py','pilote/alexa_pc.py','pilote/relais_pc.js',
    'pilote/pieces_pc.py','pilote/tunnel_pc.py',
    'pilote/zones_ha.py','pilote/modele_pieces.py','pilote/groupes_pc.py',
    'pilote/commandes_pc.py','pilote/lexique_pc.py','pilote/memoire_pc.py',
    'pilote/options_pc.py','pilote/testeur_vocal.py','pilote/transfert_pc.py',
    'pilote/dialogue_pc.py','pilote/interruption_pc.py','pilote/raccourcis_pc.py',
    'pilote/preuve_alexa.py','pilote/installation_alexa.py','pilote/foyer_prive.py',
    'pilote/smart_home.py','pilote/scripts_ha.py','pilote/ecoute_ha.py','pilote/evenements_ha.js',
    'pilote/fr-FR.json','pilote/acces_pc.py','pilote/connexion_pc.py','pilote/console_pc.py','pilote/controle_pc.py',
    'pilote/processus_pc.py','pilote/sendspin_pc.py','pilote/surveillance_pc.py','pilote/lambda_function.py',
    'windows/Preparer-Foyer.ps1','windows/Demarrage-Alexa.ps1','windows/Studio-Maison.ps1','windows/Reprendre-Studio.ps1',
    'runtime/python/python.exe','runtime/python/pythonw.exe','runtime/python/python314.dll','runtime/python/python314.zip',
    'runtime/python/python314._pth','runtime/node/node.exe','runtime/alexa/pc/cloudflared.exe',
    'runtime/alexa/pc/node_modules/ask-sdk-express-adapter/package.json',
    'runtime/alexa/outils/node_modules/ask-cli/dist/bin/ask.js','runtime/alexa/sendspin/sendspin-cli.exe')

function Write-FauxFichier($Archive, $Chemin, $Texte, [bool]$Lien = $false) {
    $item = $Archive.CreateEntry($Chemin)
    if ($Lien) { $item.ExternalAttributes = -1610612736 }  # S_IFLNK
    $flux = $item.Open()
    try { $octets = $utf.GetBytes($Texte); $flux.Write($octets, 0, $octets.Length) }
    finally { $flux.Dispose() }
}

function New-FauxProgramme([string]$Version, [string]$Intrus = '') {
    $nomArchive = Join-Path $travail "$Version.zip"
    $archive = [IO.Compression.ZipArchive]::new([IO.File]::Create($nomArchive), [IO.Compression.ZipArchiveMode]::Create)
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        $liste = $fichiers
        if ($Intrus) { $liste += $Intrus }
        $empreintes = foreach ($nom in $liste) {
            if ($Version -eq 'incomplet' -and $nom -eq 'pilote/bureau.py') { continue }
            Write-FauxFichier $archive $nom $Version ($Version -eq 'lien' -and $nom -eq $Intrus)
            $somme = [BitConverter]::ToString($sha.ComputeHash($utf.GetBytes($Version))).Replace('-', '').ToLowerInvariant()
            if ($Version -eq 'corrompu' -and $nom -eq 'pilote/bureau.py') { $somme = '0' * 64 }
            if ($Version -eq 'nonliste' -and $nom -eq $Intrus) { continue }
            "$somme  $nom"
        }
        Write-FauxFichier $archive 'manifest.sha256' ($empreintes -join [char]10)
    } finally { $archive.Dispose(); $sha.Dispose() }
    $exe = Join-Path $travail "$Version.exe"
    & dotnet $csc /nologo /target:exe /langversion:7.3 /platform:x64 /nostdlib+ /r:"$fx\mscorlib.dll" /r:"$fx\System.dll" /r:"$fx\System.Core.dll" /r:"$fx\System.IO.Compression.dll" /r:"$fx\System.IO.Compression.FileSystem.dll" /out:"$exe" /resource:"$nomArchive,payload.zip" $source "$travail\Test.cs"
    if ($LASTEXITCODE) { throw "Échec de compilation du chargeur fictif $Version." }
}

function Assert-FauxProgramme([string]$Version, [string]$Attendu) {
    $resultat = & "$travail\$Version.exe" $cible
    if ($LASTEXITCODE -ne 0 -or $resultat -ne $Attendu) {
        throw "Scénario $Version. Attendu $Attendu. Reçu $resultat."
    }
}

function Assert-Intact([string]$Version) {
    if ([IO.File]::ReadAllText("$cible\pilote\bureau.py") -ne $Version) { throw 'Version antérieure modifiée.' }
}

if ((Test-Path -LiteralPath $travail) -or (Test-Path -LiteralPath $cible)) { throw 'Collision temporaire.' }
$null = New-Item -ItemType Directory -Path $travail
try {
    $code = @'
using System;
using System.IO;
using StudioMaison;
[assembly: System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.8")]
class Test {
    static int Main(string[] args) {
        AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling", false);
        AppContext.SetSwitch("Switch.System.IO.BlockLongPaths", false);
        int dernier = 0;
        bool extrait = false;
        try {
            string dossier = Deploiement.InstallerPourTest(args[0], (texte, progression) => {
                if (progression < dernier || progression > 100) throw new Exception("progression");
                dernier = progression;
                extrait |= progression == 5;
            });
            if (dernier != 100 || dossier != args[0]) return 2;
            Console.WriteLine(extrait ? "EXTRAIT" : "INCHANGE");
        } catch (Exception e) {
            Console.WriteLine(e.GetType().Name);
            if (e.GetType() != typeof(IOException) && e.GetType() != typeof(InvalidDataException)) {
                Console.WriteLine(e); return 1;
            }
        }
        return 0;
    }
}
'@
    [IO.File]::WriteAllText("$travail\Test.cs", $code, $utf)
    New-FauxProgramme 'ancienne'
    $null = New-Item -ItemType Directory -Path $cible
    [IO.File]::WriteAllText("$cible\original", 'intact')
    Assert-FauxProgramme ancienne IOException
    if ([IO.File]::ReadAllText("$cible\original") -ne 'intact') { throw 'Dossier inconnu modifié.' }
    Remove-Item -LiteralPath "$cible\original"
    Remove-Item -LiteralPath $cible
    Assert-FauxProgramme ancienne EXTRAIT
    Assert-FauxProgramme ancienne INCHANGE
    [IO.File]::WriteAllText("$cible\pilote\bureau.py", 'modifie')
    Assert-FauxProgramme ancienne EXTRAIT
    Assert-Intact ancienne
    foreach ($essai in @(
        @('corrompu', ''), @('incomplet', ''), @('nonliste', 'intrus'),
        @('lien', 'runtime/lien'), @('collision', 'PILOTE/BUREAU.py'),
        @('traversee', "../detour-$id"), @('absolu', '/exemple'), @('reserve', 'runtime/NUL.txt'),
        @('flux', 'runtime/outils:notes'), @('ambigu', 'pilote/nom. /test')
    )) {
        New-FauxProgramme $essai[0] $essai[1]
        Assert-FauxProgramme $essai[0] InvalidDataException
        Assert-Intact ancienne
    }
    if (Test-Path -LiteralPath "$temp\detour-$id") { throw 'Écriture hors du dossier autorisé.' }
    New-FauxProgramme 'nouvelle' ('runtime/' + ('sous-dossier-test/' * 15) + 'long.txt')
    $garde = [IO.File]::OpenRead("$cible\.studio-maison.install")
    try { Assert-FauxProgramme nouvelle IOException } finally { $garde.Dispose() }
    Assert-Intact ancienne
    Assert-FauxProgramme nouvelle EXTRAIT
    Assert-FauxProgramme nouvelle INCHANGE
    Assert-Intact nouvelle
    $copies = @(Get-ChildItem -LiteralPath $temp -Directory -Filter "StudioMaison-test-app-$id.precedent-*")
    if ($copies.Count -ne 2) { throw 'Sauvegardes de la version modifiée ou précédente absentes.' }
    $textes = @($copies | ForEach-Object { [IO.File]::ReadAllText((Join-Path $_.FullName 'pilote\bureau.py')) })
    if ($textes -notcontains 'modifie' -or $textes -notcontains 'ancienne') { throw 'Sauvegarde altérée.' }
    Write-Output 'OK. Installation isolée, relance, réparation, mise à jour, sauvegardes, verrou et 10 archives invalides.'
} finally {
    $noms = @($travail, $cible) + @(Get-ChildItem -LiteralPath $temp -Directory -Filter "StudioMaison-test-app-$id.precedent-*" | ForEach-Object { $_.FullName })
    foreach ($dossier in $noms) {
        if (-not (Test-Path -LiteralPath $dossier)) { continue }
        $absolu = (Resolve-Path -LiteralPath $dossier).ProviderPath
        if ($absolu -ne $dossier -or (Split-Path -Parent $absolu) -ne $temp -or
            (Split-Path -Leaf $absolu) -notmatch "^StudioMaison-test-(source|app)-$id(\.precedent-[a-f0-9]{32})?$" -or
            ((Get-Item -LiteralPath $absolu -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Dossier de test inattendu, nettoyage refusé.'
        }
        [IO.Directory]::Delete($absolu, $true)
    }
}
