#requires -Version 5.1
# Installation par utilisateur. Ne lance ni n'arrête le relais en cours.
[CmdletBinding(DefaultParameterSetName='Etat')]
param(
    [Parameter(ParameterSetName='Activer', Mandatory=$true)][switch]$Activer,
    [Parameter(ParameterSetName='Desactiver', Mandatory=$true)][switch]$Desactiver,
    [Parameter(ParameterSetName='Etat')][switch]$Etat
)
$ErrorActionPreference = 'Stop'

function Get-AlexaDemarrage {
    $racine = Split-Path -Parent $PSScriptRoot
    $scriptPC = Join-Path $racine 'pilote\alexa_pc.py'
    $runtime = Join-Path $racine 'runtime\python'
    $pythonIntegre = if (Test-Path -LiteralPath $runtime -PathType Container) { Join-Path $runtime 'pythonw.exe' }
    $sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
    $compte = [Security.Principal.WindowsIdentity]::GetCurrent().Name
    # Le Planificateur peut conserver le nom court pour Principal et le nom qualifié
    # pour le déclencheur. N’accepter le nom court que si Windows le résout au même SID.
    $court = ($compte -split '\\')[-1]
    try {
        $reference = [Security.Principal.NTAccount]::new($court)
        if ($reference.Translate([Security.Principal.SecurityIdentifier]).Value -ne $sid) { $court = $null }
    } catch { $court = $null }
    $startup = [Environment]::GetFolderPath('Startup')
    if (-not $startup) { throw 'Dossier Démarrage introuvable pour cet utilisateur.' }
    return [pscustomobject]@{
        Nom = "StudioMaison-Alexa-$sid"
        Sid = $sid
        Compte = $compte
        CompteCourt = $court
        Marque = "StudioMaison-Alexa v1 | $sid | $racine"
        Racine = $racine
        PythonIntegre = $pythonIntegre
        Arguments = '-B "' + $scriptPC + '" --automatique'
        Raccourci = Join-Path $startup 'StudioMaison-Alexa.lnk'
        Temoin = Join-Path $env:LOCALAPPDATA 'StudioMaison\Alexa\pc\demarrage-tache.txt'
    }
}

function Find-AlexaPythonw {
    param([string]$Racine = (Split-Path -Parent $PSScriptRoot))
    # Une tâche de session ne dépend pas du PATH, du répertoire courant ni d'un venv actif.
    if (-not (Test-Path -LiteralPath (Join-Path $Racine 'pilote\alexa_pc.py') -PathType Leaf)) {
        throw 'Fichier pilote\alexa_pc.py absent. Vérifiez le dossier du projet.'
    }
    $runtime = Join-Path $Racine 'runtime\python'
    if (Test-Path -LiteralPath $runtime -PathType Container) {
        $embarque = Join-Path $runtime 'pythonw.exe'
        if (-not (Test-Path -LiteralPath $embarque -PathType Leaf) -or
            -not (Test-Path -LiteralPath (Join-Path $runtime 'python.exe') -PathType Leaf)) {
            throw 'Python intégré incomplet. Réinstallez Studio Maison.'
        }
        return $embarque
    }
    $python = & py.exe -3 -I -B -c "import json,sys; assert sys.version_info >= (3,11); print(json.dumps(sys.executable))" 2>$null
    if ($LASTEXITCODE -ne 0 -or -not $python) { throw 'Python 3.11 ou plus récent est requis.' }
    $chemin = Join-Path (Split-Path -Parent ($python | ConvertFrom-Json)) 'pythonw.exe'
    if (-not (Test-Path -LiteralPath $chemin -PathType Leaf)) { throw 'pythonw.exe introuvable.' }
    return (Get-Item -LiteralPath $chemin).FullName
}

