using System;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using static StudioMaison.V;
namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private UIElement PiloterRelais(){
            var phase=Ligne("",13,Gris);
            var b=Bouton("Démarrer le relais",()=>{
                bool actif=etat.Oui("relais");
                if(!Confirmer(etat.Oui("alexa_desactivee")?
                    (actif?"Arrêter le lecteur et l’écoute des scripts du foyer ?":"Démarrer le lecteur et les scripts locaux sans activer la skill Alexa ?"):actif?
                    "Arrêter la connexion Alexa et le lecteur du PC, puis restaurer la destination précédente ? Le démarrage automatique sera conservé.":
                    "Ouvrir le relais pour ce foyer ? Un tunnel HTTPS Cloudflare recevra les demandes signées d’Amazon. La destination de la skill Studio Maison en développement sera mise à jour."))
                    return;
                bilan=null;
                _=ActionLocale(actif?"Arrêt du relais…":"Démarrage de Studio Maison…",()=>service.Appel(actif?"arreter":"demarrer",null,actif?80:30));
            });
            var restaurer=Lien("Restaurer la destination Alexa",()=>{
                if(Confirmer("Replacer le service d’origine de la skill de développement avant de changer de configuration ?"))
                    _=ActionLocale("Restauration de la destination Alexa…",()=>service.Appel("arreter",null,80));
            },"back");
            actualiserVue+=()=>{
                bool actif=etat.Oui("relais");b.IsEnabled=actif||etat.Oui("profil");
                restaurer.Visibility=etat.Oui("restauration")?Visibility.Visible:Visibility.Collapsed;
                b.Content=actif?"Arrêter le relais":"Démarrer le relais";b.Foreground=B(actif?"#993E24":"White");b.Background=B(actif?"#FFF6F0":Vert);
                System.Windows.Automation.AutomationProperties.SetName(b,b.Content.ToString());
                phase.Text=Phase();phase.ToolTip=phase.Text;
            };
            return P(Duo(P(T("Relais Alexa",16,Encre,650),Trou(0,4),phase),b),restaurer);
        }
        private UIElement Demarrage(){
            var et=T("",13,Gris);
            var b=Bouton("Activation",()=>{
                bool on=lancement.Oui("demarrage");
                if(!Confirmer(on?"Désactiver les prochains démarrages de ce programme à l’ouverture de session ? La lecture en cours sera conservée.":"Démarrer le serveur du foyer, le lecteur et le relais Alexa automatiquement à l’ouverture de votre session Windows ?"))return;
                _=ActionLocale("Mise à jour du démarrage Windows…",()=>service.Windows(on?"Desactiver":"Activer"),r=>{if(r.Oui("ok")){lancement=r;bilan=null;}});
            });
            actualiserVue+=()=>{
                bool on=lancement.Oui("demarrage"), autre=lancement.Lire("sourceDemarrage")=="autre";
                et.Text=autre?"Actif depuis une autre copie de Studio Maison. Utilisez cette copie pour le désactiver.":!lancement.Oui("ok")?"État du démarrage indisponible.":on?"Actif à l’ouverture de votre session Windows.":!etat.Oui("automatique")?"Associez d’abord le PC ou une enceinte réseau.":"Désactivé pour ce compte Windows.";
                b.Content=autre?"Déjà configuré":on?"Désactiver":"Activer";
                System.Windows.Automation.AutomationProperties.SetName(b,b.Content.ToString()+" le démarrage automatique");
                b.IsEnabled=!autre&&lancement.Oui("ok")&&(on||etat.Oui("automatique"));
            };
            return Duo(P(T("Démarrage automatique",16,Encre,650),Trou(0,4),et),b);
        }
        private UIElement Reglages(){
            var enregistrer=Bouton("Enregistrer",()=>{if(GarderNom())Afficher("Nom du foyer enregistré.");},true);enregistrer.VerticalAlignment=VerticalAlignment.Bottom;
            var changer=Bouton("Changer de skill",()=>{
                if(etat.Oui("relais")){Afficher("Arrêtez le relais avant de changer de skill.",true);return;}
                if(Confirmer("Vérifier et utiliser cette skill de développement pour ce foyer ? L’association Amazon sera vérifiée à la prochaine connexion."))
                _=ActionLocale("Vérification de la skill…",()=>service.Appel("modifier",new {skill=Identifiant()},55),r=>{if(r.Oui("ok"))bilan=null;});
            });
            var id=Champ("Identifiant de la skill",skill,64);id.TextChanged+=(s,e)=>skill=id.Text.Trim();
            actualiserVue+=()=>{changer.IsEnabled=etat.Oui("profil")&&!etat.Oui("relais");};
            var sortie=Ligne("",13,Gris);actualiserVue+=()=>{sortie.Text=Sortie();sortie.ToolTip=sortie.Text;};
            return P(Boite(P(Duo(NomFoyer(),enregistrer),Filet(),PiloterRelais(),Filet(),Demarrage())),
                Trou(0,17),Boite(P(
                    Duo(P(T("Sortie audio du PC",16,Encre,650),Trou(0,5),sortie),Bouton("Modifier la sortie",()=>Etape(4),false,"speaker")),
                    Trou(0,9),Commandes(Lien("Pièces et plafonds",()=>Aller(5),"speaker"),Lien("Tunnel Alexa",()=>Aller(6),"cloud")),
                    Filet(),Duo(P(T("Serveur et comptes",16,Encre,650),Trou(0,4),T("Connexion locale, Qobuz et autorisations Amazon.",13,Gris)),Bouton("Configurer",()=>Etape(1),false,"settings")),
                    Filet(),Etiquette("Identifiant de la skill Alexa",id),Trou(0,10),Commandes(changer,Lien("Ouvrir la console",ConsoleAlexa)),
                    Trou(0,6),Aide("Une association par installation Windows. Pour un autre logement, exécutez le même fichier StudioMaison.exe sur le PC de ce foyer. Les accès restent séparés."))));
        }
        private UIElement Diagnostic(){
            var etatPC=T("",14,Gris);
            var aide=T("",14,"#8A4B18");
            var verif=Bouton("Tester le PC",VerifierMachine,false,"pulse");
            var composants=T("",13,Gris);
            var lien=Lien("Ouvrir le guide",Guide,"book");
            actualiserVue+=()=>{
                etatPC.Text=machine.Count>0?machine.Lire("message"):"Vérifiez les ressources du PC, VirtualBox et le réseau sans démarrer de machine.";
                aide.Text=etat.Lire("message");aide.Visibility=aide.Text.Length==0?Visibility.Collapsed:Visibility.Visible;
                composants.Text=(etat.Oui("profil")?"Profil associé":"Profil à associer")+"   ·   "+(etat.Oui("acces")?"Accès autorisé":"Accès à vérifier")+"   ·   "+(lancement.Oui("demarrage")?"Démarrage activé":"Démarrage à vérifier");
            };
            return P(Bilan(),Trou(0,16),EtatSysteme(),Trou(0,16),Boite(P(Duo(T("Installation Windows",18,Encre,650),verif),Trou(0,9),etatPC,Trou(0,12),composants,aide,Filet(),
                    T("En cas de coupure",16,Encre,650),Trou(0,6),T("Le relais se reconnecte automatiquement. Après un changement d’adresse du tunnel, Amazon peut mettre plusieurs minutes à utiliser la nouvelle adresse.",14,Gris),
                    Trou(0,12),Commandes(lien,Lien("Détecter le serveur",()=>Etape(1),"search"),Lien("Voir les réglages",()=>Aller(3),"settings")))));
        }
    }
}
