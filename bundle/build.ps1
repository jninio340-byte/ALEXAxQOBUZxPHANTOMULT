#requires -Version 5.1
# Compilation x64 sur Windows : Python 3.13+, Node.js avec npm, SDK .NET 10.
[CmdletBinding(DefaultParameterSetName='Complet')]
param(
    [Parameter(ParameterSetName='Dependances', Mandatory=$true)][switch]$PrepareOnly,
    [Parameter(ParameterSetName='Controle', Mandatory=$true)][switch]$TesterInterface,
    [Parameter(ParameterSetName='Interface', Mandatory=$true)][switch]$RecompileOnly,
    [Parameter(ParameterSetName='Archive', Mandatory=$true)][switch]$PayloadOnly
)
$ErrorActionPreference = 'Stop'
$racine = Split-Path -Parent $PSScriptRoot
$dossier = Join-Path $racine 'dist'
$app = Join-Path $PSScriptRoot 'app'
$obj = Join-Path $PSScriptRoot 'obj'
$null = New-Item -ItemType Directory -Force -Path $obj, $dossier
$payload = Join-Path $obj 'payload.zip'
$executable = Join-Path $dossier 'StudioMaison.exe'
$framework = Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319'
$avant = $env:PYTHONIOENCODING
Push-Location -LiteralPath $racine
try {
    if (-not $RecompileOnly -and -not $TesterInterface) {
        $env:PYTHONIOENCODING = 'utf-8'
        $parameters = @('-3','-B',(Join-Path $PSScriptRoot 'payload.py'))
        if ($PrepareOnly) { $parameters += '--prepare-only' }
        & py.exe @parameters
        if ($LASTEXITCODE) { throw 'Echec de la preparation du bundle.' }
        if ($PrepareOnly -or $PayloadOnly) { return }
    }
    if ($TesterInterface) {
        $null = New-Item -ItemType Directory -Force -Path $dossier
    } elseif (-not (Test-Path -LiteralPath $payload -PathType Leaf)) {
        throw 'Archive absente. Lancez une premiere compilation sans -RecompileOnly.'
    }
    $roslyn = @(& dotnet.exe --list-sdks | ForEach-Object {
        if ($_ -match '^(10\.\d+\.\d+) \[(.+)\]$') {
            [pscustomobject]@{
                Version = [version]$Matches[1]
                Chemin = Join-Path $Matches[2] ($Matches[1] + '\Roslyn\bincore\csc.dll')
            }
        }
    }) | Sort-Object Version -Descending | Select-Object -First 1
    if (-not $roslyn -or -not (Test-Path -LiteralPath $roslyn.Chemin -PathType Leaf)) {
        throw 'Le SDK .NET 10 est requis pour compiler le lanceur.'
    }
    $sources = @(Get-ChildItem -LiteralPath $app -Filter '*.cs' -File | Sort-Object Name)
    if (-not $sources.Count) { throw 'Sources WPF absentes.' }
    $vue = @(Get-ChildItem -LiteralPath $app -Filter '*.xaml' -File | Sort-Object Name)
    $assemblies = @(
        'mscorlib', 'System', 'System.Core', 'System.Configuration', 'System.Data',
        'System.Drawing', 'System.IO.Compression', 'System.IO.Compression.FileSystem',
        'System.Management', 'System.Net.Http', 'System.Runtime.Serialization',
        'System.Security', 'System.Web', 'System.Web.Extensions', 'System.Windows.Forms',
        'System.Xaml', 'System.Xml', 'System.Xml.Linq', 'Microsoft.CSharp',
        'WPF\PresentationFramework', 'WPF\PresentationCore', 'WPF\WindowsBase',
        'WPF\WindowsFormsIntegration', 'WPF\UIAutomationTypes', 'WPF\UIAutomationProvider', 'WPF\System.Speech'
    )
    $options = @(
        '/nologo', '/noconfig', '/nostdlib+', '/target:winexe', '/platform:x64',
        '/main:StudioMaison.Program', '/optimize+', '/debug-', '/deterministic+',
        '/langversion:latest', '/codepage:65001', '/utf8output',
        ('/out:' + $executable), ('/resource:' + $payload + ',payload.zip'),
        ('/win32manifest:' + (Join-Path $PSScriptRoot 'manifest.xml'))
    )
    $icone = Join-Path $obj 'StudioMaison.ico'
    & (Join-Path $PSScriptRoot 'icone.ps1') -Destination $icone
    if (Test-Path -LiteralPath $icone -PathType Leaf) {
        $options += '/win32icon:' + $icone
    }
    foreach ($assembly in $assemblies) {
        $path = Join-Path $framework "$assembly.dll"
        if (-not (Test-Path -LiteralPath $path -PathType Leaf)) { throw "Reference .NET Framework absente : $path" }
        $options += '/reference:' + $path
    }
    foreach ($fichier in $vue) {
        $options += '/resource:' + $fichier.FullName + ',' + $fichier.Name
    }
    $options += $sources.FullName
    if ($TesterInterface) {
        $executable = Join-Path $obj 'Test-StudioMaison.exe'
        $options = @($options | Where-Object { $_ -notmatch '^/(out|main|target):|^/resource:.*payload.zip,payload.zip$' })
        $options += @('/target:exe', '/main:StudioMaison.TestInterface', ('/out:' + $executable), (Join-Path $PSScriptRoot 'tests\Interface.cs'))
    }
    & dotnet.exe $roslyn.Chemin @options
    if ($LASTEXITCODE) { throw 'Echec de compilation C#.' }
    if ($TesterInterface) {
        & $executable $obj
        if ($LASTEXITCODE) { throw 'Echec du test WPF.' }
        return
    }
    $identite = [Reflection.AssemblyName]::GetAssemblyName($executable)
    if ($identite.Name -ne 'StudioMaison') { throw 'Identite du lanceur inattendue.' }
    $somme = (Get-FileHash -LiteralPath $executable -Algorithm SHA256).Hash.ToLowerInvariant()
    [IO.File]::WriteAllText($executable + '.sha256', $somme + '  StudioMaison.exe' + [Environment]::NewLine,
                            [Text.Encoding]::ASCII)
    Write-Host ("{0} ({1:N1} Mio)" -f $executable, ((Get-Item -LiteralPath $executable).Length / 1MB))
    Write-Host "SHA-256 $somme"
} finally {
    $env:PYTHONIOENCODING = $avant
    Pop-Location
}
