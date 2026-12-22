using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Media;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private const string ModeleZones="{{ areas() | map('area_name') | list | to_json }}";

        private void ImporterZones(Action<string[]> ajouter){
            if(occupe)return;
            string hote=etat.Lire("adresse");
            bool associe=etat.Oui("profil")&&Services.Adresse(hote);
            var zoneEcran=SystemParameters.WorkArea;
            var fenetre=new Window{
                Owner=this,Title="Importer les pièces  ·  Studio Maison",ShowInTaskbar=false,
                WindowStartupLocation=WindowStartupLocation.CenterOwner,
                Width=Math.Min(690,zoneEcran.Width),Height=Math.Min(690,zoneEcran.Height),
                MinWidth=Math.Min(570,zoneEcran.Width),MinHeight=Math.Min(420,zoneEcran.Height),
                FontFamily=FontFamily,Background=B(Papier),UseLayoutRounding=true
            };
            var page=new DockPanel{Background=B(Papier)};
            var corps=new ScrollViewer{VerticalScrollBarVisibility=ScrollBarVisibility.Auto,
                HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled,Padding=M(24,18,24,16)};
            var aide=T("",13,Gris);
            fenetre.Content=page;
            var annuler=Bouton("Annuler",fenetre.Close);annuler.IsCancel=true;
            var ports=Liste("Port de Home Assistant");
            ports.ItemsSource=new[]{80,8123};ports.SelectedItem=port==8123?8123:80;ports.Width=95;
            string Url()=>associe?"http://"+hote+":"+ports.SelectedItem:"";
            var ouvrir=Lien("Ouvrir Home Assistant",()=>{
                try{service.Ouvrir(Url()+"/_my_redirect/tools_template/");}
                catch{Message("Ouvrez Home Assistant dans votre navigateur.",true);}
            });
            ouvrir.IsEnabled=associe;
            var modele=Champ("Modèle Home Assistant",ModeleZones);
            modele.IsReadOnly=true;modele.FontFamily=new FontFamily("Consolas");modele.FontSize=13;
            modele.GotKeyboardFocus+=(s,e)=>modele.SelectAll();
            var copier=Bouton("Copier le modèle",()=>{
                try{Clipboard.SetText(ModeleZones);Message("Modèle copié. Collez-le dans Home Assistant.");}
                catch{modele.Focus();modele.SelectAll();Message("Utilisez Ctrl+C pour copier le modèle.",true);}
            });
            var texte=Champ("Résultat JSON du modèle","",262144);
            texte.AcceptsReturn=true;texte.TextWrapping=TextWrapping.Wrap;texte.Height=95;
            texte.VerticalScrollBarVisibility=ScrollBarVisibility.Auto;
            var local=P(T("1. Copiez le modèle dans Home Assistant",16,Encre,650),Trou(0,6),
                T("Ouvrez Paramètres → Outils → Modèle et remplacez le contenu de l’éditeur par la ligne ci-dessous.",14,Gris),
                Trou(0,11),modele,Trou(0,9),Commandes(copier,ouvrir),Filet(),
                T("2. Collez le résultat ici",16,Encre,650),Trou(0,5),
                T("Copiez la liste affichée par Home Assistant, par exemple [\"Entrée\", \"Chambre\"].",14,Gris),
                Trou(0,10),texte);
            var secret=new PasswordBox{MaxLength=8192,MinHeight=42,Padding=M(10,8,10,8),Background=Brushes.Transparent,
                FontSize=15,VerticalContentAlignment=VerticalAlignment.Center,BorderThickness=new Thickness(0)};
            AutomationProperties.SetName(secret,"Jeton Home Assistant");
            var cadre=Boite(secret,"White",8,0);cadre.BorderBrush=B("#BACBC5");
            secret.IsKeyboardFocusWithinChanged+=(s,e)=>cadre.BorderBrush=B(secret.IsKeyboardFocusWithin?Vert:"#BACBC5");
            var autoriser=new CheckBox{Foreground=B(Encre),FontSize=14,VerticalContentAlignment=VerticalAlignment.Center};
            void ActualiserAdresse(){
                autoriser.IsChecked=false;
                autoriser.Content=associe?"J’autorise l’envoi du jeton à "+Url()+" pour cet import.":"Associez le serveur au foyer.";
            }
            ports.SelectionChanged+=(s,e)=>ActualiserAdresse();
            ActualiserAdresse();
            var distant=P(T("Accès ponctuel à Home Assistant",16,Encre,650),Trou(0,8),
                T("Dans le profil administrateur, ouvrez Sécurité et créez un jeton d’accès longue durée. Collez uniquement ce jeton. Révoquez-le après l’import.",14,Gris),
                Trou(0,14),Aide("Le jeton circule en HTTP non chiffré. Vérifiez le serveur et utilisez uniquement un réseau privé de confiance. Studio Maison ne conserve pas le jeton.",true),
                Trou(0,16),Etiquette("Jeton Home Assistant",cadre),Trou(0,15),autoriser);
            bool parJeton=false;
            Button sans=null,avec=null,apercu=null;
            StackPanel formulaire=null;
            sans=Bouton("Sans jeton",()=>Methode(false));
            avec=Bouton("Avec jeton",()=>Methode(true));avec.IsEnabled=associe;
            string[] retenues=null;
            var choix=new List<CheckBox>();
            var valider=Bouton("Ajouter la sélection",()=>{
                retenues=choix.Where(c=>c.IsChecked==true).Select(c=>(string)c.Content).ToArray();
                if(retenues.Length>0)fenetre.DialogResult=true;
            },true,"plus");
            apercu=Bouton("Aperçu des pièces",()=>_=Verifier(),true,"arrow");
            var bas=Boite(Duo(aide,H(annuler,Trou(10),apercu,valider)),"White",0,16,false);
            DockPanel.SetDock(bas,Dock.Bottom);page.Children.Add(bas);page.Children.Add(corps);
            formulaire=P(T("Importer les pièces",24,Encre,650),Trou(0,6),
                T("Récupérez les noms du foyer. Vous choisirez les enceintes après l’import.",14,Gris),
                Trou(0,17),Boite(P(Duo(H(sans,Trou(8),avec),H(T("Port",14,Gris),Trou(8),ports)),
                Filet(),local,distant)));
            void Message(string message,bool erreur=false){
                aide.Text=message;aide.Foreground=B(erreur?"#8A431B":Gris);
            }
            void Methode(bool jeton){
                parJeton=jeton;secret.Clear();autoriser.IsChecked=false;
                local.Visibility=jeton?Visibility.Collapsed:Visibility.Visible;
                distant.Visibility=jeton?Visibility.Visible:Visibility.Collapsed;
                sans.Background=B(jeton?"White":Menthe);avec.Background=B(jeton?Menthe:"White");
                sans.BorderBrush=B(jeton?Trait:Vert);avec.BorderBrush=B(jeton?Vert:Trait);
                Message(jeton?"Confirmez l’adresse et le port.":"Le résultat est traité sur ce PC.");
            }
            void AfficherFormulaire(){
                Methode(parJeton);
                valider.Visibility=Visibility.Collapsed;apercu.Visibility=Visibility.Visible;
                corps.Content=formulaire;corps.ScrollToTop();
            }
            void Selection(string[] zones){
                var lignes=P();
                choix.Clear();
                int nombre=0;
                void Ajuster(int variation){
                    nombre+=variation;valider.IsEnabled=nombre>0;
                    Message(nombre==0?"Cochez les pièces à ajouter.":nombre==1?"1 pièce sélectionnée":nombre+" pièces sélectionnées");
                }
                foreach(string nomZone in zones){
                    var caseZone=new CheckBox{Content=nomZone,Foreground=B(Encre),FontSize=15,
                        VerticalContentAlignment=VerticalAlignment.Center,Padding=M(9,4,0,4),Margin=M(2,3,2,3)};
                    caseZone.Checked+=(s,e)=>Ajuster(1);caseZone.Unchecked+=(s,e)=>Ajuster(-1);
                    choix.Add(caseZone);lignes.Children.Add(caseZone);
                }
                Ajuster(0);
                var retour=Lien("Retour",AfficherFormulaire,"back");
                var tous=Lien("Tout sélectionner",()=>choix.ForEach(c=>c.IsChecked=true),"check");
                var aucun=Lien("Tout désélectionner",()=>choix.ForEach(c=>c.IsChecked=false),"minus");
                corps.Content=P(Duo(T("Choisir les pièces",24,Encre,650),retour),Trou(0,8),
                    T("Les noms déjà présents sont conservés. Vous pourrez modifier les nouveaux noms avant d’enregistrer.",14,Gris),
                    Trou(0,15),Boite(P(Commandes(tous,aucun),Filet(),lignes)));
                corps.ScrollToTop();
                apercu.Visibility=Visibility.Collapsed;valider.Visibility=Visibility.Visible;
            }
            async Task Verifier(){
                if(!apercu.IsEnabled)return;
                if(parJeton){
                    if(!associe||etat.Lire("adresse")!=hote){Message("Le serveur a changé. Rouvrez l’import.",true);return;}
                    if(autoriser.IsChecked!=true){Message("Confirmez l’adresse du serveur avant l’envoi.",true);return;}
                    using(var cle=secret.SecurePassword){
                        if(cle.Length==0){Message("Collez votre jeton personnel.",true);secret.Focus();return;}
                    }
                }else if(String.IsNullOrWhiteSpace(texte.Text)){Message("Collez le résultat du modèle.",true);texte.Focus();return;}
                formulaire.IsEnabled=apercu.IsEnabled=false;
                Message("Lecture des pièces…");
                try{
                    var lecture=service.Appel("importer_zones",new {adresse=hote,port=(int)ports.SelectedItem,
                        par_jeton=parJeton,saisie=parJeton?secret.Password.Trim():texte.Text.Trim()},25);
                    secret.Clear();autoriser.IsChecked=false;
                    var r=await lecture;
                    if(!fenetre.IsVisible)return;
                    if(!r.Oui("ok")){Message(r.Lire("message"),true);return;}
                    var zones=r.Liste("zones").OfType<string>().ToArray();
                    if(zones.Length==0){Message("Aucune pièce trouvée dans Home Assistant.",true);return;}
                    Selection(zones);
                }catch{Message("Import impossible. Vérifiez le modèle ou le serveur.",true);}
                finally{secret.Clear();formulaire.IsEnabled=apercu.IsEnabled=true;}
            }
            fenetre.Closed+=(s,e)=>{secret.Clear();texte.Clear();};
            AfficherFormulaire();
            if(fenetre.ShowDialog()==true&&retenues!=null)ajouter(retenues);
        }
    }
}
