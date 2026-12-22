using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private bool optionsAlexaOuvertes;
        private Etat diagnosticAlexa;
        private string skillControlee;
        private DateTime dateDiagnosticAlexa;

        private bool AlexaBloquee(){
            return etat.Oui("relais")||etat.Oui("restauration");
        }

        private string ConsigneRelaisAlexa(){
            return etat.Oui("relais")?"Arrêtez le relais avant de modifier la skill. Le diagnostic reste disponible.":
                etat.Oui("restauration")?"Restaurez la destination Alexa avant de modifier la skill.":"";
        }

        private string SkillDuFoyer(){
            // Une saisie dans la partie manuelle ne doit pas rediriger la
            // maintenance d’une installation déjà associée vers un autre ID.
            return etat.Oui("profil")?etat.Lire("skill"):Identifiant();
        }

        private void OperationAlexa(string action){
            if(occupe)return;
            bool diagnostic=action=="diagnostic_alexa",retrait=action=="retirer_alexa";
            string id=SkillDuFoyer();
            if(!diagnostic){
                if(AlexaBloquee()){Afficher(ConsigneRelaisAlexa(),true);return;}
                string question;
                if(retrait){
                    if(id.Length==0){Afficher("Vérifiez d’abord la skill du foyer.",true);return;}
                    question="Désactiver la skill de développement sur Amazon et la déconnecter du relais de ce PC ? "+
                        "Le brouillon, le modèle, les raccourcis, le tunnel fixe et les comptes seront conservés. "+
                        "Les scripts Home Assistant et les routines Alexa restent indépendants. Retirez-les séparément si nécessaire.";
                }else{
                    question=action=="installer_alexa"?
                        "Installer Studio Maison sur le compte développeur Amazon connecté ? L’application réutilisera un brouillon compatible ou le créera si nécessaire.":
                        "Réparer la skill Studio Maison de ce foyer sur le compte développeur Amazon connecté ? Aucun autre brouillon ne sera créé.";
                    question+=" Le modèle français sera compilé et les tests activés maintenant ou au premier démarrage du relais. "+
                        (etat.Oui("profil")?"Les noms des pièces et les phrases des raccourcis concernés seront transmis à Amazon. ":"")+
                        "Aucune publication sur le store.";
                }
                if(!Confirmer(question))return;
                if(AlexaBloquee()||id!=SkillDuFoyer()){Afficher("La configuration a changé. Vérifiez le foyer avant de réessayer.",true);return;}
            }
            string attente=diagnostic?"Vérification des autorisations et de la skill chez Amazon…":
                retrait?"Désactivation de la skill de développement…":
                action=="installer_alexa"?"Recherche de la skill, installation et compilation en français…":
                "Vérification et réparation de la skill de développement…";
            _=ActionLocale(attente,()=>service.Appel(action,new {skill=id},diagnostic||retrait?180:600),r=>{
                diagnosticAlexa=r;
                dateDiagnosticAlexa=DateTime.Now;
                if(!diagnostic){
                    bilan=null;
                    amazon=r;
                    if(r.Oui("ok")&&r.Lire("skill").Length>0)skill=r.Lire("skill");
                    if(r.Oui("ok"))etat["alexa_desactivee"]=retrait;
                }
                skillControlee=SkillDuFoyer();
                if(vue==2)optionsAlexaOuvertes=r.Oui("console")&&!r.Oui("ok");
                Aller(vue);
            },!diagnostic);
        }

        private UIElement ResultatAlexa(){
            var lignes=P();
            if(diagnosticAlexa==null||skillControlee!=SkillDuFoyer()){
                lignes.Children.Add(T("Vérifiez la connexion Amazon, les autorisations et les éventuels doublons avant de modifier la skill.",14,Gris));
                return lignes;
            }
            var r=diagnosticAlexa;
            var controles=r.Liste("controles").OfType<IDictionary<string,object>>().Select(e=>new Etat(e)).ToArray();
            lignes.Children.Add(T("Dernier contrôle à "+dateDiagnosticAlexa.ToString("HH:mm:ss"),13,Gris));
            if(r.Lire("message").Length>0){
                lignes.Children.Add(Trou(0,10));
                lignes.Children.Add(Aide(r.Lire("message"),!r.Oui("ok")));
            }
            foreach(var controle in controles){
                bool ok=controle.Oui("ok");
                var ligne=Colonnes(28,11,-1);
                Placer(ligne,ok?Badge("check",28):Badge("info",28,"#FFF0E1","#874416"));
                Placer(ligne,P(T(controle.Lire("nom"),14,Encre,600),Trou(0,2),
                    T(controle.Lire("message"),13,ok?Gris:"#874416")),2);
                ligne.Margin=M(0,12);lignes.Children.Add(ligne);
            }
            return lignes;
        }

        private UIElement InstallationAlexa(){
            var verifier=Bouton("Vérifier Alexa",()=>OperationAlexa("diagnostic_alexa"),true,"pulse");
            var reparer=Bouton("Réparer la skill",()=>OperationAlexa("reparer_alexa"),false,"refresh");
            var retirer=Bouton("Désactiver la skill",()=>OperationAlexa("retirer_alexa"));
            retirer.VerticalAlignment=reparer.VerticalAlignment=VerticalAlignment.Center;
            retirer.Foreground=B("#993E24");
            retirer.BorderBrush=B("#EBCBC0");
            var raison=T("",14,"#874416",500);
            var relais=P(Filet(),PiloterRelais());
            actualiserVue+=()=>{
                bool ouvert=AlexaBloquee(),associe=SkillDuFoyer().Length>0,desactivee=etat.Oui("alexa_desactivee");
                relais.Visibility=ouvert?Visibility.Visible:Visibility.Collapsed;
                raison.Text=ouvert?ConsigneRelaisAlexa():!associe?"Reprenez l’installation pour choisir la skill du foyer.":
                    desactivee?"Skill désactivée. Utilisez Réparer la skill pour la réactiver.":"";
                raison.Visibility=raison.Text.Length>0?Visibility.Visible:Visibility.Collapsed;
                reparer.IsEnabled=!ouvert&&associe;
                retirer.IsEnabled=!ouvert&&associe&&!desactivee;
            };
            return P(
                Boite(P(Duo(T("Compte et autorisations",19,Encre,650),verifier),Trou(0,7),
                    ResultatAlexa(),Trou(0,12),Commandes(Lien("Connexion Amazon",AutoriserAmazon),
                        Lien("Installation Alexa",()=>Etape(3),"install"),Lien("Console Alexa",ConsoleAlexa)))),
                Trou(0,16),Boite(P(T("Maintenance de la skill",19,Encre,650),Trou(0,5),raison,relais,Filet(),
                    Duo(P(T("Réparer Studio Maison",15,Encre,600),Trou(0,4),
                        T("Vérifiez le modèle du foyer, relancez sa compilation et réactivez les tests de développement.",14,Gris)),reparer),
                    Filet(),Duo(P(T("Désactiver Alexa",15,Encre,600),Trou(0,4),
                        T("Déconnectez la skill du relais et désactivez-la sur Amazon. Vos scripts et routines restent en place.",14,Gris)),retirer))),
                Trou(0,12),Commandes(Lien("Commandes Alexa",()=>Aller(7),"mic"),
                    Lien("Raccourcis",()=>Aller(9),"flash"),Lien("Smart Home",()=>Aller(12),"home")));
        }
    }
}
