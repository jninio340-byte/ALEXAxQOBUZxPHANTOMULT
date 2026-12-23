using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Threading;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private bool modificationsPieces;

        private UIElement Pieces(){
            modificationsPieces=false;
            if(!etat.Oui("profil")){
                return Boite(P(Presentation("server","Associez Music Assistant",
                    "Dans Installation, terminez les étapes Serveur, Qobuz et Alexa, puis associez le serveur à l’étape Audio."),
                    Trou(0,17),Commandes(Bouton("Reprendre l’installation",()=>Etape(0),true,"arrow"))));
            }
            return new EditeurPieces(this).Page;
        }

        // Les champs restent les mêmes pendant la détection. Seuls les choix de lecteurs
        // et leurs états changent, jamais le nom, le plafond ou la clé saisis par l’utilisateur.
        private sealed class EditeurPieces
        {
            private readonly Bureau app;
            public readonly StackPanel Page;
            private readonly DispatcherTimer minuterie=new DispatcherTimer{Interval=TimeSpan.FromSeconds(15)};
            private readonly List<LignePiece> lignes=new List<LignePiece>();
            private readonly StackPanel table=P(), indisponibles=P(), relais;
            private readonly TextBlock resume=T("Recherche des lecteurs de Music Assistant…",14,Gris);
            private readonly TextBlock libres=T("",13,Vert,500);
            private readonly TextBlock conseil=T("",13,Gris,500);
            private readonly TextBlock vide=T("Ajoutez une pièce ou importez les noms de Home Assistant.",14,Gris);
            private readonly Button actualiser,enregistrer,ajouter,importer,alexa,annuler;
            private readonly Grid entete;
            private List<Etat> lecteurs=new List<Etat>();
            private List<Etat> origine;
            private bool detection,connexion,remplissage;

            public EditeurPieces(Bureau bureau){
                app=bureau;
                actualiser=Bouton("Actualiser les lecteurs",()=>_=Detecter(),false,"refresh");
                actualiser.VerticalAlignment=VerticalAlignment.Center;
                ajouter=Bouton("Ajouter une pièce",()=>AjouterNoms(new[]{""}),false,"plus");
                importer=Lien("Importer de Home Assistant",()=>app.ImporterZones(AjouterNoms),"home");
                annuler=Lien("Annuler les modifications",()=>{Recharger();Valider();},"back");
                enregistrer=Bouton("Enregistrer les pièces",Enregistrer,true,"check");
                alexa=Lien("Synchroniser Alexa",()=>app.Aller(7),"mic");
                relais=P(Filet(),app.PiloterRelais());
                var haut=Boite(P(Duo(P(T("Enceintes du foyer",19,Encre,650),Trou(0,4),resume),actualiser),
                    libres,Trou(0,7),app.Commandes(Lien("Music Assistant",()=>app.AccueilMA(false)),
                    Lien("Associer la sortie du PC",()=>app.Etape(4),"pc")),relais));
                entete=LignePiece.ColonnesPiece(T("Nom de la pièce",13,Gris,600),T("Lecteur",13,Gris,600),T("Plafond",13,Gris,600));
                var edition=Boite(P(Duo(T("Lecteur par pièce",19,Encre,650),ajouter),
                    Trou(0,10),entete,vide,table,Trou(0,7),app.Commandes(importer,annuler),
                    Aide("Choisissez un plafond pour chaque pièce, jusqu’à 100 % pour les sorties autorisées. Un nouveau lecteur démarre avec un plafond de 5 %. Ce réglage ne change pas le volume actuel."),
                    Filet(),Duo(conseil,enregistrer)));
                Page=P(haut,Trou(0,15),edition,indisponibles,Trou(0,12),app.Commandes(alexa,
                    Lien("Lecteur Qobuz",()=>app.Aller(1),"note"),Lien("Continuer vers Démarrage",()=>app.Etape(5),"arrow")));
                app.actualiserVue+=Valider;
                minuterie.Tick+=(s,e)=>{
                    if(app.WindowState!=WindowState.Minimized&&!app.occupe&&!lignes.Any(l=>l.ListeOuverte))_=Detecter();
                };
                Page.Loaded+=(s,e)=>{minuterie.Start();_=Detecter();};
                Page.Unloaded+=(s,e)=>minuterie.Stop();
                Valider();
            }

            private static List<Etat> ListeEtat(Etat donnees,string cle){
                return donnees.Liste(cle).OfType<IDictionary<string,object>>().Select(e=>new Etat(e)).ToList();
            }
            private async Task Detecter(){
                if(detection||app.occupe)return;
                detection=true;
                actualiser.IsEnabled=false;
                int version=app.versionEtat;
                Etat r;
                try{r=await app.service.Appel("enceintes",null,25);}
                catch{r=Etat.Echec("Vérifiez la connexion à Music Assistant.");}
                finally{detection=false;actualiser.IsEnabled=true;}
                if(!Page.IsLoaded||app.corps.Content!=Page||app.ferme||version!=app.versionEtat||lignes.Any(l=>l.ListeOuverte))return;
                connexion=r.Oui("ok");
                if(!connexion){
                    resume.Text="Détection indisponible. Vérifiez Music Assistant et réessayez.";
                    resume.Foreground=B("#90511C");Valider();return;
                }
                var nouveaux=ListeEtat(r,"enceintes");
                bool changement=lecteurs.Count!=nouveaux.Count||lecteurs.Zip(nouveaux,(a,b)=>
                    a.Count!=b.Count||a.Any(c=>!b.TryGetValue(c.Key,out var v)||!Object.Equals(c.Value,v))).Any(change=>change);
                lecteurs=nouveaux;
                if(origine==null){
                    origine=ListeEtat(r,"pieces");
                    if(!app.etat.Oui("natif")&&!app.etat.Oui("automatique"))origine.RemoveAll(p=>p.Lire("cle")=="pc");
                    Recharger();
                }
                else if(changement){
                    remplissage=true;
                    foreach(var ligne in lignes)ligne.MettreAJour(lecteurs);
                    remplissage=false;
                }
                int n=lecteurs.Count(l=>l.Oui("disponible"));
                CompterLecteurs();
                resume.Text=(n==0?"Aucun lecteur disponible":n==1?"Un lecteur disponible":n+" lecteurs disponibles")
                    +"  ·  Détection automatique toutes les 15 s";
                resume.Foreground=B(Gris);
                indisponibles.Children.Clear();
                var absents=lecteurs.Where(l=>!l.Oui("disponible")).ToList();
                if(absents.Count!=0){
                    var liste=P(T("Lecteurs à vérifier",17,Encre,650));
                    foreach(var lecteur in absents){
                        liste.Children.Add(Trou(0,10));
                        liste.Children.Add(T(LignePiece.Libelle(lecteur),14,Encre,600));
                        liste.Children.Add(T(lecteur.Lire("raison"),13,Gris));
                    }
                    indisponibles.Children.Add(Trou(0,15));indisponibles.Children.Add(Boite(liste));
                }
                Valider();
            }

            private void CompterLecteurs(){
                // La pastille du menu reflète les choix enregistrés, pas le brouillon de l’éditeur.
                var affectes=new HashSet<string>(origine.Select(p=>p.Lire("cle")));
                int n=lecteurs.Count(l=>l.Oui("disponible")&&l.Lire("cle")!="pc"&&!affectes.Contains(l.Lire("cle")));
                if(n!=app.disponibles){app.disponibles=n;app.ColorerMenu();}
            }

            private void Recharger(){
                remplissage=true;
                lignes.Clear();table.Children.Clear();
                foreach(var piece in origine)Ajouter(piece);
                remplissage=false;
            }

            private LignePiece Ajouter(Etat piece){
                var ligne=new LignePiece(piece,lecteurs,Valider,Retirer);
                table.Children.Add(ligne.Vue);lignes.Add(ligne);
                return ligne;
            }
            private void AjouterNoms(string[] noms){
                var presents=new HashSet<string>(lignes.Select(l=>l.Canonique));
                LignePiece premiere=null;
                remplissage=true;
                foreach(string zone in noms){
                    if(!presents.Add(LignePiece.Canoniser(zone)))continue;
                    var ligne=Ajouter(new Etat{{"zone",zone}});
                    if(premiere==null)premiere=ligne;
                }
                remplissage=false;
                if(premiere==null){
                    app.Afficher("Ces noms figurent déjà dans la liste des pièces.");return;
                }
                Valider();premiere.Focus();
            }
            private void Retirer(LignePiece ligne){
                lignes.Remove(ligne);table.Children.Remove(ligne.Vue);
                Valider();
            }

            private void Valider(){
                if(remplissage)return;
                bool actif=app.etat.Oui("relais")||app.etat.Oui("restauration");
                relais.Visibility=actif?Visibility.Visible:Visibility.Collapsed;
                entete.Visibility=lignes.Count>0?Visibility.Visible:Visibility.Collapsed;
                vide.Visibility=origine!=null&&lignes.Count==0?Visibility.Visible:Visibility.Collapsed;
                ajouter.IsEnabled=importer.IsEnabled=origine!=null;
                bool modifie=origine!=null&&(lignes.Count!=origine.Count||lignes.Where((l,i)=>!l.Correspond(origine[i])).Any());
                app.modificationsPieces=modifie;
                annuler.Visibility=modifie?Visibility.Visible:Visibility.Collapsed;
                var noms=new HashSet<string>();
                var sorties=new HashSet<string>();
                string erreur="";
                foreach(var ligne in lignes){
                    if(ligne.Zone.Length==0)erreur="Indiquez le nom de chaque pièce.";
                    else if(!ligne.NomValide)erreur="Le nom doit contenir au moins une lettre. Chiffres, espaces, apostrophes et tirets sont acceptés.";
                    else if(!noms.Add(ligne.Canonique))erreur="Choisissez des noms de pièce distincts.";
                    else if(ligne.Cle=="")erreur="Choisissez un lecteur pour chaque pièce.";
                    else if(!sorties.Add(ligne.Cle))erreur="Un lecteur ne peut servir que dans une seule pièce.";
                    else if(!ligne.Valide)erreur="Vérifiez les affectations indisponibles ou restaurez les choix enregistrés.";
                    if(erreur!="")break;
                }
                if(!connexion)erreur=origine==null?"En attente de la liste des lecteurs.":"Actualisez les lecteurs pour enregistrer.";
                else if(actif)erreur=app.etat.Oui("restauration")?"Restaurez la destination Alexa avant d’enregistrer.":
                    "Arrêtez le relais en haut de la page avant d’enregistrer.";
                else if(!app.etat.Oui("profil"))erreur="Vérifiez l’association du serveur.";
                conseil.Text=erreur!=""?erreur:modifie?"Modifications en attente. Enregistrez avant de quitter cette page.":
                    "Le volume actuel des lecteurs reste inchangé.";
                conseil.Foreground=B(erreur!=""?"#90511C":Gris);
                enregistrer.IsEnabled=erreur==""&&modifie;
                alexa.IsEnabled=origine!=null&&!modifie;
                var cles=new HashSet<string>(lignes.Select(l=>l.Cle));
                var disponibles=lecteurs.Where(l=>l.Oui("disponible")&&!cles.Contains(l.Lire("cle"))).Select(l=>l.Lire("nom")).ToList();
                libres.Visibility=connexion&&disponibles.Count>0?Visibility.Visible:Visibility.Collapsed;
                libres.Margin=M(0,6);
                libres.Text="À affecter  ·  "+String.Join(", ",disponibles.Take(3))+(disponibles.Count>3?" et "+(disponibles.Count-3)+" de plus":"");
            }

            private void Enregistrer(){
                if(app.occupe||!enregistrer.IsEnabled)return;
                var pieces=lignes.Select(l=>new{zone=l.Zone,cle=l.Cle,plafond=l.Niveau}).ToArray();
                if(pieces.Length==0&&!app.Confirmer("Supprimer toutes les pièces du foyer ? Aucune sortie ne recevra les commandes tant que vous n’aurez pas ajouté une pièce."))return;
                _=app.ActionLocale("Enregistrement des pièces…",async ()=>{
                    var r=await app.service.Appel("pieces",new{pieces},25);
                    if(!r.Oui("ok"))return r;
                    origine=ListeEtat(r,"pieces");
                    CompterLecteurs();
                    foreach(var ligne in lignes)ligne.Confirmer();
                    app.bilan=null;
                    var courant=await app.service.Appel("etat",new {app.adresse,piece=app.pieceActive},25);
                    app.ChangerEtat(courant);
                    if(!courant.Oui("ok"))return Etat.Echec("Pièces enregistrées. Actualisez le tableau de bord pour vérifier les lecteurs.");
                    return r;
                },r=>{
                    Valider();
                    if(r.Oui("ok")&&pieces.Length>0)app.Afficher("Pièces enregistrées. Utilisez Synchroniser Alexa pour mettre à jour les noms des pièces.");
                },false);
            }
        }

        private sealed class LignePiece
        {
            public readonly StackPanel Vue;
            private readonly TextBox nom;
            private readonly ComboBox lecteur=Liste("Lecteur"),plafond=Liste("Plafond");
            private readonly Button retirer;
            private readonly TextBlock detail=T("",13,Gris);
            private readonly Action modifier;
            private Etat initial;
            private bool maj;
            private Etat Choix {get{return (lecteur.SelectedItem as ComboBoxItem)?.Tag as Etat;}}
            public string Cle {get{return Choix?.Lire("cle")??"";}}
            public int Niveau {get{return plafond.SelectedIndex+1;}}
            public bool ListeOuverte {get{return lecteur.IsDropDownOpen||plafond.IsDropDownOpen;}}
            public string Zone {get{return Nettoyer(nom.Text);}}
            public string Canonique {get{return Canoniser(Zone);}}
            public bool NomValide {
                get{
                    string zone=Zone;
                    return zone.Length<=48&&Regex.IsMatch(zone,@"^[\p{L}0-9]+(?:[ '-][\p{L}0-9]+)*$")&&zone.Any(char.IsLetter);
                }
            }
            public bool Valide {get{return Cle!=""&&Niveau>0&&(Choix.Oui("disponible")||Correspond(initial));}}
            public bool Correspond(Etat piece){
                return piece!=null&&Zone==piece.Lire("zone")&&Cle==piece.Lire("cle")&&Niveau==piece.Nombre("plafond");
            }
            public void Confirmer(){
                initial=new Etat{{"zone",Zone},{"cle",Cle},{"plafond",Niveau},{"nom",Choix.Lire("nom")}};
                nom.Text=Zone;
            }
            private static string Nettoyer(string valeur){
                if(valeur.Any(char.IsSurrogate))return "";
                return Regex.Replace(valeur.Trim().Normalize(),@"\s+"," ")
                    .Replace('’','\'').Replace('‘','\'').Replace('ʼ','\'')
                    .Replace('‑','-').Replace('‐','-').Replace('–','-').Replace('—','-');
            }
            public static string Canoniser(string valeur){
                var cle=Nettoyer(valeur).ToLowerInvariant().Replace("œ","oe").Replace("æ","ae").Replace("ß","ss");
                return new string(cle.Replace('-',' ').Replace('\'',' ').Normalize(NormalizationForm.FormD)
                    .Where(c=>CharUnicodeInfo.GetUnicodeCategory(c)!=UnicodeCategory.NonSpacingMark).ToArray());
            }
            public static string Libelle(Etat e){
                return String.Join("  ·  ",new[]{e.Lire("nom"),e.Lire("protocole")}.Where(t=>t.Length>0));
            }
            public static Grid ColonnesPiece(UIElement nom,UIElement sortie,UIElement volume,UIElement retrait=null){
                var g=Colonnes(-2,10,-3,10,89,10,36);
                Placer(g,nom);Placer(g,sortie,2);Placer(g,volume,4);
                if(retrait!=null)Placer(g,retrait,6);
                return g;
            }
            public LignePiece(Etat piece,List<Etat> sorties,Action modification,Action<LignePiece> suppression){
                modifier=modification;
                initial=piece;
                nom=Champ("Nom de la pièce",piece.Lire("zone"),48);
                retirer=Picto("Retirer la pièce","minus",()=>suppression(this),35);
                retirer.Background=B("#FFF5EF");retirer.BorderBrush=B("#F2DFD3");
                retirer.Content=I("minus",18,"#9B461B");
                Vue=P(ColonnesPiece(nom,lecteur,plafond,retirer),Trou(0,3),detail);
                Vue.Margin=M(0,9);
                nom.TextChanged+=(s,e)=>Actualiser();
                lecteur.SelectionChanged+=(s,e)=>{if(!maj)ChangerPlafond(Cle==initial.Lire("cle")?(int)initial.Nombre("plafond",5):5);};
                plafond.SelectionChanged+=(s,e)=>{if(!maj)Actualiser();};
                MettreAJour(sorties);
            }
            public void Focus(){
                nom.Dispatcher.BeginInvoke(DispatcherPriority.Input,new Action(()=>{
                    if(!nom.IsLoaded)return;
                    nom.BringIntoView();
                    if(Zone.Length==0)nom.Focus();else lecteur.Focus();
                }));
            }
            public void MettreAJour(List<Etat> sorties){
                var choix=lecteur.Items.Count==0?initial:Choix??new Etat();
                int valeur=Niveau>0?Niveau:(int)initial.Nombre("plafond",5);
                maj=true;
                lecteur.Items.Clear();
                lecteur.Items.Add(new ComboBoxItem{Content="Choisir un lecteur"});
                lecteur.SelectedIndex=0;
                foreach(var e in sorties.Where(l=>l.Oui("disponible"))){
                    var item=new ComboBoxItem{Content=Libelle(e),Tag=e};
                    lecteur.Items.Add(item);
                    if(e.Lire("cle")==choix.Lire("cle"))lecteur.SelectedItem=item;
                }
                if(choix.Lire("cle")!=""&&lecteur.SelectedIndex==0){
                    var absent=new Etat(choix);
                    absent["disponible"]=false;
                    var item=new ComboBoxItem{Content=choix.Lire("nom")+"  ·  Indisponible",Tag=absent,IsEnabled=false};
                    lecteur.Items.Add(item);lecteur.SelectedItem=item;
                }
                ChangerPlafond(valeur);
            }
            private void ChangerPlafond(int valeur){
                maj=true;
                bool actif=Choix?.Oui("disponible")==true;
                int maximum=(int)(Choix?.Nombre("maximum",Cle=="pc"?5:15)??5);
                if(!actif && Cle==initial.Lire("cle"))
                    maximum=Math.Max(maximum,(int)initial.Nombre("plafond",5));
                maximum=Math.Max(1,Math.Min(100,maximum));
                plafond.IsEnabled=actif;
                plafond.Opacity=actif?1:0.6;
                plafond.ItemsSource=Cle!=""?Enumerable.Range(1,maximum).Select(i=>i+" %").ToArray():new[]{"—"};
                plafond.SelectedIndex=Cle!=""?Math.Min(maximum,Math.Max(1,valeur))-1:0;
                maj=false;
                Actualiser();
            }
            private void Actualiser(){
                var e=Choix;
                string piece=Zone.Length>0?Zone:"nouvelle pièce";
                AutomationProperties.SetName(nom,"Nom de la pièce · "+piece);
                AutomationProperties.SetName(lecteur,"Lecteur · "+piece);
                AutomationProperties.SetName(plafond,"Plafond · "+piece);
                AutomationProperties.SetName(retirer,"Retirer · "+piece);
                retirer.ToolTip="Retirer cette pièce de la liste";
                lecteur.ToolTip=(lecteur.SelectedItem as ComboBoxItem)?.Content;
                int volume=(int)(e?.Nombre("volume",-1)??-1);
                bool tropFort=Niveau>0&&volume>Niveau;
                detail.Text=e==null?"":!e.Oui("disponible")?"Lecteur indisponible. Conservez l’affectation ou choisissez une autre sortie.":
                    tropFort?"Volume actuel "+volume+" %. Baissez-le avant la lecture.":
                    volume>=0?"Volume actuel "+volume+" %.":e.Lire("raison");
                detail.Visibility=detail.Text.Length==0?Visibility.Collapsed:Visibility.Visible;
                detail.Foreground=B(tropFort||!Valide?"#90511C":Gris);
                modifier();
            }
        }
    }
}
