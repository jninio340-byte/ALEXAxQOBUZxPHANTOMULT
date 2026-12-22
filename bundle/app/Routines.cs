using System;
using System.Globalization;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private sealed partial class EditeurRaccourcis
        {
            private bool guideRoutine;
            private static bool Actif(Etat r)=>r.Oui("actif")&&r.Lire("routine").Length>0;
            private static bool Suivi(Etat r)=>Actif(r)&&r.Lire("declencheur").Length>0;
            private string Progression()=> "Routines confirmées sur ce PC  ·  "+raccourcis.Count(Suivi)+" sur "+raccourcis.Count(Actif);
            private static string Nettoyer(string texte)=>Regex.Replace(texte.Trim().Replace('’','\''),@"\s+"," ");
            private static string CleVocale(string texte){
                string forme=texte.ToLowerInvariant().Replace("œ","oe").Replace("æ","ae").Normalize(NormalizationForm.FormD);
                var cle=new StringBuilder();
                foreach(char c in forme){
                    if(CharUnicodeInfo.GetUnicodeCategory(c)!=UnicodeCategory.NonSpacingMark)cle.Append(c);
                }
                return Nettoyer(cle.ToString().Replace('-',' ').Replace('\'',' '));
            }

            private UIElement AccesRoutines(){
                int disponibles=raccourcis.Count(Actif);
                var preparer=Bouton("Préparer une routine",()=>AssistantRoutine(),true,"flash");
                preparer.IsEnabled=disponibles>0;
                var texte=T(disponibles==0?"Synchronisez au moins un raccourci pour préparer une routine.":Progression(),14,Gris);
                return Boite(P(Duo(P(T("Sans dire « Studio Maison »",19,Encre,650),Trou(0,5),texte),preparer),
                    Trou(0,11),T("Préparez vos phrases ici, puis validez chaque routine dans l’application Alexa.",14,Gris),
                    Trou(0,6),app.Commandes(Lien("Alexa Smart Home",()=>app.Aller(12),"home"),
                        Lien("Aide Amazon",AideAmazon))));
            }

            private void AideAmazon()=>app.Ouvrir("https://digprjsurvey.amazon.com/csad/help/node/GLXY7RFX3L5GH2VR");

            private void AssistantRoutine(){
                var disponibles=raccourcis.Where(Actif).ToArray();
                if(disponibles.Length==0)return;
                guideRoutine=true;
                relais.Visibility=Visibility.Collapsed;
                var choix=V.Liste("Raccourci synchronisé");
                choix.ItemsSource=disponibles.Select(r=>r.Lire("phrase")+"   ·   "+r.Lire("zone")+
                    (Suivi(r)?"   ·   Déjà indiqué":"")).ToList();
                choix.SelectedIndex=Math.Max(0,Array.FindIndex(disponibles,r=>!Suivi(r)));
                var declencheur=Champ("Déclencheur vocal","",60);
                var carte=P();
                var progres=Ligne("",13,Vert,600);
                var autreFoyer=T("Le foyer ou le raccourci a changé. Rouvrez Raccourcis avant de poursuivre.",14,"#874416");
                autreFoyer.Visibility=Visibility.Collapsed;
                string skill=app.etat.Lire("skill");
                var etapes=Colonnes(-1,6,-1,6,-1);
                var enTete=Boite(P(Duo(T("Routine Alexa",20,Encre,650),Lien("Mes raccourcis",Fermer,"back")),
                    Trou(0,12),etapes,Trou(0,11),progres,autreFoyer));
                contenu.Children.Clear();
                contenu.Children.Add(enTete);contenu.Children.Add(Trou(0,16));contenu.Children.Add(Boite(carte));
                Etat selection=null;
                string saisieInitiale="";
                int numero=1;
                bool pret=false,chargement=false;
                var avertissement=T("",14,"#874416",500);
                var resume=T("",14,Gris);
                var test=new CheckBox{Content=T("J’ai enregistré et testé cette routine dans Alexa.",14,Encre,600),
                    VerticalContentAlignment=VerticalAlignment.Center,Padding=M(7,0,0,0)};
                AutomationProperties.SetName(test,"J’ai enregistré et testé cette routine dans Alexa");
                var retrait=Lien("Retirer le suivi",()=>EnregistrerSuivi(""),"minus");
                retrait.HorizontalAlignment=HorizontalAlignment.Left;
                var confirmer=Bouton("Marquer comme configurée",()=>EnregistrerSuivi(Nettoyer(declencheur.Text)),true,"check");
                StackPanel panneau=null,verification=null;
                var essai=T("",20,Vert,600);
                var actionTest=T("",15,Encre,600);
                Button continuer=null;
                continuer=Bouton("Préparer l’action",()=>EtapeRoutine(2),true,"arrow");
                panneau=P(T("Choisir le raccourci",19,Encre,650),Trou(0,5),
                    T("Utilisez une formule distincte pour chaque routine. Sa création se fait sur votre téléphone.",14,Gris),
                    Trou(0,16),Etiquette("Raccourci synchronisé",choix),Trou(0,8),resume,
                    Trou(0,16),Etiquette("Déclencheur vocal  ·  sans le mot Alexa",declencheur),
                    Trou(0,9),avertissement,retrait,Filet(),
                    Duo(T("Vérifiez aussi les routines existantes dans Alexa. Studio Maison ne peut pas les consulter.",14,Gris),continuer));

                verification=P(T("Vérifier sur votre Echo",19,Encre,650),Trou(0,11),essai,Trou(0,7),
                    T("Assurez-vous que le relais est en ligne et que seule la bonne pièce répond. Vérifiez le volume avant le test.",14,Gris),
                    Trou(0,12),actionTest,Trou(0,19),test,Trou(0,14),
                    Aide("Cette coche enregistre votre confirmation sur ce PC. Elle ne modifie pas votre compte Amazon."),
                    Filet(),Duo(Retour(2),confirmer));

                Button Retour(int etape){
                    var lien=Lien("Retour",()=>EtapeRoutine(etape),"back");
                    lien.HorizontalAlignment=HorizontalAlignment.Left;
                    return lien;
                }
                void Fermer(){
                    if(app.modificationsRaccourcis&&!app.Confirmer("Quitter sans conserver les modifications du déclencheur ?"))return;
                    app.Effacer();AfficherListe();app.defilement.ScrollToTop();
                }
                void Charger(){
                    selection=disponibles[choix.SelectedIndex];
                    saisieInitiale=Suivi(selection)?selection.Lire("declencheur"):selection.Lire("phrase");
                    declencheur.Text=saisieInitiale;test.IsChecked=false;
                    resume.Text=Description(selection);
                    retrait.Visibility=Suivi(selection)?Visibility.Visible:Visibility.Collapsed;
                    Verifier();
                }
                void Verifier(){
                    if(selection==null)return;
                    string texte=Nettoyer(declencheur.Text),cle=CleVocale(texte);
                    app.modificationsRaccourcis=texte!=saisieInitiale||numero==3&&test.IsChecked==true;
                    bool actuel=app.etat.Oui("profil")&&skill==app.etat.Lire("skill")&&
                        Lignes(app.etat,"raccourcis").Any(r=>Actif(r)&&
                            new[]{"phrase","action","valeur","zone","declencheur"}.All(k=>r.Lire(k)==selection.Lire(k)));
                    autreFoyer.Visibility=actuel?Visibility.Collapsed:Visibility.Visible;
                    carte.IsEnabled=actuel;
                    string erreur="";
                    if(!actuel)erreur="Vérifiez la connexion au foyer.";
                    else if(!Regex.IsMatch(texte,@"^[a-zA-Zà-öø-ÿÀ-ÖØ-ÞœŒ]+(?:[ '\-][a-zA-Zà-öø-ÿÀ-ÖØ-ÞœŒ]+)*$")||Regex.IsMatch(cle,@"\balexa\b"))
                        erreur="Saisissez une phrase sans « Alexa ». Utilisez des lettres, des espaces, des tirets ou des apostrophes.";
                    else if(disponibles.Any(r=>r!=selection&&Suivi(r)&&CleVocale(r.Lire("declencheur"))==cle))
                        erreur="Cette phrase est déjà indiquée pour une autre routine sur ce PC.";
                    pret=erreur.Length==0;
                    avertissement.Text=!pret?erreur:Suivi(selection)?
                        "Cette routine est déjà indiquée comme configurée. Modifiez la routine existante dans Alexa.":
                        "Vous direz « Alexa, "+texte+" ».";
                    avertissement.Foreground=B(pret&&!Suivi(selection)?Vert:"#874416");
                    continuer.IsEnabled=pret;
                    retrait.IsEnabled=app.etat.Oui("profil");
                    confirmer.IsEnabled=pret&&test.IsChecked==true;
                }
                void EtapeRoutine(int n){
                    if(n!=1&&!pret)return;
                    numero=n;app.Effacer();carte.Children.Clear();etapes.Children.Clear();
                    var titres=new[]{"Raccourci","Action","Vérification"};
                    for(int i=1;i<=3;i++){
                        var titre=T(i+"  ·  "+titres[i-1],14,i==n?"White":Vert,600);
                        titre.HorizontalAlignment=HorizontalAlignment.Center;
                        Placer(etapes,Boite(titre,i==n?Vert:Menthe,9,9,false),2*(i-1));
                    }
                    progres.Text=Progression();
                    string vocal=Nettoyer(declencheur.Text),action=selection.Lire("routine");
                    if(n==1)carte.Children.Add(panneau);
                    if(n==2){
                        carte.Children.Add(P(T("Dans l’application Alexa",19,Encre,650),Trou(0,10),
                            T("Ouvrez Plus → Routines. Modifiez la routine correspondante si elle existe, ou appuyez sur + pour en créer une.",14,Gris),
                            Filet(),T("Événement  ·  Voix",14,Gris,600),Trou(0,5),T(vocal,17,Encre,600),
                            Trou(0,14),T("Action  ·  Personnalisée",14,Gris,600),Trou(0,7),
                            Boite(Duo(T(action,16,Encre,600),Bouton("Copier l’action",()=>Copier(action))),"#EDF7F3",9,13,false),
                            Trou(0,9),T("Collez ou recopiez l’action sans le mot « Alexa ». Prévisualisez-la à faible volume et enregistrez la routine.",14,Gris),
                            Filet(),Duo(Retour(1),Bouton("Vérifier la routine",()=>EtapeRoutine(3),true,"arrow"))));
                    }
                    if(n==3){
                        test.IsChecked=false;
                        essai.Text="« Alexa, "+vocal+" »";
                        actionTest.Text=resume.Text;
                        carte.Children.Add(verification);
                    }
                    carte.Children.Add(Trou(0,12));
                    carte.Children.Add(app.Commandes(Lien("Aide Amazon",AideAmazon),
                        Lien("Configurer Alexa Smart Home",()=>app.Aller(12),"home")));
                    app.defilement.ScrollToTop();Verifier();
                }
                void EnregistrerSuivi(string texte){
                    if(app.occupe||!app.etat.Oui("profil")||selection==null)return;
                    if(texte.Length>0&&(numero!=3||!pret||test.IsChecked!=true))return;
                    if(texte.Length==0&&(!Suivi(selection)||!app.Confirmer("Retirer la confirmation sur ce PC ? La routine dans Alexa restera inchangée.")))return;
                    string phrase=selection.Lire("phrase");
                    _=app.ActionLocale("Enregistrement du suivi local…",()=>app.service.Appel("routine",new {phrase,declencheur=texte},25),r=>{
                        if(!r.Oui("ok"))return;
                        app.etat["raccourcis"]=raccourcis=Lignes(r,"raccourcis");
                        app.modificationsRaccourcis=false;
                        if(texte.Length==0){AssistantRoutine();return;}
                        int restantes=raccourcis.Count(l=>Actif(l)&&!Suivi(l));
                        carte.Children.Clear();
                        progres.Text=Progression();
                        carte.Children.Add(P(app.Presentation("check","Confirmation enregistrée",
                            "Vous avez indiqué « "+texte+" » comme configurée dans Alexa. Pour changer cette indication, rouvrez la routine et choisissez Retirer le suivi."),
                            Trou(0,16),app.Commandes(restantes>0?Bouton("Préparer la suivante",AssistantRoutine,true,"arrow"):
                                Bouton("Terminer",Fermer,true,"check"),Lien("Tous les raccourcis",Fermer,"back"))));
                        actualiser=()=>{};
                        app.defilement.ScrollToTop();
                    },false);
                }
                actualiser=Verifier;
                choix.SelectionChanged+=(s,e)=>{
                    if(chargement||choix.SelectedIndex<0)return;
                    if(app.modificationsRaccourcis&&!app.Confirmer("Changer de raccourci sans conserver ce déclencheur ?")){
                        chargement=true;choix.SelectedIndex=Array.IndexOf(disponibles,selection);chargement=false;return;
                    }
                    Charger();
                };
                declencheur.TextChanged+=(s,e)=>Verifier();
                test.Checked+=(s,e)=>Verifier();test.Unchecked+=(s,e)=>Verifier();
                Charger();EtapeRoutine(1);
            }
        }
    }
}
