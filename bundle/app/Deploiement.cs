using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;

namespace StudioMaison
{
    // L'application est remplaçable. Les accès et les données du foyer restent dans un autre dossier.
    internal static class Deploiement
    {
        const string Exe = "StudioMaison.exe";
        const string Manifeste = "manifest.sha256";
        const string Marqueur = ".studio-maison.install";
        const string Signature = "StudioMaison/1";
        const int TailleManifeste = 16 * 1024 * 1024;
        static readonly string[] Requis = {
            "pilote/bureau.py", "pilote/assistant_alexa.py", "pilote/alexa_pc.py",
            "pilote/pieces_pc.py", "pilote/tunnel_pc.py",
            "pilote/zones_ha.py", "pilote/modele_pieces.py", "pilote/groupes_pc.py",
            "pilote/commandes_pc.py", "pilote/lexique_pc.py", "pilote/memoire_pc.py",
            "pilote/options_pc.py", "pilote/testeur_vocal.py", "pilote/transfert_pc.py",
            "pilote/dialogue_pc.py", "pilote/interruption_pc.py", "pilote/raccourcis_pc.py",
            "pilote/preuve_alexa.py", "pilote/installation_alexa.py", "pilote/foyer_prive.py",
            "pilote/smart_home.py", "pilote/scripts_ha.py", "pilote/ecoute_ha.py", "pilote/evenements_ha.js",
            "pilote/relais_pc.js", "pilote/fr-FR.json", "pilote/acces_pc.py", "pilote/connexion_pc.py",
            "pilote/console_pc.py", "pilote/controle_pc.py", "pilote/processus_pc.py", "pilote/sendspin_pc.py",
            "pilote/surveillance_pc.py", "pilote/lambda_function.py", "windows/Preparer-Foyer.ps1",
            "windows/Demarrage-Alexa.ps1", "windows/Studio-Maison.ps1", "windows/Reprendre-Studio.ps1",
            "runtime/python/python.exe", "runtime/python/pythonw.exe", "runtime/python/python314.dll",
            "runtime/python/python314.zip", "runtime/python/python314._pth", "runtime/node/node.exe",
            "runtime/alexa/pc/cloudflared.exe", "runtime/alexa/pc/node_modules/ask-sdk-express-adapter/package.json",
            "runtime/alexa/outils/node_modules/ask-cli/dist/bin/ask.js", "runtime/alexa/sendspin/sendspin-cli.exe"
        };
        static readonly Regex Reserve = new Regex(@"^(CON|PRN|AUX|NUL|CONIN\$|CONOUT\$|COM[1-9¹²³]|LPT[1-9¹²³])(\.|$)",
                                                   RegexOptions.IgnoreCase | RegexOptions.CultureInvariant);
        static readonly char[] Invalides = Path.GetInvalidFileNameChars();
        static readonly UTF8Encoding Utf8 = new UTF8Encoding(false, true);
        static readonly Assembly Programme = typeof(Deploiement).Assembly;
        // Tant que l'interface tourne, un autre installateur ne peut pas déplacer ses fichiers.
        static FileStream garde;

        public static string Installer(Action<string, int> informer, bool raccourci)
        {
            string local = Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData);
            if (string.IsNullOrEmpty(local)) throw new IOException("Profil Windows indisponible.");
            return InstallerDans(Path.Combine(local, "Programs", "StudioMaison"), informer, raccourci);
        }

        internal static string InstallerPourTest(string dossier, Action<string, int> informer)
        {
            string racine = Path.GetFullPath(dossier);
            if (!Path.GetFileName(racine).StartsWith("StudioMaison-test-", StringComparison.OrdinalIgnoreCase) ||
                !string.Equals(Path.GetDirectoryName(racine), Path.GetFullPath(Path.GetTempPath()).TrimEnd('\\'),
                               StringComparison.OrdinalIgnoreCase))
                throw new IOException("Ce test doit rester dans un sous-dossier temporaire réservé.");
            return InstallerDans(racine, informer, false);
        }

