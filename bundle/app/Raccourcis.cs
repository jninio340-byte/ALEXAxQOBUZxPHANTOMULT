using System;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private bool modificationsRaccourcis;

        private UIElement Raccourcis(){
            modificationsRaccourcis=false;
            if(!etat.Oui("profil")||!PiecesDuLecteur().Any()){
                return Boite(P(Presentation("mic","Préparez vos pièces",
                    "Associez le serveur et choisissez un lecteur dans Pièces avant de créer un raccourci."),
                    Trou(0,16),Commandes(Bouton("Choisir les pièces",()=>Aller(5),true,"speaker"),
                        Lien("Installer le foyer",()=>Etape(0),"install"))));
            }
            return new EditeurRaccourcis(this).Page;
        }

        private sealed class EditeurRaccourcis
        {
            public readonly StackPanel Page;
            private readonly Bureau app;
            private readonly List<Etat> actions;
            private readonly List<Etat> pieces;
            private List<Etat> raccourcis;
            private readonly StackPanel contenu=P();
            private readonly StackPanel relais;
            private readonly TextBlock blocage=T("",14,"#874416");
            private Action actualiser=()=>{};
            private bool Bloque=>!app.etat.Oui("profil")||app.etat.Oui("relais")||app.etat.Oui("restauration");

            private static List<Etat> Lignes(Etat etat,string cle){
                return etat.Liste(cle).OfType<IDictionary<string,object>>().Select(l=>new Etat(l)).ToList();
            }
            public EditeurRaccourcis(Bureau bureau){
                app=bureau;
                pieces=app.PiecesDuLecteur().ToList();
                actions=Lignes(app.etat,"actions_raccourcis");
                raccourcis=Lignes(app.etat,"raccourcis");
                relais=P(Boite(P(app.PiloterRelais(),Trou(0,8),blocage)),Trou(0,16));
                Page=P(relais,contenu);
                app.actualiserVue+=()=>{
                    relais.Visibility=Bloque?Visibility.Visible:Visibility.Collapsed;
                    blocage.Text=app.etat.Oui("restauration")?"Restaurez la destination Alexa avant d’enregistrer.":
                        app.etat.Oui("relais")?"Arrêtez le relais pour enregistrer ou supprimer un raccourci.":
                        "Vérifiez l’association du foyer.";
                    actualiser();
                };
                AfficherListe();
            }

            private void AfficherListe(){
                app.modificationsRaccourcis=false;
                contenu.Children.Clear();
                var ajouter=Bouton("Nouveau raccourci",()=>Modifier(null),true,"plus");
                ajouter.VerticalAlignment=VerticalAlignment.Center;
                ajouter.IsEnabled=actions.Count>0&&raccourcis.Count<50;
                var liste=P(Duo(P(T("Mes raccourcis",19,Encre,650),Trou(0,5),
                    T("Ouvrez Studio Maison puis dites simplement la phrase choisie.",14,Gris)),ajouter));
                var supprimer=new List<Button>();
                foreach(var ligne in raccourcis){
                    string phrase=ligne.Lire("phrase"),routine=ligne.Lire("routine");
                    var action=actions.FirstOrDefault(a=>a.Lire("action")==ligne.Lire("action"));
                    string valeur=ligne.Lire("valeur");
                    if(action?.Lire("champ")=="niveau")valeur+=" %";
                    if(action?.Lire("champ")=="minutes")valeur+=" min";
                    string description=String.Join("  ·  ",new[]{ligne.Lire("zone"),action?.Lire("libelle")??ligne.Lire("action"),valeur}.Where(v=>v.Length>0));
                    var nom=Ligne("« "+phrase+" »",16,Encre,600);nom.ToolTip=phrase;
                    var detail=Ligne(description,14,Gris);detail.ToolTip=description;
                    var copier=Bouton("Copier",()=>Copier(routine));
                    copier.IsEnabled=routine.Length>0;copier.ToolTip=routine;
                    var modifier=Bouton("Modifier",()=>Modifier(ligne));
                    var retirer=Picto("Supprimer", "minus",()=>Supprimer(ligne),38);
                    retirer.Content=I("minus",18,"#9B461B");retirer.Background=B("#FFF6F0");
                    retirer.ToolTip="Supprimer « "+phrase+" »";supprimer.Add(retirer);
                    foreach(var b in new[]{copier,modifier,retirer})
                        AutomationProperties.SetHelpText(b,phrase);
                    liste.Children.Add(Filet());
                    liste.Children.Add(Duo(P(nom,Trou(0,3),detail,Trou(0,3),
                        T(ligne.Oui("actif")?"Synchronisé":"À synchroniser",13,ligne.Oui("actif")?Vert:"#874416",600)),
                        H(copier,Trou(7),modifier,Trou(7),retirer)));
                }
                if(raccourcis.Count==0){
                    liste.Children.Add(Trou(0,15));
                    liste.Children.Add(Aide("Essayez « ambiance jazz » pour lancer une playlist dans le salon. Choisissez une phrase différente des commandes habituelles."));
                }
                if(raccourcis.Count>=50)liste.Children.Add(T("La limite de 50 raccourcis est atteinte.",14,Gris));
                liste.Children.Add(Filet());
                liste.Children.Add(Duo(T("Après chaque changement, synchronisez les pièces concernées, puis redémarrez le relais.",14,Gris),
                    Lien("Synchroniser Alexa",()=>app.Aller(7),"refresh")));
                contenu.Children.Add(Boite(liste));
                contenu.Children.Add(Trou(0,16));
                contenu.Children.Add(Boite(P(T("Sans dire « Studio Maison »",18,Encre,650),Trou(0,7),
                    T("Créez une routine vocale dans l’application Alexa pour chaque phrase que vous voulez utiliser directement.",14,Gris),
                    Trou(0,13),T("1. Cliquez sur Copier à côté d’un raccourci synchronisé.",14,Encre,500),
                    Trou(0,8),T("2. Dans Alexa, ouvrez Plus → Routines → +. Ajoutez un déclencheur vocal, par exemple « ambiance jazz ».",14,Encre,500),
                    Trou(0,8),T("3. Ajoutez une action personnalisée. Collez ou recopiez la commande complète sans le mot « Alexa », testez-la puis enregistrez.",14,Encre,500),
                    Trou(0,13),Aide("Studio Maison ne crée pas de routine sur votre compte. La disponibilité des actions personnalisées dépend de l’application et de votre région."))));
                actualiser=()=>{foreach(var b in supprimer)b.IsEnabled=!Bloque;};
                actualiser();
            }

            private void Copier(string commande){
                try{Clipboard.SetText(commande);app.Afficher("Action copiée pour la routine Alexa  ·  "+commande);}
                catch(System.Runtime.InteropServices.ExternalException){
                    app.Afficher("Presse-papiers occupé. Recopiez « "+commande+" » dans l’action personnalisée.",true);
                }
            }

            private void Supprimer(Etat ligne){
                if(Bloque||!app.Confirmer("Supprimer « "+ligne.Lire("phrase")+" » de ce foyer ? Synchronisez ensuite Alexa et retirez sa routine si vous en avez créé une."))return;
                Enregistrer(raccourcis.Where(r=>r!=ligne));
            }

            private void Enregistrer(IEnumerable<Etat> proposition){
                if(Bloque||app.occupe)return;
                var liste=proposition.Select(r=>new{phrase=r.Lire("phrase"),action=r.Lire("action"),zone=r.Lire("zone"),valeur=r.Lire("valeur")}).ToArray();
                _=app.ActionLocale("Enregistrement des raccourcis dans ce foyer…",()=>app.service.Appel("raccourcis",new{raccourcis=liste},25),r=>{
                    if(!r.Oui("ok"))return;
                    raccourcis=Lignes(r,"raccourcis");
                    app.etat["raccourcis"]=raccourcis;
                    app.bilan=null;
                    AfficherListe();
                    app.defilement.ScrollToTop();
                });
            }

            private void Modifier(Etat origine){
                app.Effacer();
                contenu.Children.Clear();
                var texte=Champ("Phrase du raccourci",origine?.Lire("phrase")??"",60);
                var action=Liste("Action du raccourci");
                var zone=Liste("Pièce du raccourci");
                action.ItemsSource=actions.Select(a=>a.Lire("libelle")).ToArray();
                zone.ItemsSource=pieces.Select(p=>p.Lire("zone")).ToArray();
                action.SelectedIndex=actions.FindIndex(a=>a.Lire("action")==(origine?.Lire("action")??"Playlist"));
                zone.SelectedIndex=pieces.FindIndex(p=>p.Lire("zone")==(origine?.Lire("zone")??app.pieceActive));
                if(origine==null){
                    if(action.SelectedIndex<0&&actions.Count>0)action.SelectedIndex=0;
                    if(zone.SelectedIndex<0)zone.SelectedIndex=0;
                }
                var parametre=Champ("Valeur du raccourci",origine?.Lire("valeur")??"",120);
                var libelle=T("",14,Encre,600);
                var champ=P(Trou(0,14),libelle,Trou(0,7),parametre);
                var aide=T("",14,Gris);
                var annuler=Bouton("Annuler",()=>{app.Effacer();AfficherListe();app.defilement.ScrollToTop();});
                var valider=Bouton("Enregistrer",()=>{
                    var proposition=raccourcis.ToList();
                    var operation=actions[action.SelectedIndex];
                    var nouveau=new Etat{{"phrase",texte.Text.Trim()},{"action",operation.Lire("action")},
                        {"zone",pieces[zone.SelectedIndex].Lire("zone")},{"valeur",operation.Lire("champ")==""?"":parametre.Text.Trim()}};
                    if(origine==null)proposition.Add(nouveau);else proposition[proposition.IndexOf(origine)]=nouveau;
                    Enregistrer(proposition);
                },true,"check");
                var selection=Colonnes(-1,15,-1);
                Placer(selection,Etiquette("Action",action));
                Placer(selection,Etiquette("Pièce",zone),2);
                contenu.Children.Add(Boite(P(T(origine==null?"Nouveau raccourci":"Modifier le raccourci",20,Encre,650),
                    Trou(0,6),T("Choisissez une phrase courte, sans « Alexa » ni « Studio Maison ». Écrivez les nombres en lettres.",14,Gris),
                    Trou(0,17),Etiquette("Phrase à dire  ·  par exemple « ambiance jazz »",texte),
                    Trou(0,14),selection,champ,Trou(0,16),
                    Aide("Après l’enregistrement, ouvrez Commandes Alexa et synchronisez la pièce du raccourci. Votre phrase sera envoyée à Amazon."),
                    Filet(),Duo(aide,H(annuler,Trou(9),valider)))));
                var initialAction=action.SelectedIndex;
                var initialZone=zone.SelectedIndex;
                void Verifier(){
                    var a=action.SelectedIndex>=0?actions[action.SelectedIndex]:null;
                    var p=zone.SelectedIndex>=0?pieces[zone.SelectedIndex]:null;
                    string type=a?.Lire("champ")??"",phrase=texte.Text.Trim(),valeur=parametre.Text.Trim();
                    int plafond=(int)(p?.Nombre("plafond",5)??5);
                    champ.Visibility=type==""?Visibility.Collapsed:Visibility.Visible;
                    libelle.Text=type=="niveau"?"Volume  ·  de 0 à "+plafond+" %":type=="minutes"?"Durée  ·  de 1 à 180 minutes":
                        "Recherche Qobuz  ·  par exemple « Jazz »";
                    AutomationProperties.SetName(parametre,libelle.Text);
                    app.modificationsRaccourcis=texte.Text!=(origine?.Lire("phrase")??"")||parametre.Text!=(origine?.Lire("valeur")??"")
                        ||action.SelectedIndex!=initialAction||zone.SelectedIndex!=initialZone;
                    string erreur="";
                    if(phrase.Length==0)erreur="Saisissez une phrase à dire.";
                    else if(!Regex.IsMatch(phrase,@"^\p{L}+(?:[ '’-]+\p{L}+)*$"))erreur="Utilisez des lettres, espaces, tirets ou apostrophes.";
                    else if(raccourcis.Any(r=>r!=origine&&String.Equals(phrase,r.Lire("phrase"),StringComparison.OrdinalIgnoreCase)))erreur="Cette phrase existe déjà.";
                    else if(a==null||p==null)erreur="Choisissez une action et une pièce.";
                    else if(type=="recherche"&&(valeur.Length==0||valeur.StartsWith(".")||valeur.All(char.IsDigit)
                        ||valeur.IndexOfAny(new[]{'/', '\\', ':'})>=0))erreur="Indiquez un nom à rechercher sur Qobuz, sans lien ni identifiant.";
                    else if(type=="minutes"||type=="niveau"){
                        if(!Regex.IsMatch(valeur,"^[0-9]{1,3}$")||!int.TryParse(valeur,out int n)
                            ||(type=="niveau"?n>plafond:n<1||n>180))
                            erreur=type=="niveau"?"Entrez un niveau de 0 à "+plafond+" %.":"Entrez une durée de 1 à 180 minutes.";
                    }
                    valider.IsEnabled=!Bloque&&erreur==""&&app.modificationsRaccourcis;
                    aide.Text=Bloque?"Vérifiez le relais avant d’enregistrer.":erreur!=""?erreur:"Enregistrement local dans ce foyer.";
                    aide.Foreground=B(Bloque||erreur!=""&&app.modificationsRaccourcis?"#874416":Gris);
                }
                action.SelectionChanged+=(s,e)=>{parametre.Clear();Verifier();};
                zone.SelectionChanged+=(s,e)=>Verifier();
                texte.TextChanged+=(s,e)=>Verifier();
                parametre.TextChanged+=(s,e)=>Verifier();
                actualiser=Verifier;Verifier();
                app.defilement.ScrollToTop();
                texte.Focus();
            }
        }
    }
}
