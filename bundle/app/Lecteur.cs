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
        private string Sortie() {
            string s=etat.Lire("sortie");
            return s.Length==0?(etat.Oui("natif")?"Sortie autonome":"Lecteur Web"):s.Replace("portaudio:directsound:","");
        }
        private string Phase() {
            string phase=etat.Lire("etat");
            return phase.Length==0?"En attente":Char.ToUpperInvariant(phase[0])+phase.Substring(1);
        }
        private static string Temps(double sec){
            var t=TimeSpan.FromSeconds(Math.Max(0,Math.Min(31536000,sec)));
            return (int)t.TotalMinutes+":"+t.Seconds.ToString("00");
        }
        private void Envoyer(string intention,string valeur="") {
            if(occupe)return;
            _=ActionLocale("Envoi de la commande au lecteur…",()=>service.Appel("commande",new {intention,valeur}),
                r=>{if(r.Oui("ok"))Effacer();});
        }
        private void Jouer() {
            switch(etat.Lire("lecture")){
                case "playing":Envoyer("PauseSalon");break;
                case "paused":Envoyer("ReprendreSalon");break;
                default:
                    if(!etat.Oui("lecteur")){etape=etat.Oui("profil")?4:0;Aller(2);}
                    else if(etat.Lire("titre").Length>0){
                        texteRecherche=etat.Lire("titre").Split('(')[0].Trim();
                        categorie="TitreSalon";Aller(1);Rechercher();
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
            var avant=Picto("Morceau précédent","prev",()=>Envoyer("PrecedentSalon"),36,true);
            var lecture=Picto("Lecture","play",Jouer,46,true);
            lecture.Background=B("#B4F7D6");lecture.Margin=M(5,0,5);
            var suite=Picto("Morceau suivant","next",()=>Envoyer("SuivantSalon"),36,true);
            var stop=Picto("Arrêter la musique","stop",()=>Envoyer("ArreterSalon"),34,true);
            var moins=Picto("Baisser le volume","minus",()=>Envoyer("VolumeSalon",Math.Max(0,(int)etat.Nombre("volume")-1).ToString()),30,true);
            var plus=Picto("Monter le volume","plus",()=>Envoyer("VolumeSalon",Math.Min(5,(int)etat.Nombre("volume")+1).ToString()),30,true);
            var volume=H(I("volume",19,"#E2F8EF"),Trou(7),moins,niveau,plus);volume.ToolTip="Plafond du lecteur à 5 %";
            var ligne=Duo(H(avant,lecture,suite,Trou(4),stop),volume,8);
            var barre=Colonnes(-1,-1);barre.Height=4;barre.Background=B("#3B7168");
            var lu=Boite(null,"#ABF2D1",3,0,false);Placer(barre,lu);
            var pile=P(Duo(H(I("marque",16,"#A6F3D0"),Trou(8),tag),horodatage),Trou(0,compact?7:13),morceau,Trou(0,3),artiste,Trou(0,compact?10:17),barre,Trou(0,compact?9:15),ligne);
            pile.VerticalAlignment=VerticalAlignment.Center;Placer(g,pile,2);
            var carte=Boite(g,"#064B41",18,compact?20:26,false);
            carte.Background=new LinearGradientBrush(Color.FromRgb(8,53,49),Color.FromRgb(0,100,81),24);
            actualiserVue+=()=>{
                bool actif=etat.Oui("lecteur");
                string lectureEtat=etat.Lire("lecture");
                bool enCours=lectureEtat=="playing", enPause=lectureEtat=="paused";
                tag.Text=(!actif?"Lecteur indisponible":enCours?"En lecture":enPause?"En pause":"Au repos")+"   ·   "+(etat.Oui("natif")?"Sendspin":"Lecteur Web");
                morceau.Text=etat.Lire("titre").Length>0?etat.Lire("titre"):actif?"Choisissez votre musique":"Connectez votre lecteur";
                morceau.ToolTip=morceau.Text;
                artiste.Text=String.Join("  ·  ",new[]{etat.Lire("artiste"),etat.Lire("album")}.Where(s=>s.Length>0));
                if(artiste.Text.Length==0)artiste.Text=actif?Sortie():"Terminez la configuration du foyer pour écouter Qobuz.";
                artiste.ToolTip=artiste.Text;
                int v=(int)etat.Nombre("volume",-1);
                niveau.Text=v<0?"—":v+" %";
                moins.IsEnabled=actif&&v>0;plus.IsEnabled=actif&&v>=0&&v<5;
                lecture.Content=I(enCours?"pause":"play",21,"#073D34");
                lecture.ToolTip=enCours?"Pause":enPause?"Reprendre":"Choisir une musique";
                AutomationProperties.SetName(lecture,lecture.ToolTip.ToString());
                avant.IsEnabled=suite.IsEnabled=stop.IsEnabled=actif&&(enCours||enPause);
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
                Composant("speaker","Sortie audio",Sortie,()=>etat.Oui("lecteur"),()=>etat.Oui("lecteur")?"Disponible":"Indisponible"),
                Composant("mic","Alexa",()=>etat.Oui("natif")?"Studio Maison  ·  Salon":"Studio Maison",()=>etat.Oui("connecte"),Phase,false)
            ),"White",15,21);
        }
        private UIElement Accueil(){
            var boutons=Colonnes(-1,12,-1,12,-1);
            Placer(boutons,Bouton("Chercher sur Qobuz",()=>Aller(1),true,"search"));
            Placer(boutons,Bouton("Music Assistant",()=>AccueilMA(false),false,"open"),2);
            Placer(boutons,Bouton("Console Alexa",ConsoleAlexa,false,"open"),4);
            return P(CarteLecture(),Trou(0,16),boutons,Trou(0,19),EtatSysteme());
        }
        private StackPanel listeResultats;
        private ComboBox typeRecherche;
        private TextBox recherche;
        private static readonly string[] Categories={"TitreSalon","ArtisteSalon","AlbumSalon","PlaylistSalon"};
        private UIElement Lecteur(){
            var g=Colonnes(122,10,-1,10,0);
            typeRecherche=Liste("Catégorie de recherche");
            typeRecherche.ItemsSource=new[]{"Titre","Artiste","Album","Playlist"};
            typeRecherche.SelectedIndex=Math.Max(0,Array.IndexOf(Categories,categorie));
            typeRecherche.SelectionChanged+=(s,e)=>{if(typeRecherche.SelectedIndex>=0)categorie=Categories[typeRecherche.SelectedIndex];};
            recherche=Champ("Titre, artiste ou album",texteRecherche);
            recherche.TextChanged+=(s,e)=>texteRecherche=recherche.Text;
            recherche.KeyDown+=(s,e)=>{if(e.Key==Key.Enter){e.Handled=true;Rechercher();}};
            Placer(g,typeRecherche);Placer(g,recherche,2);Placer(g,Bouton("Rechercher",Rechercher,true,"search"),4);
            listeResultats=P();Resultats();
            return P(CarteLecture(true),Trou(0,18),Boite(P(T("Rechercher sur Qobuz",19,Encre,650),Trou(0,6),
                T("Choisissez une catégorie, puis saisissez un nom ou un titre.",14,Gris),Trou(0,15),g,Trou(0,15),listeResultats)));
        }
        private void Rechercher(){
            if(String.IsNullOrWhiteSpace(texteRecherche)) {Afficher("Saisissez un nom ou un titre.",true);recherche.Focus();return;}
            if(!etat.Oui("qobuz")) { Afficher("Connectez d’abord Qobuz dans la rubrique Installation.",true);return; }
            string intention=categorie,valeur=texteRecherche.Trim();
            _=ActionLocale("Recherche sur Qobuz…",()=>service.Appel("rechercher",new {intention,valeur}),r=>{
                derniersResultats=r;typeResultat=intention;rechercheResultat=valeur;
                if(r.Oui("ok"))Effacer();Resultats();
            },false);
        }
        private void Resultats(){
            listeResultats.Children.Clear();
            if(derniersResultats==null) {
                listeResultats.Children.Add(Aide("La lecture d’un résultat remplace la file de ce PC. Le volume du lecteur est limité à 5 %."));
                return;
            }
            if(!derniersResultats.Oui("ok"))return;
            int n=0;
            foreach(object item in derniersResultats.Liste("resultats")){
                var rec=new Etat((IDictionary<string,object>)item);
                var info=String.Join("  ·  ",new[]{rec.Lire("artiste"),rec.Lire("album"),rec.Nombre("duree")>0?Temps(rec.Nombre("duree")):""}.Where(s=>s.Length!=0).Distinct());
                var section=Colonnes(38,13,-1,14,0);
                Placer(section,Badge("note",37));Placer(section,P(Ligne(rec.Lire("titre"),15,Encre,600),Ligne(info,13,Gris)),2);
                var b=Bouton("Écouter",()=>Choisir(rec.Lire("cle")),false,"play");Placer(section,b,4);
                listeResultats.Children.Add(Filet());listeResultats.Children.Add(section);n++;
            }
            if(n==0)listeResultats.Children.Add(T("Aucun résultat disponible. Essayez un autre nom.",14,Gris));
            else listeResultats.Children.Insert(0,T(n+" résultat"+(n>1?"s":"")+" pour « "+rechercheResultat+" »  ·  Écouter remplacera la file.",13,Gris,500));
        }
        private void Choisir(string cle){
            if(!etat.Oui("lecteur")){Afficher("Le lecteur est indisponible. Vérifiez la sortie dans Réglages.",true);return;}
            _=ActionLocale("Ouverture du morceau…",()=>service.Appel("choisir",new {intention=typeResultat,valeur=rechercheResultat,cle}),r=>{
                if(r.Oui("ok"))defilement.ScrollToTop();
            });
        }
    }
}
