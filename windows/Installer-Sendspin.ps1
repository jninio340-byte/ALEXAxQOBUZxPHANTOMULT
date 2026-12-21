#requires -Version 5.1
# Lecteur isolé de l’installation personnelle de sendspin-cli et du dossier Git.
[CmdletBinding()]
param([switch]$Lister)

$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Studio-Maison.ps1')
$dossier = Join-Path $env:LOCALAPPDATA 'StudioMaison\Alexa\sendspin'
$null = [IO.Directory]::CreateDirectory($dossier)
$nom = 'sendspin-cli-1.0.1-windows-x86_64.zip'
$zip = Join-Path $dossier $nom
$exe = Join-Path $dossier 'sendspin-cli.exe'
if (-not (Test-Path -LiteralPath $exe)) {
    Receive-CheckedFile "https://github.com/Sendspin/sendspin-cpp-cli/releases/download/v1.0.1/$nom" $zip '406d75cb94ee6727a52196a74a5d8ada71f478c8445c7746317c6a744ff4fa4b'
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive = [IO.Compression.ZipFile]::OpenRead($zip)
    try {
        $entree = $archive.GetEntry('sendspin-cli-1.0.1-windows-x86_64/sendspin-cli.exe')
        if (-not $entree) { throw 'Archive sans lecteur.' }
        [IO.Compression.ZipFileExtensions]::ExtractToFile($entree, $exe, $false)
    } finally { $archive.Dispose() }
}
if ((Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash -ne '1f3f7baeda2c654c9e5ac17ed3f93dd1ff5d49617d36cc1d288d5d20014e52b1') {
    throw 'Lecteur différent de la version vérifiée. Le fichier existant est conservé.'
}
& $exe --version
if ($LASTEXITCODE) { throw 'Échec de la vérification de Sendspin.' }
if ($Lister) { & $exe -l }