        static string InstallerDans(string dossier, Action<string, int> informer, bool raccourci)
        {
            AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling", false);
            AppContext.SetSwitch("Switch.System.IO.BlockLongPaths", false);
            string cible = Path.GetFullPath(dossier);
            string parent = Path.GetDirectoryName(cible);
            string identite = Programme.ManifestModule.ModuleVersionId.ToString("N");
            string source = Programme.Location;
            using (var mutex = new Mutex(false, @"Local\StudioMaison.Deploiement"))
            {
                bool verrou;
                try { verrou = mutex.WaitOne(TimeSpan.FromMinutes(3)); }
                catch (AbandonedMutexException) { verrou = true; }
                if (!verrou) throw new IOException("Une installation de Studio Maison est déjà en cours.");
                try
                {
                    informer?.Invoke("Vérification de Studio Maison", 2);
                    VerifierDossiers(cible);
                    Directory.CreateDirectory(parent);
                    if (!DejaInstalle(cible, identite, source))
                    {
                        if (source.StartsWith(cible + "\\", StringComparison.OrdinalIgnoreCase))
                            throw new IOException("Relancez le fichier d’installation d’origine depuis un autre dossier.");
                        Deployer(cible, identite, source, informer);
                    }
                    if (garde == null)
                        garde = File.Open(Path.Combine(cible, Marqueur), FileMode.Open, FileAccess.Read, FileShare.Read);
                    if (raccourci) CreerRaccourci(cible);
                    informer?.Invoke("Studio Maison est prêt", 100);
                    return cible;
                }
                finally { mutex.ReleaseMutex(); }
            }
        }

        static void VerifierDossiers(string dossier)
        {
            for (var dir = new DirectoryInfo(dossier); dir != null; dir = dir.Parent)
            {
                FileAttributes attributs;
                try { attributs = File.GetAttributes(dir.FullName); }
                catch (DirectoryNotFoundException) { continue; }
                catch (FileNotFoundException) { continue; }
                if ((attributs & (FileAttributes.Directory | FileAttributes.ReparsePoint)) != FileAttributes.Directory)
                    throw new IOException("Le dossier d’installation contient un lien ou un fichier inattendu.");
            }
        }

        static bool FichierOrdinaire(string chemin)
        {
            return File.Exists(chemin) && (File.GetAttributes(chemin) & FileAttributes.ReparsePoint) == 0;
        }

