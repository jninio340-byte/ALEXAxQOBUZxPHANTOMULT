#requires -Version 5.1
# Les objets COM, le système de fichiers et le profil utilisateur sont tous simulés.
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'Demarrage-Alexa.ps1')

function Assert-Demarrage {
    param([bool]$Test, [string]$Detail)
    if (-not $Test) { throw "Échec du test de démarrage. $Detail" }
}

$faux = [pscustomobject]@{
    Nom='StudioMaison-Alexa-SID-Fictif'
    Marque='StudioMaison-Alexa v1 | SID-Fictif | C:\Copie test'
    Sid='SID-Fictif'
    Racine='C:\Copie test'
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
        $declencheur = [pscustomobject]@{ UserId='' }
        $actions = [pscustomobject]@{ Premier=$action; Count=1 }
        $declencheurs = [pscustomobject]@{ Premier=$declencheur }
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

Assert-Demarrage ((Set-AlexaDemarrage Etat) -like '*désactivé*') 'État initial.'
$null = Set-AlexaDemarrage Activer
$null = Set-AlexaDemarrage Activer
$null = Set-AlexaDemarrage Etat
Assert-Demarrage (($inscriptions -join ',') -eq 'tâche') 'Double inscription.'
$serviceTest = $false
Assert-DemarrageRefuse Activer 'déjà inscrite'
$serviceTest = $true
$def = $tacheTest.Definition
Assert-Demarrage ($def.Principal.UserId -eq $faux.Sid -and $def.Triggers.Premier.UserId -eq $faux.Sid -and
    $def.Principal.LogonType -eq 3 -and $def.Principal.RunLevel -eq 0) 'Portée de session.'
Assert-Demarrage ($def.Actions.Premier.Path -eq $interpreteur -and $def.Actions.Premier.Arguments -eq $faux.Arguments -and
    $def.Actions.Premier.WorkingDirectory -eq $faux.Racine) 'Interpréteur et chemins avec espaces.'
Assert-Demarrage ($def.Settings.ExecutionTimeLimit -eq 'PT0S' -and $def.Settings.StartWhenAvailable -and
    -not $def.Settings.DisallowStartIfOnBatteries -and -not $def.Settings.StopIfGoingOnBatteries -and
    $def.Settings.MultipleInstances -eq 2 -and $def.Settings.RestartCount -ge 1 -and
    $def.Settings.RestartInterval -eq 'PT1M') 'Continuité et redémarrage.'
$def.Actions.Premier.WorkingDirectory = 'C:\Autre copie'
Assert-DemarrageRefuse Activer 'autre copie'
Assert-DemarrageRefuse Desactiver 'autre copie'
$def.Actions.Premier.WorkingDirectory = $faux.Racine
$null = Set-AlexaDemarrage Desactiver
$null = Set-AlexaDemarrage Desactiver
Assert-Demarrage (($inscriptions -join ',') -eq 'tâche,retirer la tâche') 'Retrait idempotent.'
$lectureRefusee = $true
Assert-DemarrageRefuse Activer 'vérifier la tâche'
$lectureRefusee = $false
$refus = $true
$inscriptions = @()
$null = Set-AlexaDemarrage Activer
$refus = $false
$null = Set-AlexaDemarrage Activer
Assert-Demarrage (($inscriptions -join ',') -eq 'raccourci') 'Conserver le raccourci si le service revient.'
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
