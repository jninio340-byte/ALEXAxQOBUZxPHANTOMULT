#requires -Version 5.1
# Les objets COM, le système de fichiers et le profil utilisateur sont tous simulés.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Demarrage-Alexa.ps1')

function Assert-Demarrage {
    param([bool]$Test, [string]$Detail)
    if (-not $Test) { throw "Échec du test de démarrage. $Detail" }
}

# Un bundle complet se suffit à lui-même. Aucun lancement de Python pendant ce test.
& {
    function py.exe { throw 'Lanceur système appelé malgré le Python intégré.' }
    function Test-Path {
        param($LiteralPath, $PathType)
        if ($LiteralPath -eq 'C:\Kit intégré\runtime\python\pythonw.exe') { return $disponible }
        return $LiteralPath -in @('C:\Kit intégré\pilote\alexa_pc.py', 'C:\Kit intégré\runtime\python',
                                  'C:\Kit intégré\runtime\python\python.exe')
    }
    $disponible = $true
    Assert-Demarrage ((Find-AlexaPythonw 'C:\Kit intégré') -eq 'C:\Kit intégré\runtime\python\pythonw.exe') 'Python intégré.'
    $disponible = $false
    $erreur = ''
    try { $null = Find-AlexaPythonw 'C:\Kit intégré' } catch { $erreur = $_.Exception.Message }
    Assert-Demarrage ($erreur -like '*intégré incomplet*') 'Refuser un runtime incomplet.'
}

$faux = [pscustomobject]@{
    Nom='StudioMaison-Alexa-SID-Fictif'
    Marque='StudioMaison-Alexa v1 | SID-Fictif | C:\Copie test'
    Sid='SID-Fictif'
    Compte='PC\Fictif'
    CompteCourt='Fictif'
    Racine='C:\Copie test'
    PythonIntegre=$null
    Arguments='-B "C:\Copie test\pilote\alexa_pc.py" --automatique'
    Raccourci='C:\Dossier fictif\StudioMaison-Alexa.lnk'
}
$interpreteur = 'C:\Outils Python\pythonw.exe'
$inscriptions = @()
$tacheTest = $null
$lienTest = $null
$serviceTest = $true
$refus = $false
$lectureRefusee = $false
$temoinTest = $false

function Get-AlexaDemarrage { return $script:faux }
function Find-AlexaPythonw { return $script:interpreteur }
function Get-AlexaTemoin { param($Config) return $script:temoinTest }
function Set-AlexaTemoin { param($Config, $Actif) $script:temoinTest = $Actif }
function Get-AlexaRaccourci { param($Config) return $script:lienTest }
function New-AlexaRaccourci {
    param($Config, $Pythonw)
    $script:inscriptions += 'raccourci'
    $script:lienTest = [pscustomobject]@{
        TargetPath=$Pythonw; Arguments=$Config.Arguments
        Description=$Config.Marque; WorkingDirectory=$Config.Racine
    }
}
function Remove-Item {
    param($LiteralPath)
    Assert-Demarrage ($LiteralPath -eq $script:faux.Raccourci) 'Chemin de suppression inattendu.'
    $script:inscriptions += 'retirer le raccourci'
    $script:lienTest = $null
}
function Get-AlexaPlanificateur {
    if (-not $script:serviceTest) { return }
    $service = [pscustomobject]@{}
    $dossier = [pscustomobject]@{}
    $service | Add-Member ScriptMethod NewTask {
        param($Options)
        $action = [pscustomobject]@{ Type=0; Path=''; WorkingDirectory=''; Arguments='' }
        $declencheur = [pscustomobject]@{ UserId=''; Type=9; Enabled=$true }
        $actions = [pscustomobject]@{ Premier=$action; Count=1 }
        $declencheurs = [pscustomobject]@{ Premier=$declencheur; Count=1 }
        $declencheurs | Add-Member ScriptMethod Item {
            param($Numero)
            Assert-Demarrage ($Numero -eq 1) 'Index de déclencheur.'
            return $this.Premier
        }
        $actions | Add-Member ScriptMethod Create {
            param($Type)
            Assert-Demarrage ($Type -eq 0) 'Type action.'
            return $this.Premier
        }
        $actions | Add-Member ScriptMethod Item {
            param($Numero)
            Assert-Demarrage ($Numero -eq 1) 'Index action.'
            return $this.Premier
        }
        $declencheurs | Add-Member ScriptMethod Create {
            param($Type)
            Assert-Demarrage ($Type -eq 9) 'Type de déclencheur.'
            return $this.Premier
        }
        return [pscustomobject]@{
            RegistrationInfo=[pscustomobject]@{ Description='' }
            Principal=[pscustomobject]@{ UserId=''; LogonType=-1; RunLevel=-1 }
            Settings=[pscustomobject]@{
                StartWhenAvailable=$false; DisallowStartIfOnBatteries=$true
                StopIfGoingOnBatteries=$true; ExecutionTimeLimit='PT72H'
                MultipleInstances=-1; RestartInterval=''; RestartCount=0
            }
            Actions=$actions; Triggers=$declencheurs
        }
    }
    $dossier | Add-Member ScriptMethod GetTask {
        param($Nom)
        Assert-Demarrage ($Nom -eq $script:faux.Nom) 'Nom de tâche.'
        if ($script:lectureRefusee) { throw [UnauthorizedAccessException]::new() }
        if (-not $script:tacheTest) { throw [IO.FileNotFoundException]::new() }
        return $script:tacheTest
    }
    $dossier | Add-Member ScriptMethod RegisterTaskDefinition {
        param($Nom, $Definition, $Options, $Utilisateur, $Secret, $Type, $Securite)
        Assert-Demarrage ($Nom -eq $script:faux.Nom -and $Options -eq 2) 'Pas de remplacement.'
        Assert-Demarrage ($Utilisateur -eq $script:faux.Sid -and $null -eq $Secret -and $Type -eq 3) 'Profil interactif.'
        if ($script:refus) { throw [UnauthorizedAccessException]::new() }
        $script:inscriptions += 'tâche'
        $script:tacheTest = [pscustomobject]@{ Definition=$Definition; Enabled=$true }
    }
    $dossier | Add-Member ScriptMethod DeleteTask {
        param($Nom, $Options)
        Assert-Demarrage ($Nom -eq $script:faux.Nom -and $Options -eq 0) 'Retrait de tâche.'
        $script:inscriptions += 'retirer la tâche'
        $script:tacheTest = $null
    }
    return [pscustomobject]@{ Service=$service; Dossier=$dossier }
}