        static string CheminEtendu(string chemin)
        {
            // Une dépendance npm peut dépasser MAX_PATH même si la racine est courte.
            chemin = chemin.Replace('/', '\\');
            if (chemin.StartsWith(@"\\?\", StringComparison.Ordinal)) return chemin;
            return chemin.StartsWith(@"\\", StringComparison.Ordinal)
                ? @"\\?\UNC\" + chemin.Substring(2) : @"\\?\" + chemin;
        }

        static string Empreinte(Stream flux)
        {
            using (var sha = SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(flux)).Replace("-", "").ToLowerInvariant();
        }

        static string Empreinte(string chemin)
        {
            using (var flux = File.OpenRead(chemin)) return Empreinte(flux);
        }

        static bool DejaInstalle(string cible, string identite, string source)
        {
            if (!Directory.Exists(cible)) return false;
            string marque = Path.Combine(cible, Marqueur);
            string liste = Path.Combine(cible, Manifeste);
            string app = Path.Combine(cible, Exe);
            var conflit = new IOException("Ce dossier ne correspond pas à une installation vérifiable de Studio Maison. "
                                          + "Aucun fichier remplacé. " + cible);
            if (!FichierOrdinaire(marque) || !FichierOrdinaire(liste) || !FichierOrdinaire(app)
                || new FileInfo(marque).Length > 512 || new FileInfo(liste).Length > TailleManifeste)
                throw conflit;
            string[] info = File.ReadAllLines(marque, Utf8);
            Guid ancienne;
            if (info.Length != 4 || info[0] != Signature || !Guid.TryParseExact(info[1], "N", out ancienne)
                || Empreinte(liste) != info[2] || !Regex.IsMatch(info[3], "^[a-f0-9]{64}$")) throw conflit;
            if (info[1] == identite && new FileInfo(app).Length == new FileInfo(source).Length)
            {
                // Ne pas rouvrir l'archive embarquée à chaque démarrage.
                var attendus = new HashSet<string>(Requis, StringComparer.Ordinal);
                foreach (string ligne in File.ReadLines(liste, Utf8))
                {
                    if (ligne.Length < 67) throw conflit;
                    string nom = ligne.Substring(66);
                    if (!attendus.Contains(nom)) continue;
                    string fichier = CheminEtendu(Path.Combine(cible, nom));
                    VerifierDossiers(Path.GetDirectoryName(fichier));
                    if (!FichierOrdinaire(fichier)) break;
                    long taille = new FileInfo(fichier).Length;
                    if (taille == 0 || (taille <= 1024 * 1024 && Empreinte(fichier) != ligne.Substring(0, 64))) break;
                    attendus.Remove(nom);
                }
                if (attendus.Count == 0) return true;
            }
            if (Empreinte(app) != info[3]) throw conflit;
            return false;
        }

        static void VerifierNom(string nom)
        {
            if (string.IsNullOrEmpty(nom) || nom.Length > 1024 || nom.Contains("\\") || nom.IndexOf(':') >= 0)
                throw new InvalidDataException("Chemin de fichier invalide dans le programme.");
            foreach (string segment in nom.Split('/'))
            {
                if (segment.Length == 0 || segment.Length > 255 || segment.EndsWith(".") || segment.EndsWith(" ")
                    || segment.IndexOfAny(Invalides) >= 0 || Reserve.IsMatch(segment))
                    throw new InvalidDataException("Nom de fichier interdit dans le programme.");
            }
        }

        static Dictionary<string, string> LireManifeste(ZipArchive zip, string dossier, byte[] tampon)
        {
            var noms = new HashSet<string>(StringComparer.OrdinalIgnoreCase) { Exe, Marqueur };
            if (zip.Entries.Count > 60000) throw new InvalidDataException("Trop de fichiers dans le programme.");
            long total = 0;
            foreach (var entree in zip.Entries)
            {
                VerifierNom(entree.FullName);
                int type = (entree.ExternalAttributes >> 16) & 0xf000;
                if (type != 0 && type != 0x8000 || (entree.ExternalAttributes & (int)FileAttributes.ReparsePoint) != 0
                    || !noms.Add(entree.FullName) || entree.Length > 512L * 1024 * 1024
                    || (total += entree.Length) > 1536L * 1024 * 1024)
                    throw new InvalidDataException("Archive incompatible. Vérifiez le fichier d’installation.");
            }
            var index = zip.GetEntry(Manifeste);
            if (index == null || index.Length > TailleManifeste)
                throw new InvalidDataException("Liste de vérification absente ou invalide.");
            string chemin = Path.Combine(dossier, Manifeste);
            Extraire(index, chemin, tampon);
            var empreintes = new Dictionary<string, string>(StringComparer.Ordinal);
            foreach (string ligne in File.ReadLines(chemin, Utf8))
            {
                if (ligne.Length < 67 || ligne[64] != ' ' || ligne[65] != ' '
                    || !Regex.IsMatch(ligne.Substring(0, 64), "^[a-f0-9]{64}$"))
                    throw new InvalidDataException("Liste de vérification illisible.");
                string nom = ligne.Substring(66);
                if (nom == Manifeste || zip.GetEntry(nom) == null || empreintes.ContainsKey(nom))
                    throw new InvalidDataException("Contenu et liste de vérification incohérents.");
                empreintes.Add(nom, ligne.Substring(0, 64));
            }
            if (empreintes.Count != zip.Entries.Count - 1)
                throw new InvalidDataException("Un fichier ne possède pas d’empreinte.");
            foreach (string nom in Requis)
                if (!empreintes.ContainsKey(nom) || zip.GetEntry(nom).Length == 0)
                    throw new InvalidDataException("Composant manquant dans le programme : " + nom);
            return empreintes;
        }

        static string Extraire(ZipArchiveEntry entree, string chemin, byte[] tampon)
        {
            using (var entreeZip = entree.Open())
            using (var fichier = new FileStream(chemin, FileMode.CreateNew, FileAccess.ReadWrite, FileShare.None))
            {
                int n;
                while ((n = entreeZip.Read(tampon, 0, tampon.Length)) > 0)
                {
                    if (fichier.Length + n > entree.Length) throw new InvalidDataException("Taille de fichier incorrecte.");
                    fichier.Write(tampon, 0, n);
                }
                if (fichier.Length != entree.Length) throw new InvalidDataException("Fichier tronqué.");
                fichier.Position = 0;
                return Empreinte(fichier);
            }
        }

        static void Deployer(string cible, string identite, string source, Action<string, int> informer)
        {
            string parent = Path.GetDirectoryName(cible);
            string suffixe = Guid.NewGuid().ToString("N");
            string provisoire = Path.Combine(parent, ".sm-" + suffixe);
            string sauvegarde = cible + ".precedent-" + suffixe;
            if (Directory.Exists(provisoire) || File.Exists(provisoire)) throw new IOException("Dossier temporaire occupé.");
            Directory.CreateDirectory(provisoire);
            try
            {
                informer?.Invoke("Vérification des composants", 5);
                using (Stream flux = Programme.GetManifestResourceStream("payload.zip"))
                {
                    if (flux == null) throw new InvalidDataException("Programme d’installation incomplet.");
                    using (var zip = new ZipArchive(flux, ZipArchiveMode.Read, false, Utf8))
                    {
                        var tampon = new byte[65536];
                        var manifeste = LireManifeste(zip, provisoire, tampon);
                        var dossiers = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
                        int nombre = 0, dernier = 0;
                        foreach (var entree in zip.Entries)
                        {
                            if (entree.FullName == Manifeste) continue;
                            string fichier = CheminEtendu(Path.Combine(provisoire, entree.FullName));
                            string dossier = Path.GetDirectoryName(fichier);
                            if (dossiers.Add(dossier))
                            {
                                VerifierDossiers(dossier);
                                Directory.CreateDirectory(dossier);
                            }
                            if (Extraire(entree, fichier, tampon) != manifeste[entree.FullName])
                                throw new InvalidDataException("Empreinte incorrecte : " + entree.FullName);
                            int valeur = 8 + (++nombre * 80 / manifeste.Count);
                            if (valeur != dernier) informer?.Invoke("Installation des composants", valeur);
                            dernier = valeur;
                        }
                    }
                }
                informer?.Invoke("Installation de l’application", 90);
                string app = Path.Combine(provisoire, Exe);
                File.Copy(source, app, false);
                string empreinte = Empreinte(app);
                if (empreinte != Empreinte(source)) throw new InvalidDataException("Copie du programme incomplète.");
                File.WriteAllLines(Path.Combine(provisoire, Marqueur),
                    new[] { Signature, identite, Empreinte(Path.Combine(provisoire, Manifeste)), empreinte }, Utf8);
                informer?.Invoke("Finalisation de l’installation", 98);
                bool miseAJour = Directory.Exists(cible);
                if (miseAJour)
                {
                    VerifierDossiers(cible);
                    VerifierRepos(cible);
                    Directory.Move(cible, sauvegarde);
                }
                try { Directory.Move(provisoire, cible); }
                catch
                {
                    if (miseAJour) Directory.Move(sauvegarde, cible);
                    throw;
                }
            }
            finally
            {
                // Seulement notre dossier de préparation. Une ancienne version n'est jamais effacée.
                if (Directory.Exists(provisoire) && Path.GetDirectoryName(Path.GetFullPath(provisoire)) == parent
                    && Path.GetFileName(provisoire) == ".sm-" + suffixe)
                {
                    try { Nettoyer(CheminEtendu(provisoire)); }
                    catch (IOException) { }
                    catch (UnauthorizedAccessException) { }
                }
            }
        }

        static void Nettoyer(string dossier)
        {
            if ((File.GetAttributes(dossier) & FileAttributes.ReparsePoint) != 0) throw new IOException();
            foreach (string fichier in Directory.EnumerateFiles(dossier))
            {
                if (!FichierOrdinaire(fichier)) throw new IOException();
                File.Delete(fichier);
            }
            foreach (string enfant in Directory.EnumerateDirectories(dossier)) Nettoyer(enfant);
            Directory.Delete(dossier);
        }

        static void VerifierRepos(string cible)
        {
            var occupe = new IOException("Fermez Studio Maison et arrêtez son relais avant la mise à jour.");
            foreach (var processus in Process.GetProcesses())
            {
                using (processus)
                {
                    try
                    {
                        string chemin = processus.MainModule.FileName;
                        if (chemin.StartsWith(cible + "\\", StringComparison.OrdinalIgnoreCase)) throw occupe;
                    }
                    catch (System.ComponentModel.Win32Exception) { }
                    catch (InvalidOperationException) { }
                    catch (NotSupportedException) { }
                }
            }
            try
            {
                using (File.Open(Path.Combine(cible, Marqueur), FileMode.Open, FileAccess.Read, FileShare.None)) { }
            }
            catch (IOException) { throw occupe; }
        }

        static void CreerRaccourci(string cible)
        {
            string menu = Environment.GetFolderPath(Environment.SpecialFolder.Programs);
            if (string.IsNullOrEmpty(menu) || !Directory.Exists(menu)) return;
            string nom = Path.Combine(menu, "Studio Maison.lnk");
            if (Directory.Exists(nom) || File.Exists(nom)) return;
            string temporaire = Path.Combine(menu, "Studio Maison-" + Guid.NewGuid().ToString("N") + ".lnk");
            object shell = null, lien = null;
            try
            {
                Type type = Type.GetTypeFromProgID("WScript.Shell", true);
                shell = Activator.CreateInstance(type);
                lien = type.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { temporaire });
                Type raccourci = lien.GetType();
                raccourci.InvokeMember("TargetPath", BindingFlags.SetProperty, null, lien, new object[] { Path.Combine(cible, Exe) });
                raccourci.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, lien, new object[] { cible });
                raccourci.InvokeMember("Save", BindingFlags.InvokeMethod, null, lien, null);
                File.Move(temporaire, nom);
            }
            catch (COMException) { }
            catch (TargetInvocationException) { }
            catch (IOException) { }
            catch (UnauthorizedAccessException) { }
            finally
            {
                if (lien != null) Marshal.FinalReleaseComObject(lien);
                if (shell != null) Marshal.FinalReleaseComObject(shell);
                try { if (FichierOrdinaire(temporaire)) File.Delete(temporaire); }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
        }
    }
}
