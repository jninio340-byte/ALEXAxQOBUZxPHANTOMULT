using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Net;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;

namespace StudioMaison
{
    internal sealed class Etat : Dictionary<string, object>
    {
        public Etat() : base(StringComparer.OrdinalIgnoreCase) {}
        public Etat(IDictionary<string, object> data) : base(data, StringComparer.OrdinalIgnoreCase) {}
        public string Lire(string key) { object v; return TryGetValue(key, out v) && v != null ? Convert.ToString(v,CultureInfo.InvariantCulture) : ""; }
        public bool Oui(string key) { return Lire(key).Equals("true", StringComparison.OrdinalIgnoreCase); }
        public double Nombre(string key, double def = 0) { double n; return double.TryParse(Lire(key),NumberStyles.Float,CultureInfo.InvariantCulture,out n) ? n : def; }
        public IEnumerable<object> Liste(string key) {
            object v;
            if (TryGetValue(key, out v) && v is IEnumerable && !(v is string)) foreach (object item in (IEnumerable)v) yield return item;
        }
        public static Etat Echec(string msg) { return new Etat {{"ok",false},{"message",msg}}; }
        public static Etat Parser(string texte) {
            return new Etat(new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(texte));
        }
    }

    internal class Services
    {
        internal readonly string Racine;
        private static readonly UTF8Encoding Utf8 = new UTF8Encoding(false);
        private readonly string preferences = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"StudioMaison","bureau.json");
        internal Services(string racine) { Racine = racine; }
        internal string Chemin(string relatif) { return Path.Combine(Racine,relatif); }
        internal virtual string Nom() {
            try { string n = Etat.Parser(File.ReadAllText(preferences, Utf8)).Lire("nom"); if (n.Length>0 && n.Length<=48) return n; } catch {}
            return "Maison";
        }
        internal virtual void Nom(string nom) {
            Directory.CreateDirectory(Path.GetDirectoryName(preferences));
            var temp = preferences+"."+Guid.NewGuid().ToString("N")+".part";
            File.WriteAllText(temp, new JavaScriptSerializer().Serialize(new {nom}), Utf8);
            if (File.Exists(preferences)) File.Replace(temp, preferences, null);
            else File.Move(temp,preferences);
        }

        internal static bool Adresse(string valeur) {
            IPAddress ip;
            if (!IPAddress.TryParse(valeur, out ip) || ip.ToString()!=valeur) return false;
            var octets=ip.GetAddressBytes();
            return octets.Length==4 && (octets[0]==10 || (octets[0]==172 && octets[1]>=16 && octets[1]<=31) || (octets[0]==192 && octets[1]==168));
        }
        internal static string Q(string arg) { return "\""+arg+"\""; }
        private ProcessStartInfo Commande(string exe, string args, bool masquee=true) {
            var info = new ProcessStartInfo(exe,args) {
                WorkingDirectory=Racine, UseShellExecute=false, CreateNoWindow=masquee,
                RedirectStandardOutput=masquee, RedirectStandardError=masquee, RedirectStandardInput=masquee
            };
            info.EnvironmentVariables["PATH"] = Chemin(@"runtime\node")+";"+Environment.GetEnvironmentVariable("PATH");
            if(masquee){info.StandardOutputEncoding=Utf8;info.StandardErrorEncoding=Utf8;}
            return info;
        }
        internal virtual Task<Etat> Appel(string action, object data=null, int attente=20, bool alexa=false) {
            var js = new JavaScriptSerializer();
            var obj = data==null ? new Dictionary<string,object>() : js.Deserialize<Dictionary<string,object>>(js.Serialize(data));
            obj["action"]=action;
            var args="-B -X utf8 "+Q(Chemin(alexa ? @"pilote\assistant_alexa.py" : @"pilote\bureau.py"));
            return Executer(Commande(Chemin(@"runtime\python\python.exe"),args),js.Serialize(obj),attente);
        }
        internal virtual Task<Etat> Windows(string action, int carte=0) {
            var ps=Path.Combine(Environment.SystemDirectory,@"WindowsPowerShell\v1.0\powershell.exe");
            var args="-NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File "+Q(Chemin(@"windows\Preparer-Foyer.ps1"))+" -Action "+action;
            if(carte>0) args+=" -Carte "+carte.ToString(CultureInfo.InvariantCulture);
            return Executer(Commande(ps,args),null,action=="Installer" ? 4200 : 80);
        }
        private static Task<Etat> Executer(ProcessStartInfo info,string argument,int secondes) {
            return Task.Run(async delegate {
                try {
                    using(var p = Process.Start(info)) {
                        var output = p.StandardOutput.ReadToEndAsync();
                        var error = p.StandardError.ReadToEndAsync();
                        if(argument!=null) {
                            byte[] ligne=Utf8.GetBytes(argument+"\n");
                            p.StandardInput.BaseStream.Write(ligne,0,ligne.Length);
                        }
                        p.StandardInput.Close();
                        if(!p.WaitForExit(secondes*1000)) {
                            try { p.Kill(); } catch {}
                            return Etat.Echec("Le délai est dépassé. Vérifiez l’état avant de réessayer.");
                        }
                        string texte=(await output).Trim().TrimStart('\uFEFF');
                        await error;
                        if(texte.Length>0) {
                            var r=Etat.Parser(texte);
                            if(r.ContainsKey("ok")) return r;
                        }
                    }
                } catch (Exception) {}
                return Etat.Echec("L’outil local n’a pas répondu. Vérifiez l’installation dans Diagnostic.");
            });
        }
        internal virtual Process ConnexionAmazon() {
            var cli=Chemin(@"runtime\alexa\outils\node_modules\ask-cli\dist\bin\ask.js");
            return Process.Start(Commande(Chemin(@"runtime\node\node.exe"), Q(cli)+" configure -p studio-maison", false));
        }
        internal virtual void Ouvrir(string cible) {
            Process.Start(new ProcessStartInfo(cible) {UseShellExecute=true,WorkingDirectory=Racine});
        }
    }
}