function Assert-DemarrageRefuse {
    param([string]$Mode, [string]$Motif)
    $ancien = $script:inscriptions.Count
    $message = ''
    try { $null = Set-AlexaDemarrage $Mode } catch { $message = $_.Exception.Message }
    Assert-Demarrage ($message -like "*$Motif*") "Refus attendu $Motif. Obtenu $message."
    Assert-Demarrage ($ancien -eq $script:inscriptions.Count) 'Modification malgré refus.'
}

function Assert-EtatBureau {
    param([string]$Source, [bool]$Actif, [bool]$Lisible = $true)
    $ancien = $script:inscriptions.Count
    $etat = Get-AlexaEtatBureau
    Assert-Demarrage ($etat.sourceDemarrage -eq $Source -and $etat.demarrage -eq $Actif -and
                      $etat.ok -eq $Lisible) "État bureau attendu $Source, reçu $($etat.sourceDemarrage)."
    Assert-Demarrage ($etat.message -notmatch 'C:\\|SID-Fictif') 'Chemin et identité privés.'
    Assert-Demarrage ($ancien -eq $script:inscriptions.Count) 'Modification pendant la lecture.'
}

Assert-Demarrage ((Set-AlexaDemarrage Etat) -like '*désactivé*') 'État initial.'
Assert-EtatBureau 'aucun' $false
$null = Set-AlexaDemarrage Activer
$null = Set-AlexaDemarrage Activer
$null = Set-AlexaDemarrage Etat
Assert-Demarrage (($inscriptions -join ',') -eq 'tâche') 'Double inscription.'
$serviceTest = $false
Assert-DemarrageRefuse Activer 'déjà inscrite'
$serviceTest = $true
$def = $tacheTest.Definition
Assert-EtatBureau 'tache' $true
$faux.PythonIntegre = 'C:\Copie test\runtime\python\pythonw.exe'
Assert-EtatBureau 'inconnu' $false $false
Assert-DemarrageRefuse Desactiver 'autre copie'
$def.Actions.Premier.Path = $faux.PythonIntegre
Assert-EtatBureau 'tache' $true
$faux.PythonIntegre = $null
$def.Actions.Premier.Path = $interpreteur
$def.Principal.UserId = $faux.Compte
Assert-EtatBureau 'tache' $true
$def.Principal.UserId = 'SID-Autre'
Assert-EtatBureau 'inconnu' $false $false
Assert-DemarrageRefuse Desactiver 'autre copie'
$def.Principal.UserId = $faux.CompteCourt
$def.Triggers.Premier.UserId = $faux.Compte
Assert-EtatBureau 'tache' $true
$faux.CompteCourt = $null
Assert-EtatBureau 'inconnu' $false $false
$faux.CompteCourt = 'Fictif'
$def.Triggers.Premier.UserId = $faux.Sid
$def.Principal.UserId = $faux.Sid
$def.Triggers.Premier.Enabled = $false
Assert-EtatBureau 'tache' $false
Assert-DemarrageRefuse Activer 'désactivée'
$def.Triggers.Premier.Enabled = $true
$def.Triggers.Premier.UserId = 'SID-Autre'
Assert-DemarrageRefuse Desactiver 'autre copie'
$def.Triggers.Premier.UserId = $faux.Sid
$def.Actions.Premier.Arguments = '-B "C:\script-inconnu.py"'
Assert-EtatBureau 'inconnu' $false $false
Assert-DemarrageRefuse Desactiver 'autre copie'
$def.Actions.Premier.Arguments = $faux.Arguments
Assert-Demarrage ($def.Principal.UserId -eq $faux.Sid -and $def.Triggers.Premier.UserId -eq $faux.Sid -and
    $def.Principal.LogonType -eq 3 -and $def.Principal.RunLevel -eq 0) 'Portée de session.'
