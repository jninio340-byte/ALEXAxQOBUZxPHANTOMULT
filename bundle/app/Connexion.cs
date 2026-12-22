using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private Etat bilan;
        private DateTime dateBilan;

        private UIElement Tunnel(){
            var mode=T("",17,Encre,650);
            var detail=T("",14,Gris);
            var hote=Champ("Nom d’hôte public du tunnel",etat.Lire("hote"),253);
            var secret=new PasswordBox{
                MaxLength=8192,MinHeight=42,Padding=M(10,8,10,8),FontSize=15,
                VerticalContentAlignment=VerticalAlignment.Center,BorderThickness=new Thickness(0),
                Background=System.Windows.Media.Brushes.Transparent
            };
            AutomationProperties.SetName(secret,"Jeton du tunnel Cloudflare");
            var cadre=Boite(secret,"White",8,0);
            cadre.ClipToBounds=true;
            cadre.BorderBrush=B("#BACBC5");
            secret.IsKeyboardFocusWithinChanged+=(s,e)=>{
                cadre.BorderBrush=B(secret.IsKeyboardFocusWithin?Vert:"#BACBC5");
                cadre.BorderThickness=new Thickness(secret.IsKeyboardFocusWithin?2:1);
            };
            secret.Unloaded+=(s,e)=>secret.Clear();
            var conseil=T("",13,Gris);
            var avertissement=T("",14,"#874416",500);
            var associer=Lien("Associer le serveur",()=>Etape(4),"arrow");
            var restaurer=Lien("Restaurer dans Réglages",()=>Aller(3),"settings");
            var enregistrer=Bouton("Enregistrer l’adresse fixe",()=>ModifierTunnel(true,hote,secret),true,"check");
            var retirer=Bouton("Revenir au tunnel temporaire",()=>ModifierTunnel(false,hote,secret));
            var relais=PiloterRelais();
            actualiserVue+=()=>{
                bool profil=etat.Oui("profil"),actif=etat.Oui("relais"),fixe=etat.Oui("fixe");
                bool restauration=etat.Oui("restauration");
                mode.Text=!profil?"Foyer à associer":fixe?"Adresse fixe configurée":"Adresse temporaire";
                detail.Text=!profil?"Terminez l’association dans Installation → Audio.":
                    fixe?etat.Lire("hote")+"  ·  Le relais réutilise cette adresse à chaque connexion.":
                    "Sans domaine, gardez le tunnel automatique. Une nouvelle adresse peut demander quelques minutes à Amazon.";
                conseil.Text=fixe?"Pour renouveler le jeton, collez sa nouvelle valeur. À adresse identique, laissez le champ vide pour conserver le jeton actuel.":
                    "Le jeton est protégé dans votre profil Windows. Ne le partagez pas.";
                avertissement.Text=actif?"Arrêtez le relais ci-dessus pour modifier le tunnel.":!profil?"Associez d’abord le serveur pour enregistrer l’adresse.":"";
                avertissement.Visibility=actif||!profil?Visibility.Visible:Visibility.Collapsed;
                associer.Visibility=profil?Visibility.Collapsed:Visibility.Visible;
                restaurer.Visibility=restauration?Visibility.Visible:Visibility.Collapsed;
                retirer.Visibility=fixe?Visibility.Visible:Visibility.Collapsed;
                hote.IsEnabled=secret.IsEnabled=enregistrer.IsEnabled=retirer.IsEnabled=profil&&!actif;
                if(!secret.IsEnabled)secret.Clear();
            };
            var origine=Champ("URL du service local","http://127.0.0.1:17831");
            origine.IsReadOnly=true;
            origine.GotKeyboardFocus+=(s,e)=>origine.SelectAll();
            return P(
                Boite(P(Duo(P(mode,Trou(0,4),detail),P(associer,restaurer)),Filet(),relais)),Trou(0,16),
                Boite(P(
                    Duo(T("1. Préparer Cloudflare",18,Encre,650),Lien("Ouvrir Cloudflare",()=>Ouvrir("https://dash.cloudflare.com/"))),
                    Trou(0,6),T("Utilisez un domaine géré par Cloudflare. Dans Networking → Tunnels, créez un tunnel dédié à ce foyer. Studio Maison inclut déjà le connecteur.",14,Gris),
                    Trou(0,10),T("Dans Routes → Add route → Published application, choisissez un sous-domaine libre. Laissez le chemin vide et indiquez cette URL de service.",14,Gris),
                    Trou(0,8),origine,Trou(0,9),
                    T("Si Cloudflare attend le connecteur, enregistrez d’abord le nom prévu et le jeton ci-dessous. Démarrez le relais puis terminez la route.",13,Gris),
                    Trou(0,10),
                    Aide("Seul le relais Alexa doit être publié. Ne dirigez jamais cette route vers Home Assistant ou Music Assistant.",true),
                    Trou(0,7),Commandes(Lien("Guide Cloudflare",()=>Ouvrir("https://developers.cloudflare.com/tunnel/get-started/"),"book"),
                        Lien("Où trouver le jeton ?",()=>Ouvrir("https://developers.cloudflare.com/tunnel/reference/tunnel-tokens/"),"book")))),
                Trou(0,16),Boite(P(
                    T("2. Enregistrer le tunnel",18,Encre,650),Trou(0,7),
                    T("Renseignez le nom public sans https:// ni chemin. Dans Overview → Tunnel token, copiez uniquement le jeton de ce tunnel.",14,Gris),
                    Trou(0,14),Etiquette("Nom d’hôte public  ·  ex. alexa.exemple.fr",hote),
                    Trou(0,12),Etiquette("Jeton du tunnel",cadre),Trou(0,6),conseil,Trou(0,11),avertissement,
                    Trou(0,9),Commandes(enregistrer,retirer),Filet(),
                    Duo(T("Après enregistrement, démarrez le relais et vérifiez la connexion dans la dernière étape de l’installation.",14,Gris),
                        Bouton("Démarrage et test",()=>Etape(5),false,"arrow")))));
        }

        private void ModifierTunnel(bool fixe,TextBox hote,PasswordBox secret){
            if(occupe||!etat.Oui("profil")||etat.Oui("relais"))return;
            string nom=fixe?hote.Text.Trim().ToLowerInvariant():"";
            if(fixe&&(Uri.CheckHostName(nom)!=UriHostNameType.Dns||!nom.Contains(".")||nom.EndsWith("."))){
                Afficher("Indiquez le nom d’hôte public seul, par exemple alexa.exemple.fr.",true);
                hote.Focus();return;
            }
            if(fixe&&(!etat.Oui("fixe")||!nom.Equals(etat.Lire("hote"),StringComparison.OrdinalIgnoreCase))){
                using(var valeur=secret.SecurePassword){
                    if(valeur.Length==0){Afficher("Collez le jeton du tunnel correspondant à cette adresse.",true);secret.Focus();return;}
                }
            }
            if(!Confirmer(fixe?
                "Utiliser ce tunnel à la prochaine connexion Alexa ? Les demandes signées d’Amazon transiteront par Cloudflare jusqu’au relais de ce PC.":
                "Retirer l’adresse et le jeton de ce PC et revenir au tunnel temporaire ? Le tunnel et les enregistrements DNS du compte Cloudflare seront conservés."))return;
            // Le secret est transmis par l’entrée standard du pont local puis effacé du formulaire.
            _=ActionLocale("Enregistrement du tunnel…",()=>{
                try{return service.Appel("tunnel",new {fixe,hote=nom,jeton=fixe?secret.Password.Trim():""},120);}
                finally{secret.Clear();}
            },r=>{
                if(!r.Oui("ok"))return;
                etat["fixe"]=r.Oui("fixe");
                etat["hote"]=hote.Text=r.Lire("hote");
                bilan=null;
                actualiserVue();
            });
        }

        private async Task<Etat> VerifierInstallation(){
            var windows=service.Windows("Demarrage");
            var reponse=await service.Appel("bilan",null,90);
            lancement=await windows;
            bool autre=lancement.Lire("sourceDemarrage")=="autre";
            bool actif=lancement.Oui("ok")&&lancement.Oui("demarrage")&&!autre;
            var controles=reponse.Liste("controles").ToList();
            controles.Add(new Etat{{"nom","Démarrage Windows"},{"ok",actif},{"message",
                !lancement.Oui("ok")?"Impossible de lire la configuration de démarrage.":
                autre?"Le démarrage est géré par une autre copie de Studio Maison.":
                actif?"Activé à l’ouverture de votre session.":"Activez le démarrage automatique dans Réglages."}});
            reponse["controles"]=controles;
            if(reponse.Oui("pret")&&!actif)reponse["message"]="Vérifiez le démarrage automatique de cette installation.";
            reponse["pret"]=reponse.Oui("ok")&&reponse.Oui("pret")&&actif;
            return reponse;
        }

        private void LancerBilan(){
            if(occupe)return;
            _=ActionLocale("Vérification du foyer sans lancer de musique…",VerifierInstallation,r=>{
                bilan=r;dateBilan=DateTime.Now;actualiserVue();
                if(!r.Oui("pret"))Afficher(r.Lire("message"),true);
            },false);
        }

        private UIElement Bilan(){
            var titreBilan=T("Test de fin d’installation",18,Encre,650);
            var resume=T("Vérifiez les connexions, les lecteurs et le démarrage sans lancer de musique.",14,Gris);
            var lignes=P();
            Etat dernier=null;
            actualiserVue+=()=>{
                if(dernier==bilan)return;
                dernier=bilan;
                lignes.Children.Clear();
                if(bilan==null){
                    resume.Text="Configuration modifiée. Relancez le test du foyer.";
                    resume.Foreground=B(Gris);
                    return;
                }
                bool pret=bilan.Oui("pret");
                resume.Text=(pret?"Vérifications réussies":"Points à vérifier")+"  ·  "+dateBilan.ToString("HH:mm:ss");
                resume.Foreground=B(pret?Vert:"#874416");
                foreach(var controle in bilan.Liste("controles").OfType<IDictionary<string,object>>()){
                    var c=new Etat(controle);
                    bool ok=c.Oui("ok");
                    var ligne=Colonnes(28,11,-1);
                    Placer(ligne,ok?Badge("check",28):Badge("info",28,"#FFF0E1","#874416"));
                    Placer(ligne,P(T(c.Lire("nom"),14,Encre,600),Trou(0,2),T(c.Lire("message"),13,ok?Gris:"#874416")),2);
                    ligne.Margin=M(0,12);
                    lignes.Children.Add(ligne);
                }
                if(!bilan.Oui("ok"))lignes.Children.Add(Aide(bilan.Lire("message"),true));
            };
            return Boite(P(Duo(P(titreBilan,Trou(0,5),resume),Bouton("Tester le foyer",LancerBilan,true,"pulse")),
                lignes,Trou(0,14),Aide("Le test est silencieux. Pour confirmer le son, lancez un titre Qobuz à faible volume dans chaque pièce configurée.")));
        }
    }
}