function Get-AlexaPlanificateur {
    try {
        $service = New-Object -ComObject 'Schedule.Service'
        $service.Connect()
        return [pscustomobject]@{ Service=$service; Dossier=$service.GetFolder('\') }
    } catch { return $null }
}

function Get-AlexaTemoin {
    param($Config)
    if (-not (Test-Path -LiteralPath $Config.Temoin)) { return $false }
    if ([IO.File]::ReadAllText($Config.Temoin) -ne $Config.Marque) {
        throw 'Inscription enregistrée depuis une autre copie. Utilisez son lanceur de désactivation.'
    }
    return $true
}

function Set-AlexaTemoin {
    param($Config, [bool]$Actif)
    # Ne pas ajouter un raccourci si une tâche installée devient temporairement invisible.
    $present = Get-AlexaTemoin $Config
    if ($Actif -and -not $present) {
        $null = [IO.Directory]::CreateDirectory((Split-Path -Parent $Config.Temoin))
        $flux = [IO.File]::Open($Config.Temoin, 'CreateNew', 'Write', 'None')
        try {
            $donnees = [Text.Encoding]::UTF8.GetBytes($Config.Marque)
            $flux.Write($donnees, 0, $donnees.Length)
        } finally { $flux.Dispose() }
    } elseif (-not $Actif -and $present) {
        Remove-Item -LiteralPath $Config.Temoin
    }
}

function Get-AlexaTache {
    param($Plan, $Config)
    if (-not $Plan) { return }
    try { return $Plan.Dossier.GetTask($Config.Nom) }
    catch {
        # Une tâche inaccessible n'est pas considérée comme absente.
        if ($_.Exception.GetBaseException().HResult -ne -2147024894) {
            throw 'Impossible de vérifier la tâche existante. Aucune inscription modifiée.'
        }
    }
}

function Get-AlexaRaccourci {
    param($Config)
    if (Test-Path -LiteralPath $Config.Raccourci) {
        $fichier = Get-Item -LiteralPath $Config.Raccourci -Force
        if ($fichier.PSIsContainer -or ($fichier.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw 'Le chemin du raccourci est occupé. Aucune inscription modifiée.'
        }
        return (New-Object -ComObject WScript.Shell).CreateShortcut($Config.Raccourci)
    }
}

function Assert-AlexaProprietaire {
    param($Config, $Tache, $Lien)
    if ($Tache) {
        $definition = $Tache.Definition
        if ($definition.Actions.Count -ne 1 -or $definition.Triggers.Count -ne 1) {
            throw 'Tâche modifiée. Aucun changement.'
        }
        $action = $definition.Actions.Item(1)
        $declencheur = $definition.Triggers.Item(1)
        $identites = @($Config.Sid, $Config.Compte, $Config.CompteCourt) | Where-Object { $_ }
        if ($definition.RegistrationInfo.Description -ne $Config.Marque -or
            $definition.Principal.UserId -notin $identites -or $definition.Principal.LogonType -ne 3 -or
            $definition.Principal.RunLevel -ne 0 -or $declencheur.Type -ne 9 -or
            $declencheur.UserId -notin $identites -or $action.Type -ne 0 -or
            -not [IO.Path]::IsPathRooted($action.Path) -or
            ($Config.PythonIntegre -and $action.Path -ne $Config.PythonIntegre) -or
            [IO.Path]::GetFileName($action.Path) -ne 'pythonw.exe' -or
            $action.WorkingDirectory -ne $Config.Racine -or $action.Arguments -ne $Config.Arguments) {
            throw 'La tâche appartient à une autre copie ou a été modifiée. Aucun changement.'
        }
    }
    if ($Lien -and ($Lien.Description -ne $Config.Marque -or
         -not [IO.Path]::IsPathRooted($Lien.TargetPath) -or
         ($Config.PythonIntegre -and $Lien.TargetPath -ne $Config.PythonIntegre) -or
         [IO.Path]::GetFileName($Lien.TargetPath) -ne 'pythonw.exe' -or
         $Lien.WorkingDirectory -ne $Config.Racine -or $Lien.Arguments -ne $Config.Arguments)) {
        throw 'Ce raccourci appartient à une autre copie ou a été modifié. Aucun changement.'
    }
}

function Get-AlexaEtatBureau {
    # Lire l'inscription elle-même avant son témoin, qui appartient parfois à une autre copie.
    try {
        $config = Get-AlexaDemarrage
        $plan = Get-AlexaPlanificateur
        $tache = Get-AlexaTache $plan $config
        $lien = Get-AlexaRaccourci $config
        if ($tache -and $lien) { throw 'Conflit de démarrage.' }
        if (-not ($tache -or $lien)) {
            if (-not $plan -or (Get-AlexaTemoin $config)) { throw 'État non confirmé.' }
            return [pscustomobject]@{ ok=$true; demarrage=$false; sourceDemarrage='aucun'
                message='Démarrage automatique désactivé.' }
        }
        $racine = if ($tache) { $tache.Definition.Actions.Item(1).WorkingDirectory } else { $lien.WorkingDirectory }
        if (-not [IO.Path]::IsPathRooted($racine)) { throw 'Emplacement non confirmé.' }
        $autre = $racine -ne $config.Racine
        if ($autre) {
            $config = $config.PSObject.Copy()
            $config.Racine = $racine
            # Ne pas accéder au système de fichiers de l’autre copie.
            $config.PythonIntegre = $null
            $config.Marque = "StudioMaison-Alexa v1 | $($config.Sid) | $racine"
            $config.Arguments = '-B "' + $racine.TrimEnd('\') + '\pilote\alexa_pc.py" --automatique'
        } else {
            $null = Get-AlexaTemoin $config
        }
        Assert-AlexaProprietaire $config $tache $lien
        $actif = -not $tache -or ($tache.Enabled -and $tache.Definition.Triggers.Item(1).Enabled)
        $source = if ($autre) { 'autre' } elseif ($tache) { 'tache' } else { 'raccourci' }
        $message = if ($actif) { 'Démarrage automatique activé.' } else { 'Démarrage automatique désactivé.' }
        if ($autre) { $message += ' Une autre copie de Studio Maison gère cette inscription.' }
        return [pscustomobject]@{ ok=$true; demarrage=$actif; sourceDemarrage=$source; message=$message }
    } catch {
        return [pscustomobject]@{ ok=$false; demarrage=$false; sourceDemarrage='inconnu'
            message='Démarrage non vérifiable. Contrôlez les inscriptions existantes dans Windows.' }
    }
}

function Register-AlexaTache {
    param($Plan, $Config, $Pythonw)
    $def = $Plan.Service.NewTask(0)
    $def.RegistrationInfo.Description = $Config.Marque
    $def.Principal.UserId = $Config.Sid
    $def.Principal.LogonType = 3  # TASK_LOGON_INTERACTIVE_TOKEN
    $def.Principal.RunLevel = 0  # TASK_RUNLEVEL_LUA
    $def.Settings.StartWhenAvailable = $true
    $def.Settings.DisallowStartIfOnBatteries = $false
    $def.Settings.StopIfGoingOnBatteries = $false
    $def.Settings.ExecutionTimeLimit = 'PT0S'
    $def.Settings.MultipleInstances = 2  # TASK_INSTANCES_IGNORE_NEW
    $def.Settings.RestartInterval = 'PT1M'
    $def.Settings.RestartCount = 5
    $trigger = $def.Triggers.Create(9)  # TASK_TRIGGER_LOGON
    $trigger.UserId = $Config.Sid
    $action = $def.Actions.Create(0)  # TASK_ACTION_EXEC
    $action.Path = $Pythonw
    $action.WorkingDirectory = $Config.Racine
    $action.Arguments = $Config.Arguments
    # TASK_CREATE uniquement, même si une autre inscription intervient entre les deux contrôles.
    $null = $Plan.Dossier.RegisterTaskDefinition($Config.Nom, $def, 2, $Config.Sid, $null, 3, $null)
}

function New-AlexaRaccourci {
    param($Config, $Pythonw)
    $provisoire = $Config.Raccourci + '.' + [guid]::NewGuid().ToString('N') + '.lnk'
    try {
        $lien = (New-Object -ComObject WScript.Shell).CreateShortcut($provisoire)
        $lien.TargetPath = $Pythonw
        $lien.WorkingDirectory = $Config.Racine
        $lien.Arguments = $Config.Arguments
        $lien.Description = $Config.Marque
        $lien.Save()
        [IO.File]::Move($provisoire, $Config.Raccourci)
    } finally {
        if (Test-Path -LiteralPath $provisoire) { Remove-Item -LiteralPath $provisoire }
    }
}

function Set-AlexaDemarrage {
    param([ValidateSet('Activer','Desactiver','Etat')][string]$Mode)
    $config = Get-AlexaDemarrage
    $plan = Get-AlexaPlanificateur
    $temoin = Get-AlexaTemoin $config
    if (-not $plan -and $temoin) {
        throw 'Tâche déjà inscrite, planificateur indisponible. Aucun raccourci ajouté.'
    }
    $tache = Get-AlexaTache $plan $config
    $lien = Get-AlexaRaccourci $config
    Assert-AlexaProprietaire $config $tache $lien
    if ($Mode -eq 'Desactiver') {
        if ($tache) { $plan.Dossier.DeleteTask($config.Nom, 0) }
        if ($lien) { Remove-Item -LiteralPath $config.Raccourci }
        Set-AlexaTemoin $config $false
        return 'Démarrage automatique désactivé. La session en cours reste inchangée.'
    }
    if ($tache -and $lien) { throw 'Deux inscriptions détectées. Désactivez puis réactivez le démarrage.' }
    if ($Mode -eq 'Activer') {
        $pythonw = Find-AlexaPythonw
        if (-not ($tache -or $lien)) {
            if ($plan) {
                try { Register-AlexaTache $plan $config $pythonw }
                catch {
                    if ($_.Exception.GetBaseException().HResult -ne -2147024891) { throw }
                }
                $tache = Get-AlexaTache $plan $config
            }
            if (-not $tache) {
                New-AlexaRaccourci $config $pythonw
                $lien = Get-AlexaRaccourci $config
                if (-not $lien) { throw 'Création du raccourci non confirmée.' }
            }
            Assert-AlexaProprietaire $config $tache $lien
        }
        if (($tache -and (-not $tache.Enabled -or -not $tache.Definition.Triggers.Item(1).Enabled -or
                          $tache.Definition.Actions.Item(1).Path -ne $pythonw)) -or
              ($lien -and $lien.TargetPath -ne $pythonw)) {
            throw 'Entrée désactivée ou interpréteur différent. Désactivez puis réactivez le démarrage.'
        }
        Set-AlexaTemoin $config ([bool]$tache)
    }
    if ($tache) {
        if (-not $tache.Enabled -or -not $tache.Definition.Triggers.Item(1).Enabled) { return 'Tâche présente mais désactivée.' }
        return "Démarrage actif par tâche planifiée pour cet utilisateur."
    }
    if ($lien) { return 'Démarrage actif par raccourci utilisateur StudioMaison-Alexa.lnk.' }
    if (-not $plan) { return 'Planificateur indisponible. Aucun raccourci utilisateur.' }
    return 'Démarrage automatique désactivé.'
}

if ($MyInvocation.InvocationName -ne '.') {
    try {
        Set-AlexaDemarrage $PSCmdlet.ParameterSetName
        if ($PSCmdlet.ParameterSetName -eq 'Etat') {
            $bilan = Join-Path $env:LOCALAPPDATA 'StudioMaison\Alexa\pc\automatique.json'
            if (Test-Path -LiteralPath $bilan -PathType Leaf) {
                $mesure = Get-Content -LiteralPath $bilan -Raw -Encoding UTF8 | ConvertFrom-Json
                $date = [DateTimeOffset]::Parse($mesure.maj)
                Write-Host ("Dernier contrôle le {0:dd/MM/yyyy à HH:mm:ss}." -f $date)
                if (([DateTimeOffset]::Now - $date).TotalMinutes -gt 3 -and $mesure.etat -ne 'arrêté') {
                    Write-Host 'État ancien. Vérifiez le relais ou la connexion réseau.'
                } else {
                    Write-Host ("Relais {0}." -f $mesure.etat)
                }
                if (-not $mesure.entretien_acces) {
                    Write-Host 'Vérifiez les autorisations du lecteur dans Music Assistant.'
                }
            } else {
                Write-Host 'Aucun démarrage automatique enregistré pour le moment.'
            }
        }
    }
    catch {
        $ligne = ($_.Exception.Message -split '[\r\n]')[0]
        [Console]::Error.WriteLine(('Démarrage Alexa. ' + $ligne.Substring(0, [Math]::Min(220, $ligne.Length))))
        exit 1
    }
}
