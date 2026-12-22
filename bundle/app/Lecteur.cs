using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using static StudioMaison.V;
namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private string SortiePiece() {
            if(groupeLecteur)return etat.Lire("nomGroupe").Length>0?etat.Lire("nomGroupe"):"File commune";
            var p=Piece(pieceActive);
            if(p==null)return "Aucun lecteur associé";
            if(p.Lire("cle")!="pc")return p.Lire("nom");
            return etat.Oui("natif")||etat.Oui("lecteur") ? Sortie() : "Aucun lecteur associé";
        }
        private int Plafond() {
            int n=(int)etat.Nombre("plafond",5);
            var p=Piece(pieceActive);
            return Math.Max(1,Math.Min(p==null||p.Lire("cle")=="pc"?5:15,n));
        }
        private string Sortie() {
            string s=etat.Lire("sortie");
            if(s.Length>0)return s.Replace("portaudio:directsound:","");
            return etat.Oui("natif")?"Sortie autonome":!etat.Oui("automatique")&&etat.Oui("lecteur")?"Lecteur Web":"Non associée";
        }
        private string Phase() {
            string phase=etat.Lire("etat");
            return phase.Length==0?"En attente":Char.ToUpperInvariant(phase[0])+phase.Substring(1);
        }
        private static string Temps(double sec){
            var t=TimeSpan.FromSeconds(Math.Max(0,Math.Min(31536000,sec)));
            return (int)t.TotalMinutes+":"+t.Seconds.ToString("00");
        }
        private void Envoyer(string operation,string valeur="") {
            if(occupe)return;
            if(Piece(pieceActive)==null){Afficher("Choisissez une sortie dans Pièces.",true);return;}
            // Le nom d’intention désigne l’opération. Seule la liste explicite choisit les pièces.
            string intention=operation+"Salon";
            bool volume=operation=="Volume"||operation=="Monter"||operation=="Baisser";
            if(groupeLecteur&&volume){Afficher("Réglez chaque enceinte dans Music Assistant.",true);return;}
            string[] zones=volume?new[]{pieceActive}:Destinations();
            _=ActionLocale("Envoi de la commande…",()=>service.Appel("commande",new {intention,valeur,zones,groupe=groupeLecteur},45),
                r=>{if(r.Oui("ok")&&zones.Length==1)Effacer();});
        }
        private void Jouer() {
            switch(etat.Lire("lecture")){
                case "playing":Envoyer("Pause");break;
                case "paused":Envoyer("Reprendre");break;
                default:
                    if(autresPieces.Count>0&&(!groupeLecteur||!etat.Oui("lecteur"))){Envoyer("Pause");break;}
                    if(!etat.Oui("lecteur")){if(etat.Oui("profil"))Aller(5);else Etape(0);}
                    else if(etat.Lire("titre").Length>0){
                        texteRecherche=etat.Lire("titre").Split('(')[0].Trim();
                        categorie="Titre";Aller(1);Rechercher();
                    } else Aller(1);
                    break;
            }
        }
        private UIElement CarteLecture(bool compact=false){
            var g=Colonnes(compact?92:161,compact?22:30,-1);
            Placer(g,Disque(compact?90:159));
            var morceau=Ligne("",compact?21:26,"White",650);
            var artiste=Ligne("",15,"#C3E5DB");
            var tag=Ligne("",12.5,"#A6F3D0",600);
            var horodatage=Ligne("",12,"#D3ECE4",500);
            var niveau=Ligne("",14,"White",650);niveau.MinWidth=42;niveau.TextAlignment=TextAlignment.Center;
            var avant=Picto("Morceau précédent","prev",()=>Envoyer("Precedent"),36,true);
            var lecture=Picto("Lecture","play",Jouer,46,true);
            lecture.Background=B("#B4F7D6");lecture.Margin=M(5,0,5);
            var suite=Picto("Morceau suivant","next",()=>Envoyer("Suivant"),36,true);
            var stop=Picto("Arrêter la musique","stop",()=>Envoyer("Arreter"),34,true);
            var moins=Picto("Baisser le volume","minus",()=>Envoyer("Volume",Math.Min(Plafond(),Math.Max(0,(int)etat.Nombre("volume")-1)).ToString()),30,true);
            var plus=Picto("Monter le volume","plus",()=>Envoyer("Volume",Math.Min(Plafond(),(int)etat.Nombre("volume")+1).ToString()),30,true);
            var volume=H(I("volume",19,"#E2F8EF"),Trou(7),moins,niveau,plus);
            var ligne=Duo(H(avant,lecture,suite,Trou(4),stop),volume,8);
            var barre=Colonnes(-1,-1);barre.Height=4;barre.Background=B("#3B7168");
            var lu=Boite(null,"#ABF2D1",3,0,false);Placer(barre,lu);
            var statut=Colonnes(16,8,-1,10,0);
            Placer(statut,I("marque",16,"#A6F3D0"));Placer(statut,tag,2);Placer(statut,horodatage,4);
            var pile=P(statut,Trou(0,compact?7:13),morceau,Trou(0,3),artiste,Trou(0,compact?10:17),barre,Trou(0,compact?9:15),ligne);
            pile.VerticalAlignment=VerticalAlignment.Center;Placer(g,pile,2);
            var carte=Boite(g,"#064B41",18,compact?20:26,false);
            carte.Background=new LinearGradientBrush(Color.FromRgb(8,53,49),Color.FromRgb(0,100,81),24);
            actualiserVue+=()=>{
                bool actif=etat.Oui("lecteur");
                string lectureEtat=etat.Lire("lecture");
                bool enCours=lectureEtat=="playing", enPause=lectureEtat=="paused";
                int v=(int)etat.Nombre("volume",-1),max=Plafond();
                tag.Text=(groupeLecteur?SortiePiece():pieceActive.Length==0?"Aucune pièce":pieceActive)+"   ·   "+(!actif?"Lecteur indisponible":enCours?"En lecture":enPause?"En pause":"Au repos")
                    +(actif&&!groupeLecteur&&etat.Oui("muet")?"   ·   Son coupé":"")
                    +(actif&&!groupeLecteur?"   ·   Plafond "+max+" %":"");
                tag.ToolTip=tag.Text;
                volume.ToolTip=groupeLecteur?"Niveau le plus élevé parmi les enceintes du groupe":pieceActive+"  ·  Plafond du lecteur à "+max+" %";
                morceau.Text=etat.Lire("titre").Length>0?etat.Lire("titre"):actif?"Choisissez votre musique":"Connectez votre lecteur";
                morceau.ToolTip=morceau.Text;
                artiste.Text=String.Join("  ·  ",new[]{etat.Lire("artiste"),etat.Lire("album")}.Where(s=>s.Length>0));
                if(actif&&!groupeLecteur&&(v>max||v<0))artiste.Text=v>max?"Baissez le volume à "+max+" % ou moins avant de lire un titre.":"Vérifiez le volume du lecteur dans Music Assistant.";
                if(groupeLecteur&&!actif)artiste.Text=etat.Lire("message");
                if(artiste.Text.Length==0)artiste.Text=actif?SortiePiece():"Vérifiez le lecteur dans Pièces pour écouter Qobuz.";
                artiste.ToolTip=artiste.Text;
                niveau.Text=v<0?"—":(groupeLecteur?"Max. ":"")+v+" %";
                moins.Visibility=plus.Visibility=groupeLecteur?Visibility.Collapsed:Visibility.Visible;
                moins.IsEnabled=!groupeLecteur&&actif&&v>0;plus.IsEnabled=!groupeLecteur&&actif&&v>=0&&v<max;
                bool multi=autresPieces.Count>0;
                string cible=multi?" dans les "+(autresPieces.Count+1)+" pièces":"";
                bool pause=enCours||(multi&&!enPause&&(!groupeLecteur||!actif));
                lecture.Content=I(pause?"pause":"play",21,"#073D34");
                lecture.ToolTip=pause?"Pause"+cible:enPause?"Reprendre"+cible:"Choisir une musique";
                AutomationProperties.SetName(lecture,lecture.ToolTip.ToString());
                stop.ToolTip="Arrêter la musique"+cible;
                AutomationProperties.SetName(stop,stop.ToolTip.ToString());
                moins.ToolTip="Baisser le volume de la pièce "+pieceActive;
                plus.ToolTip="Monter le volume de la pièce "+pieceActive;
                AutomationProperties.SetName(moins,moins.ToolTip.ToString());
                AutomationProperties.SetName(plus,plus.ToolTip.ToString());
                stop.IsEnabled=multi||(actif&&(enCours||enPause));
                avant.IsEnabled=suite.IsEnabled=actif&&(enCours||enPause)&&(groupeLecteur||(v>=0&&v<=max));
                double duree=etat.Nombre("duree"),position=etat.Nombre("position");
                double ratio=duree>0?Math.Min(1,Math.Max(0,position/duree)):0;
                barre.ColumnDefinitions[0].Width=new GridLength(ratio,GridUnitType.Star);
                barre.ColumnDefinitions[1].Width=new GridLength(1-ratio,GridUnitType.Star);
                horodatage.Text=duree>0?Temps(position)+" / "+Temps(duree):"";
            };
            return carte;
        }
        private UIElement Composant(string dessin,string nom,Func<string> detail,Func<bool> bon,Func<string> valeur,bool separer=true) {
            var g=Colonnes(40,14,-1,12,0);
            Placer(g,Badge(dessin,38,"#EDF6F2"));
            var sous=Ligne("",13,Gris);
            Placer(g,P(T(nom,15,Encre,600),Trou(0,2),sous),2);
            var txt=Ligne("",13,Vert,600);
            var voyant=Boite(null,Vert,4,0,false);voyant.Width=voyant.Height=7;voyant.VerticalAlignment=VerticalAlignment.Center;
            Placer(g,H(voyant,Trou(8),txt),4);
            actualiserVue+=()=>{var couleur=B(bon()?Vert:"#936021");voyant.Background=txt.Foreground=couleur;txt.Text=valeur();sous.Text=detail();sous.ToolTip=sous.Text;};
            return P(g,separer?Filet():null);
        }
        private UIElement EtatSysteme(){
            return Boite(P(
                Duo(T("État du système",19,Encre,650),Lien("Diagnostic",()=>Aller(4),"right")),
                Trou(0,13),
                Composant("server","Music Assistant",()=>etat.Oui("serveur")?"Serveur du foyer":"Vérifiez la machine virtuelle et le réseau",()=>etat.Oui("serveur"),()=>etat.Oui("serveur")?"Accessible":"Hors ligne"),
                Composant("note","Qobuz",()=>etat.Oui("qobuz")?"Catalogue de musique":"Connectez le compte dans Music Assistant",()=>etat.Oui("qobuz"),()=>etat.Oui("qobuz")?"Connecté":"À connecter"),
                Composant("speaker","Sortie audio",()=>pieceActive.Length>0?pieceActive+"  ·  "+SortiePiece():SortiePiece(),()=>etat.Oui("lecteur"),()=>etat.Oui("lecteur")?"Disponible":"Indisponible"),
                Composant("mic","Alexa",()=>{
                    int n=etat.Liste("zones_alexa").Count();
                    return n==0?"Vérifiez les pièces dans Commandes Alexa":"Studio Maison  ·  "+n+(n==1?" pièce configurée":" pièces configurées");
                },()=>etat.Oui("routage"),Phase,false)
            ),"White",15,21);
        }
        private UIElement Accueil(){
            var boutons=Colonnes(-1,12,-1,12,-1);
            Placer(boutons,Bouton("Chercher sur Qobuz",()=>Aller(1),true,"search"));
            Placer(boutons,Bouton("Music Assistant",()=>AccueilMA(false),false,"open"),2);
            Placer(boutons,Bouton("Console Alexa",ConsoleAlexa,false,"open"),4);
            return P(SelecteurPiece(),Trou(0,13),CarteLecture(),Trou(0,16),boutons,Trou(0,19),EtatSysteme());
        }
        private StackPanel listeResultats;
        private readonly List<Button> ajoutsFile=new List<Button>();
        private ComboBox typeRecherche;
        private TextBox recherche;
        private static readonly string[] Categories={"Titre","Artiste","Album","Playlist"};
        private UIElement Lecteur(){
            var g=Colonnes(122,10,-1,10,0);
            typeRecherche=Liste("Catégorie de recherche");
            typeRecherche.ItemsSource=Categories;
            typeRecherche.SelectedIndex=Math.Max(0,Array.IndexOf(Categories,categorie));
            typeRecherche.SelectionChanged+=(s,e)=>{if(typeRecherche.SelectedIndex>=0)categorie=Categories[typeRecherche.SelectedIndex];};
            recherche=Champ("Titre, artiste ou album",texteRecherche);
            recherche.TextChanged+=(s,e)=>texteRecherche=recherche.Text;
            recherche.KeyDown+=(s,e)=>{if(e.Key==Key.Enter){e.Handled=true;Rechercher();}};
            Placer(g,typeRecherche);Placer(g,recherche,2);Placer(g,Bouton("Rechercher",Rechercher,true,"search"),4);
            listeResultats=P();Resultats();
            actualiserVue+=ActualiserAjouts;
            return P(SelecteurPiece(),Trou(0,13),CarteLecture(true),OptionsLecture(),Trou(0,15),Boite(P(T("Rechercher sur Qobuz",19,Encre,650),Trou(0,6),
                T("Choisissez une catégorie, puis saisissez un nom ou un titre.",14,Gris),Trou(0,15),g,Trou(0,15),listeResultats)));
        }
        private void Rechercher(){
            if(String.IsNullOrWhiteSpace(texteRecherche)) {Afficher("Saisissez un nom ou un titre.",true);recherche.Focus();return;}
            if(!etat.Oui("qobuz")) { Afficher("Connectez d’abord Qobuz dans la rubrique Installation.",true);return; }
            string[] zones=Destinations();
            if(zones.Length==0){Afficher("Choisissez d’abord une sortie dans Pièces.",true);return;}
            string intention=categorie+"Salon",valeur=texteRecherche.Trim();
            _=ActionLocale("Recherche sur Qobuz…",()=>service.Appel("rechercher",new {intention,valeur,zones,groupe=groupeLecteur}),r=>{
                derniersResultats=r;typeResultat=categorie;rechercheResultat=valeur;
                if(r.Oui("ok"))Effacer();Resultats();
            },false);
        }
        private void ActualiserAjouts(){
            bool unique=SelectionIndividuelle();
            foreach(var bouton in ajoutsFile){
                bouton.Visibility=unique?Visibility.Visible:Visibility.Collapsed;
                bouton.IsEnabled=etat.Oui("lecteur")&&etat.Oui("qobuz");
            }
        }
        private void Resultats(){
            listeResultats.Children.Clear();
            ajoutsFile.Clear();
            if(derniersResultats==null) {
                listeResultats.Children.Add(Aide("Écouter remplace la file de chaque pièce sélectionnée. Changer la sélection laisse les lectures en cours."));
                return;
            }
            if(!derniersResultats.Oui("ok"))return;
            int n=0;
            foreach(object item in derniersResultats.Liste("resultats")){
                var rec=new Etat((IDictionary<string,object>)item);
                var info=String.Join("  ·  ",new[]{rec.Lire("artiste"),rec.Lire("album"),rec.Nombre("duree")>0?Temps(rec.Nombre("duree")):""}.Where(s=>s.Length!=0).Distinct());
                var section=Colonnes(38,13,-1,14,0);
                Placer(section,Badge("note",37));Placer(section,P(Ligne(rec.Lire("titre"),15,Encre,600),Ligne(info,13,Gris)),2);
                var b=Bouton("Écouter",()=>Choisir(rec.Lire("cle")),false,"play");
                if(typeResultat=="Titre"){
                    string cle=rec.Lire("cle"),valeur=rechercheResultat;
                    var ajouter=Lien("Ajouter à la file",()=>OptionLecteur("Ajouter",valeur,cle),"plus");
                    ajouter.Margin=M(0,0,9,0);
                    ajouter.ToolTip="Ajouter ce titre à la fin de la file sans remplacer la lecture.";
                    AutomationProperties.SetHelpText(ajouter,rec.Lire("titre")+" · "+rec.Lire("artiste"));
                    ajoutsFile.Add(ajouter);
                    Placer(section,H(ajouter,b),4);
                }
                else Placer(section,b,4);
                listeResultats.Children.Add(Filet());listeResultats.Children.Add(section);n++;
            }
            if(n==0)listeResultats.Children.Add(T("Aucun résultat disponible. Essayez un autre nom.",14,Gris));
            else listeResultats.Children.Insert(0,T(n+" résultat"+(n>1?"s":"")+" pour « "+rechercheResultat+" »  ·  Écouter remplacera la file de chaque pièce sélectionnée.",13,Gris,500));
            ActualiserAjouts();
        }
        private void Choisir(string cle){
            if(!groupeLecteur&&!etat.Oui("lecteur")){Afficher("Le lecteur est indisponible. Vérifiez la sortie dans Pièces.",true);return;}
            string[] zones=Destinations();
            if(zones.Length==0){Afficher("Choisissez d’abord une sortie dans Pièces.",true);return;}
            string intention=typeResultat+"Salon";
            _=ActionLocale("Ouverture du morceau…",()=>service.Appel("choisir",new {intention,valeur=rechercheResultat,cle,zones,groupe=groupeLecteur},45),r=>{
                if(r.Oui("ok"))defilement.ScrollToTop();
            });
        }
    }
}
