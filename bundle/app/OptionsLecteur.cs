using System;
using System.Globalization;
using System.Linq;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Media;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private bool SelectionIndividuelle(){
            return !groupeLecteur&&!etat.Oui("groupe")&&autresPieces.Count==0&&Piece(pieceActive)!=null;
        }

        private void OptionLecteur(string operation,string valeur="",string cle=null){
            if(occupe)return;
            if(!SelectionIndividuelle()){
                Afficher("Sélectionnez une seule pièce pour utiliser cette commande.",true);return;
            }
            if(!etat.Oui("lecteur")&&operation!="AnnulerMinuterie"){
                Afficher("Vérifiez la disponibilité du lecteur dans Pièces.",true);return;
            }
            string zone=pieceActive;
            string titre=etat.Lire("titre"),artiste=etat.Lire("artiste");
            var affectations=affectationsAffichees;
            if(operation=="Favori"&&!Confirmer("Ajouter « "+titre+" » aux favoris de Music Assistant ? Selon vos réglages de synchronisation, votre bibliothèque Qobuz pourra aussi être modifiée."))return;
            if(operation=="Transferer"){
                if(valeur==zone||Piece(valeur)==null){
                    Afficher("Choisissez une autre pièce pour poursuivre la lecture.",true);return;
                }
                string effet=etat.Oui("transfert_en_cours")
                    ?"La file de destination sera remplacée, même si un titre y joue déjà."
                    :"La file de destination sera remplacée si le lecteur est au repos ou en pause.";
                if(!Confirmer("Transférer la file de « "+zone+" » vers « "+valeur+" » ? La lecture quittera la pièce de départ. "+effet))return;
            }
            // Une actualisation du foyer peut se produire pendant une confirmation.
            if(!SelectionIndividuelle()||affectations!=affectationsAffichees||zone!=pieceActive||
               (operation=="Favori"&&(titre!=etat.Lire("titre")||artiste!=etat.Lire("artiste")))){
                Afficher("La lecture a changé. Vérifiez le titre et la pièce avant de réessayer.",true);return;
            }
            _=ActionLocale("Envoi de la commande à "+zone+"…",()=>
                service.Appel("option",new {zone,operation,valeur,cle},45));
        }

        private UIElement OptionsLecture(){
            var resume=Ligne("",13,Gris);
            var fleche=I("right",17);
            fleche.RenderTransformOrigin=new Point(.5,.5);
            bool ouvert=false;
            var ouvrir=Bouton("Options de lecture",()=>{ouvert=!ouvert;actualiserVue();});
            ouvrir.BorderThickness=new Thickness(0);ouvrir.Padding=M(5,2,5,2);ouvrir.MinHeight=34;
            ouvrir.HorizontalContentAlignment=HorizontalAlignment.Stretch;
            var barre=Colonnes(0,14,-1,12,0);
            Placer(barre,H(I("settings",18),Trou(10),T("Options de lecture",15,Encre,650)));
            resume.TextAlignment=TextAlignment.Right;
            Placer(barre,resume,2);Placer(barre,fleche,4);
            ouvrir.Content=barre;

            Button Mode(string texte,string operation,Func<bool> actif){
                var b=Bouton(texte,()=>OptionLecteur(operation));
                b.Padding=M(12,6,12,6);b.MinHeight=34;
                actualiserVue+=()=>{
                    bool selection=actif();
                    b.Background=B(selection?Menthe:"White");
                    b.BorderBrush=B(selection?"#72B9A5":Trait);
                    b.Foreground=B(selection?Vert:Encre);
                    AutomationProperties.SetItemStatus(b,selection?"Actif":"");
                };
                return b;
            }
            var ordre=Mode("Dans l’ordre","Ordre",()=>etat.Lire("aleatoire")!=""&&!etat.Oui("aleatoire"));
            var melanger=Mode("Aléatoire","Aleatoire",()=>etat.Oui("aleatoire"));
            var sans=Mode("Aucune","FinRepetition",()=>etat.Lire("repetition")=="off");
            var titre=Mode("Ce titre","RepeterTitre",()=>etat.Lire("repetition")=="one");
            var file=Mode("Toute la file","RepeterFile",()=>etat.Lire("repetition")=="all");
            var couper=Bouton("Couper le son",()=>OptionLecteur("Muet"));
            var retablir=Bouton("Rétablir le son",()=>OptionLecteur("Son"));
            var info=Lien("Détails du titre",()=>OptionLecteur("Info"),"info");
            var favori=Bouton("Ajouter aux favoris",()=>OptionLecteur("Favori"),false,"plus");
            var etatSon=T("",13,Gris);
            var modes=P(
                Duo(T("Ordre de lecture",14,Encre,600),H(ordre,Trou(7),melanger)),
                Trou(0,10),Duo(T("Répétition",14,Encre,600),H(sans,Trou(7),titre,Trou(7),file)),
                Trou(0,10),Duo(P(T("Son",14,Encre,600),etatSon),H(couper,Trou(7),retablir)),
                Trou(0,10),Duo(T("Titre en cours",14,Encre,600),H(info,Trou(7),favori)));

            var minutes=Champ("Durée en minutes","30",3);minutes.Width=64;
            var delai=T("",13,Gris);
            var programmer=Bouton("Programmer",()=>{
                if(!int.TryParse(minutes.Text.Trim(),NumberStyles.None,CultureInfo.InvariantCulture,out int n)||n<1||n>180){
                    Afficher("Indiquez une durée de 1 à 180 minutes.",true);
                    minutes.Focus();minutes.SelectAll();return;
                }
                OptionLecteur("Minuterie",n.ToString(CultureInfo.InvariantCulture));
            });
            var annuler=Bouton("Annuler",()=>OptionLecteur("AnnulerMinuterie"));
            AutomationProperties.SetName(annuler,"Annuler la minuterie");
            var minuterie=Duo(P(T("Minuterie d’arrêt",14,Encre,600),delai),
                H(minutes,Trou(6),T("min",13,Gris),Trou(10),programmer,Trou(7),annuler));
            var destination=Liste("Pièce de destination");
            var transferer=Bouton("Transférer",()=>OptionLecteur("Transferer",destination.SelectedItem as string),false,"arrow");
            var aide=T("",13,Gris);
            var transfert=Colonnes(-3,12,-3,9,0);
            Placer(transfert,P(T("Transférer la lecture",14,Encre,600),aide));
            Placer(transfert,destination,2);Placer(transfert,transferer,4);
            void ValiderDestination(){
                transferer.IsEnabled=destination.SelectedIndex>0&&etat.Oui("lecteur")&&etat.Lire("lecture")=="playing";
            }
            destination.SelectionChanged+=(s,e)=>ValiderDestination();
            var details=P(Filet(),modes,Filet(),minuterie,Trou(0,12),transfert,Trou(0,6));
            details.Margin=M(6,0,6,0);
            var carte=Boite(P(ouvrir,details),"White",12,11);
            carte.Margin=M(0,13,0,0);
            string[] precedentes=null;
            actualiserVue+=()=>{
                bool unique=SelectionIndividuelle();
                carte.Visibility=unique?Visibility.Visible:Visibility.Collapsed;
                if(!unique){ouvert=false;return;}
                if(precedentes!=affectationsAffichees){
                    precedentes=affectationsAffichees;
                    var autres=PiecesDuLecteur().Select(p=>p.Lire("zone")).Where(z=>z!=pieceActive).ToArray();
                    destination.ItemsSource=new[]{autres.Length==0?"Aucune autre pièce":"Choisir la pièce"}.Concat(autres);
                    destination.SelectedIndex=0;
                    minutes.Text="30";
                }
                bool actif=etat.Oui("lecteur");
                int reste=(int)etat.Nombre("minuterie");
                string repetition=etat.Lire("repetition");
                var indications=new[]{pieceActive,etat.Oui("muet")?"Son coupé":"",
                    etat.Oui("aleatoire")?"Aléatoire":"",repetition=="all"?"File en boucle":repetition=="one"?"Titre en boucle":"",
                    reste>0?"Arrêt dans "+reste+" min":""};
                resume.Text=actif?String.Join("  ·  ",indications.Where(s=>s.Length>0)):"Lecteur indisponible";
                resume.ToolTip=resume.Text;
                details.Visibility=ouvert?Visibility.Visible:Visibility.Collapsed;
                fleche.RenderTransform=new RotateTransform(ouvert?90:0);
                AutomationProperties.SetItemStatus(ouvrir,ouvert?"Ouvert":"Fermé");
                modes.IsEnabled=actif;
                info.IsEnabled=favori.IsEnabled=etat.Lire("titre").Length>0;
                etatSon.Text=etat.Oui("muet")?"Son coupé":etat.Nombre("volume")==0?"Niveau à zéro. Utilisez + pour le remonter.":"";
                delai.Text=!etat.Oui("relais")?"Démarrez le relais.":reste>0?"Arrêt dans "+reste+" min":"De 1 à 180 minutes";
                programmer.IsEnabled=minutes.IsEnabled=etat.Oui("relais")&&actif;
                annuler.IsEnabled=reste>0;
                bool possible=destination.Items.Count>1&&actif&&etat.Lire("lecture")=="playing";
                destination.IsEnabled=possible;
                aide.Text=destination.Items.Count<2?"Ajoutez une autre pièce.":possible?"Remplace la file de destination.":"Lancez un titre pour le transférer.";
                ValiderDestination();
            };
            return carte;
        }
    }
}
