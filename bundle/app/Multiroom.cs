using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private string pieceActive="Salon";
        private readonly HashSet<string> autresPieces=new HashSet<string>(StringComparer.Ordinal);
        private string[] affectationsAffichees=Array.Empty<string>();
        private bool groupeLecteur;

        private IEnumerable<Etat> PiecesDuLecteur(){
            return etat.Liste("pieces").OfType<IDictionary<string,object>>()
                .Select(p=>new Etat(p)).Where(p=>p.Lire("zone").Length>0);
        }
        private Etat Piece(string zone){
            return PiecesDuLecteur().FirstOrDefault(p=>p.Lire("zone")==zone);
        }
        private string[] Destinations(){
            if(Piece(pieceActive)==null)return Array.Empty<string>();
            return new[]{pieceActive}.Concat(PiecesDuLecteur().Select(p=>p.Lire("zone"))
                .Where(autresPieces.Contains)).ToArray();
        }
        private void ValiderDiffusion(){
            // Une sélection ne survit ni au changement de pièce active ni à une réaffectation.
            // Un nouveau lecteur n'est jamais ajouté automatiquement à une diffusion en cours.
            var cle=new[]{pieceActive,etat.Lire("sortie")}.Concat(PiecesDuLecteur()
                .SelectMany(p=>new[]{p.Lire("zone"),p.Lire("cle"),p.Lire("plafond")})).ToArray();
            if(affectationsAffichees.SequenceEqual(cle)&&(!groupeLecteur||etat.Oui("groupe")))return;
            autresPieces.Clear();
            groupeLecteur=false;
            affectationsAffichees=cle;
        }
        private void ToutSelectionner(bool toutes){
            if(occupe||groupeLecteur)return;
            autresPieces.Clear();
            if(toutes&&Piece(pieceActive)!=null)
                foreach(var p in PiecesDuLecteur()){
                    string zone=p.Lire("zone");
                    if(zone!=pieceActive)autresPieces.Add(zone);
                }
            actualiserVue();
        }
        private void BasculerPiece(string zone){
            if(occupe||groupeLecteur||zone==pieceActive||Piece(zone)==null||Piece(pieceActive)==null)return;
            if(!autresPieces.Remove(zone))autresPieces.Add(zone);
            actualiserVue();
        }
        private void ChoisirPiece(string zone){
            if(occupe||groupeLecteur||zone==pieceActive)return;
            if(Piece(zone)==null){Afficher("Associez d’abord un lecteur dans Pièces.",true);return;}
            _=ActionLocale("Vérification du lecteur…",()=>service.Appel("etat",new {adresse,piece=zone},25),r=>{
                if(!r.Oui("ok")||r.Lire("piece")!=zone){
                    if(r.Oui("ok"))Afficher("Cette pièce est indisponible. Vérifiez son association dans Pièces.",true);
                    actualiserVue();
                    return;
                }
                ChangerEtat(r);
            },false);
        }
        private void ChoisirGroupe(bool groupe){
            var zones=Destinations();
            if(occupe||groupe==groupeLecteur||zones.Length<2)return;
            _=ActionLocale("Vérification de la file de lecture…",
                ()=>service.Appel("etat",new {adresse,piece=pieceActive,zones,groupe},35),r=>{
                    if(!r.Oui("ok")||r.Lire("piece")!=pieceActive){
                        if(r.Oui("ok"))Afficher("L’affectation des pièces a changé. Vérifiez la sélection.",true);
                        actualiserVue();
                        return;
                    }
                    groupeLecteur=groupe;
                    ChangerEtat(r);
                    if(groupeLecteur&&!etat.Oui("lecteur"))
                        Afficher(etat.Lire("message").Length>0?etat.Lire("message"):"Vérifiez les membres du groupe dans Music Assistant.",true);
                },false);
        }
        private UIElement SelecteurPiece(){
            var choix=Liste("Pièce active");
            AutomationProperties.SetHelpText(choix,"Changer de pièce laisse la lecture en cours et réinitialise la sélection.");
            var ligne=Ligne("",14,Gris,500);
            var resume=T("",13,Gris);
            var file=new CheckBox{Content=T("File commune Music Assistant",14,Encre,600),
                VerticalContentAlignment=VerticalAlignment.Center,Cursor=System.Windows.Input.Cursors.Hand};
            AutomationProperties.SetName(file,"File commune Music Assistant");
            AutomationProperties.SetHelpText(file,"Nécessite un groupe permanent composé exactement des lecteurs sélectionnés.");
            file.Click+=(s,e)=>ChoisirGroupe(file.IsChecked==true);
            var boutons=new WrapPanel();
            var actualiserBoutons=new List<Action>();
            var defiler=new ScrollViewer{Content=boutons,MaxHeight=152,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,
                HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled};
            var toutes=Lien("Toutes les pièces",()=>ToutSelectionner(true),"check");
            var seule=Lien("Une seule pièce",()=>ToutSelectionner(false),"speaker");
            var panneau=Boite(P(Duo(T("Écouter aussi dans",15,Encre,650),H(toutes,Trou(9),seule)),
                Trou(0,7),defiler,Trou(0,5),file,Trou(0,5),
                T("Pour une file commune, créez un groupe permanent avec exactement ces lecteurs. Sinon, les flux indépendants peuvent être décalés ou limités par Qobuz.",13,Gris)),
                "White",12,15);
            panneau.Margin=M(0,11);
            bool ouvert=false,maj=false;
            var multi=Bouton("Plusieurs pièces",()=>{ouvert=!ouvert;actualiserVue();});
            var label=Ligne("",14,Vert,600);
            multi.Content=H(I("speaker",17),Trou(8),label);
            var barre=Colonnes(-3,12,-4,12,0,9,0);
            Placer(barre,choix);Placer(barre,ligne,2);Placer(barre,multi,4);
            Placer(barre,Lien("Gérer les pièces",()=>Aller(5),"settings"),6);
            choix.SelectionChanged+=(s,e)=>{
                if(!maj&&choix.SelectedItem is string zone)ChoisirPiece(zone);
            };
            string[] precedentes=null;
            actualiserVue+=()=>{
                var pieces=PiecesDuLecteur().ToList();
                var zones=pieces.Select(p=>p.Lire("zone")).ToArray();
                bool plusieurs=autresPieces.Count>0;
                if(zones.Length<2)ouvert=false;
                maj=true;
                if(precedentes!=affectationsAffichees){
                    precedentes=affectationsAffichees;
                    choix.ItemsSource=zones.Length==0?new[]{"Aucune pièce"}:zones;
                    boutons.Children.Clear();
                    actualiserBoutons.Clear();
                    foreach(var piece in pieces){
                        string zone=piece.Lire("zone");
                        if(zone==pieceActive)continue;
                        var contenu=Ligne(zone,14,Encre,600);
                        contenu.MaxWidth=240;
                        var b=Bouton(zone,()=>BasculerPiece(zone));
                        b.Margin=M(0,0,8,7);b.Padding=M(12,7,12,7);b.MinHeight=35;
                        b.ToolTip=zone+"  ·  "+piece.Lire("nom")+"  ·  Plafond "+piece.Lire("plafond")+" %";
                        var coche=I("check",15);var plus=I("plus",15);
                        b.Content=H(plus,coche,Trou(7),contenu,Trou(9),Ligne("Max. "+piece.Lire("plafond")+" %",12,Gris));
                        AutomationProperties.SetHelpText(b,b.ToolTip.ToString());
                        actualiserBoutons.Add(()=>{
                            bool inclus=autresPieces.Contains(zone);
                            b.Background=B(inclus?Menthe:"White");b.BorderBrush=B(inclus?"#73BAA4":Trait);
                            coche.Visibility=inclus?Visibility.Visible:Visibility.Collapsed;
                            plus.Visibility=inclus?Visibility.Collapsed:Visibility.Visible;
                            AutomationProperties.SetItemStatus(b,inclus?"Sélectionnée":"Non sélectionnée");
                        });
                        boutons.Children.Add(b);
                    }
                }
                choix.SelectedItem=zones.Length==0?"Aucune pièce":pieceActive;
                choix.IsEnabled=zones.Length>1&&!groupeLecteur;choix.ToolTip=pieceActive;
                maj=false;
                ligne.Text=plusieurs?String.Join(", ",Destinations()):SortiePiece();ligne.ToolTip=ligne.Text;
                multi.Visibility=zones.Length>1?Visibility.Visible:Visibility.Collapsed;
                label.Text=plusieurs?(autresPieces.Count+1)+" pièces":"Plusieurs pièces";
                multi.Background=B(ouvert||plusieurs?Menthe:"White");
                AutomationProperties.SetItemStatus(multi,ouvert?"Sélection ouverte":"Sélection fermée");
                panneau.Visibility=ouvert?Visibility.Visible:Visibility.Collapsed;
                resume.Text=groupeLecteur?"Chaque pièce garde son plafond. Réglez les volumes dans Music Assistant. Décochez la file commune pour changer de sélection.":
                    "Lecture dans les pièces sélectionnées. La file affichée et le volume concernent uniquement "+pieceActive+".";
                resume.Margin=M(0,9);
                resume.Visibility=plusieurs?Visibility.Visible:Visibility.Collapsed;
                file.IsEnabled=plusieurs;file.IsChecked=groupeLecteur;
                boutons.IsEnabled=!groupeLecteur;
                seule.IsEnabled=plusieurs&&!groupeLecteur;
                toutes.IsEnabled=!groupeLecteur&&autresPieces.Count+1<zones.Length;
                if(ouvert)foreach(var rafraichir in actualiserBoutons)rafraichir();
            };
            return P(barre,panneau,resume);
        }
    }
}