Assert-Demarrage ($def.Actions.Premier.Path -eq $interpreteur -and $def.Actions.Premier.Arguments -eq $faux.Arguments -and
    $def.Actions.Premier.WorkingDirectory -eq $faux.Racine) 'Interpréteur et chemins avec espaces.'
Assert-Demarrage ($def.Settings.ExecutionTimeLimit -eq 'PT0S' -and $def.Settings.StartWhenAvailable -and
    -not $def.Settings.DisallowStartIfOnBatteries -and -not $def.Settings.StopIfGoingOnBatteries -and
    $def.Settings.MultipleInstances -eq 2 -and $def.Settings.RestartCount -ge 1 -and
    $def.Settings.RestartInterval -eq 'PT1M') 'Continuité et redémarrage.'
$def.Actions.Premier.WorkingDirectory = 'C:\Autre copie'
Assert-EtatBureau 'inconnu' $false $false
$def.RegistrationInfo.Description = 'StudioMaison-Alexa v1 | SID-Fictif | C:\Autre copie'
$def.Actions.Premier.Arguments = '-B "C:\Autre copie\pilote\alexa_pc.py" --automatique'
Assert-EtatBureau 'autre' $true
$tacheTest.Enabled = $false
Assert-EtatBureau 'autre' $false
$tacheTest.Enabled = $true
Assert-DemarrageRefuse Activer 'autre copie'
Assert-DemarrageRefuse Desactiver 'autre copie'
$def.RegistrationInfo.Description = $faux.Marque
$def.Actions.Premier.Arguments = $faux.Arguments
$def.Actions.Premier.WorkingDirectory = $faux.Racine
$null = Set-AlexaDemarrage Desactiver
$null = Set-AlexaDemarrage Desactiver
Assert-Demarrage (($inscriptions -join ',') -eq 'tâche,retirer la tâche') 'Retrait idempotent.'
$lectureRefusee = $true
Assert-EtatBureau 'inconnu' $false $false
Assert-DemarrageRefuse Activer 'vérifier la tâche'
$lectureRefusee = $false
$refus = $true
$inscriptions = @()
$null = Set-AlexaDemarrage Activer
$refus = $false
$null = Set-AlexaDemarrage Activer
Assert-Demarrage (($inscriptions -join ',') -eq 'raccourci') 'Conserver le raccourci si le service revient.'
Assert-EtatBureau 'raccourci' $true
$lienTest.Description = 'StudioMaison-Alexa v1 | SID-Fictif | C:\Autre copie'
$lienTest.WorkingDirectory = 'C:\Autre copie'
$lienTest.Arguments = '-B "C:\Autre copie\pilote\alexa_pc.py" --automatique'
Assert-EtatBureau 'autre' $true
$lienTest.WorkingDirectory = $faux.Racine
$lienTest.Arguments = $faux.Arguments
$lienTest.Description = 'Autre programme'
Assert-DemarrageRefuse Activer 'autre copie'
Assert-DemarrageRefuse Desactiver 'autre copie'
$lienTest.Description = $faux.Marque
$null = Set-AlexaDemarrage Desactiver
Assert-Demarrage (($inscriptions -join ',') -eq 'raccourci,retirer le raccourci') 'Retrait raccourci.'
$serviceTest = $false
Assert-Demarrage ((Set-AlexaDemarrage Activer) -like '*raccourci*') 'Planificateur absent.'
$null = Set-AlexaDemarrage Desactiver
Assert-Demarrage ($null -eq $lienTest) 'Retrait sans planificateur.'
Write-Host 'OK. Démarrage, reprise sur échec, raccourci, conflits et retrait simulés.'
