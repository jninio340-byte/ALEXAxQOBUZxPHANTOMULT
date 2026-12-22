using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Threading;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau : Window
    {
        private readonly Services service;
        private readonly DispatcherTimer horloge = new DispatcherTimer{ Interval = TimeSpan.FromSeconds(7) };
        private Etat etat=new Etat(), machine=new Etat(), lancement=new Etat();
        private string nom,adresse="",skill="",categorie="Titre",texteRecherche="";
        private int port=80,vue=-1,etape;
        private readonly Button[] menu=new Button[13];
        private readonly string[] pages={"Tableau de bord","Lecteur Qobuz","Installation","Réglages","Diagnostic","Pièces","Tunnel Alexa","Commandes Alexa","Conversation","Raccourcis","Écoute locale","Gestion Alexa","Alexa Smart Home"};
        private readonly string[] symboles={"grid","note","install","settings","pulse","speaker","cloud","mic","discussion","flash","ecoute","skill","maison"};
        private DateTime prochainInventaire;
        private int disponibles;
        private readonly ContentControl corps=new ContentControl{HorizontalContentAlignment=HorizontalAlignment.Stretch};
        private readonly ContentControl avis=new ContentControl{HorizontalContentAlignment=HorizontalAlignment.Stretch};
        private readonly ScrollViewer defilement=new ScrollViewer{VerticalScrollBarVisibility=ScrollBarVisibility.Auto,HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled};
        private readonly TextBlock nomFoyer=Ligne("",15,"White",600);
        private readonly TextBlock titre=T("",30,Encre,700);
        private readonly TextBlock sousTitre=T("",14,Gris);
        private readonly TextBlock etatEntete=T("Vérification…",13,Vert,600);
        private readonly Border signal = new Border{Width=8,Height=8,CornerRadius=new CornerRadius(8),Background=B(Vert)};
        private Border pastille;
        private Grid surface;
        private Button actualiser;
        private bool occupe, lectureEtat, ferme;
        private bool bilanAutomatique;
        private DateTime debutAttente;
        private int versionEtat;
        private Action actualiserVue=()=>{};
        private Etat derniersResultats;
        private string typeResultat,rechercheResultat;
        private readonly string[] descriptions={
            "Vos services et la musique en cours dans le foyer.",
            "Choisissez où écouter la musique de votre catalogue.",
            "Préparez chaque appareil et connectez vos comptes.",
            "Personnalisez ce foyer et son démarrage sous Windows.",
            "Vérifiez les composants et les connexions de ce PC.",
            "Associez les lecteurs de Music Assistant et réglez le volume maximal.",
            "Choisissez comment Alexa rejoint le relais de ce foyer.",
            "Choisissez les pièces à commander en français avec Alexa.",
            "Réglez les échanges avec Studio Maison et associez vos Echo.",
            "Donnez une phrase courte à vos commandes préférées.",
            "Détectez le mot « Alexa » avec le microphone de ce PC.",
            "Vérifiez votre compte développeur et votre skill Studio Maison.",
            "Préparez vos scripts Home Assistant et leur découverte par Alexa."
        };
        internal Bureau(Services moteur) {
            service=moteur;nom=service.Nom();nomFoyer.Text=nom;
            Title="Studio Maison";WindowStartupLocation=WindowStartupLocation.CenterScreen;
            MinWidth=915;MinHeight=635;Width=1144;Height=830;
            Width=Math.Min(Width,SystemParameters.WorkArea.Width);Height=Math.Min(Height,SystemParameters.WorkArea.Height);
            FontFamily=new FontFamily("Segoe UI");FontSize=14;Background=B(Papier);
            UseLayoutRounding=true;TextOptions.SetTextFormattingMode(this,TextFormattingMode.Display);
            var app=Colonnes(222,-1);app.Background=B(Papier);Placer(app,Navigation());
            var main=new Grid();main.RowDefinitions.Add(new RowDefinition{Height=GridLength.Auto});
            main.RowDefinitions.Add(new RowDefinition{Height=GridLength.Auto});main.RowDefinitions.Add(new RowDefinition());
            actualiser=Picto("Actualiser","refresh",async()=>await Rafraichir(true));
            pastille=Boite(H(signal,Trou(8),etatEntete),Menthe,23,11,false);
            var haut=Duo(P(titre,Trou(0,4),sousTitre),H(pastille,Trou(12),actualiser));
            haut.Margin=M(33,26,34,22);Placer(main,haut);
            avis.Margin=M(33,0,34,14);avis.Visibility=Visibility.Collapsed;Placer(main,avis,0,1);
            surface=new Grid{Margin=M(33,0,33,19)};surface.Children.Add(corps);
            defilement.Content=surface;Placer(main,defilement,0,2);Placer(app,main,1);
            Content=app;
            titre.Text="Studio Maison";sousTitre.Text="Lecture de la configuration du PC…";
            corps.Content=Boite(P(T("Ouverture du foyer",20,Encre,650),Trou(0,14),new ProgressBar{IsIndeterminate=true,Height=4,Foreground=B(Vert)}));
            Loaded+=async(s,e)=>{
                var t=service.Windows("Demarrage");
                await Rafraichir(false);
                lancement=await t;
                if(ferme)return;
                if(vue<0) Aller(!etat.Oui("profil")?2:
                    Environment.GetCommandLineArgs().Contains("--smart-home")?12:0);
                else actualiserVue();
                horloge.Start();
            };
            Closing+=(s,e)=>{
                if(occupe){e.Cancel=true;MessageBox.Show(this,"Une opération est en cours. Attendez la fin avant de fermer l’application.","Studio Maison");}
                else if(!QuitterPieces())e.Cancel=true;
            };
            Closed+=(s,e)=>{ferme=true;horloge.Stop();};
            horloge.Tick+=async(s,e)=>{
                if(vue==2 && etape==1 && DateTime.UtcNow<attenteVM)await AttendreServeur();
                else if(WindowState!=WindowState.Minimized && (vue!=2 || etape>=4))await Rafraichir(false);
            };
        }
        private UIElement Navigation(){
            var rail=new DockPanel{Background=B("#0E302D"),LastChildFill=true};
            var marque=H(Badge("marque",38,"#ACF4D6","#093C34"),Trou(11),T("Studio Maison",19,"White",700));
            marque.Margin=M(18,20,12,16);
            var entete=P(marque);DockPanel.SetDock(entete,Dock.Top);rail.Children.Add(entete);
            var ident=Colonnes(21,11,-1,18);
            Placer(ident,I("home",20,"#A6DCCC"));Placer(ident,P(T("Foyer actif",12,"#ACCDC4"),nomFoyer),2);Placer(ident,I("right",15,"#CBEBE0"),3);
            var foyer=Bouton("Modifier le foyer",()=>Aller(3));foyer.HorizontalContentAlignment=HorizontalAlignment.Stretch;
            foyer.Padding=M(13,11,11,11);foyer.Background=B("#1D433D");foyer.BorderBrush=B("#31554F");foyer.Content=ident;
            foyer.Margin=M(15,0,15,12);entete.Children.Add(foyer);
            var bas=P();bas.Margin=M(16,0,16,19);DockPanel.SetDock(bas,Dock.Bottom);rail.Children.Add(bas);
            bas.Children.Add(VoyantMicro());
            var aide=Bouton("Guide du foyer",()=>Guide());
            aide.Content=H(I("book",18,"#B2D6CC"),Trou(11),Ligne("Guide du foyer",14,"#E1F1EB",500));
            aide.HorizontalContentAlignment=HorizontalAlignment.Left;aide.Background=Brushes.Transparent;aide.BorderThickness=new Thickness(0);
            aide.Padding=M(12,9,10,9);bas.Children.Add(aide);
            bas.Children.Add(new Border{Height=1,Background=B("#31554E"),Margin=M(3,14,3,14)});
            var local=H(I("pc",16,"#9ABFB6"),Trou(9),T("Windows  ·  1.5",12,"#B4D1C9"));local.Margin=M(11,0,0,0);bas.Children.Add(local);
            var nav=P();nav.Margin=M(13,0,10,0);
            foreach(int i in new[]{0,1,5,7,8,9,12,10,2,11,6,3,4}){
                if(i==7||i==2)nav.Children.Add(new Border{Height=1,Background=B("#31554E"),Margin=M(9,6,10,7)});
                int idx=i;var b=Bouton(pages[i],()=>Aller(idx));b.Padding=M(11,7,4,7);b.MinHeight=34;b.Margin=M(0,0,0,2);
                b.HorizontalContentAlignment=HorizontalAlignment.Left;b.BorderThickness=new Thickness(0);menu[i]=b;nav.Children.Add(b);
            }
            rail.Children.Add(new ScrollViewer{Content=nav,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled});ColorerMenu();return rail;
        }
        private void ColorerMenu(){
            for(int i=0;i<menu.Length;i++) {
                bool ici=i==vue;var couleur=ici?"#0B392F":"#D7E8E3";
                menu[i].Background=ici?B("#B1F1D9"):Brushes.Transparent;
                var ligne=H(I(symboles[i],20,couleur),Trou(10),Ligne(pages[i],14,couleur,ici?650:500));
                if(i==5&&disponibles>0){
                    ligne.Children.Add(Trou(10));
                    var nombre=Boite(T("+"+disponibles,12,"#073D34",650),"#BCF0D8",10,3,false);
                    nombre.ToolTip="Lecteurs réseau disponibles sans affectation";
                    ligne.Children.Add(nombre);
                }
                menu[i].Content=ligne;
            }
        }
        private bool QuitterPieces(){
            if(vue==5&&modificationsPieces)return Confirmer("Des modifications de pièces ne sont pas enregistrées. Les abandonner ?");
            if(vue==8&&modificationsConversation){
                if(!Confirmer("Les réglages de conversation ont changé. Quitter sans les enregistrer ?"))return false;
                modificationsConversation=false;
            }
            if(vue==9&&modificationsRaccourcis){
                if(!Confirmer("Un raccourci est en cours de modification. Quitter sans l’enregistrer ?"))return false;
                modificationsRaccourcis=false;
            }
            return true;
        }
        private void Aller(int page,bool conserver=false){
            if(occupe||!QuitterPieces())return;
            if(vue==5)prochainInventaire=DateTime.MinValue;
            vue=page;ColorerMenu();titre.Text=pages[page];sousTitre.Text=descriptions[page];
            if(!conserver)Effacer();
            actualiserVue=()=>{};
            switch(page){
                case 0:corps.Content=Accueil();break;
                case 1:corps.Content=Lecteur();break;
                case 2:corps.Content=Assistant();break;
                case 3:corps.Content=Reglages();break;
                case 4:corps.Content=Diagnostic();break;
                case 5:corps.Content=Pieces();break;
                case 6:corps.Content=Tunnel();break;
                case 7:corps.Content=CommandesAlexa();break;
                case 8:corps.Content=Conversation();break;
                case 9:corps.Content=Raccourcis();break;
                case 10:corps.Content=EcouteLocale();break;
                case 11:corps.Content=InstallationAlexa();break;
                case 12:corps.Content=SmartHome();break;
            }
            actualiserVue();defilement.ScrollToTop();
            if(page==2&&etape==5)PrevoirBilan();
        }
        private void Afficher(string texte,bool erreur=false,bool patienter=false){
            if(String.IsNullOrWhiteSpace(texte)){Effacer();return;}
            var contenu=Duo(T(texte,14,erreur?"#863D14":"#185045",500),patienter?(UIElement)new ProgressBar{IsIndeterminate=true,Width=86,Height=5,Foreground=B(Vert)}:Lien("Fermer",Effacer,"check"));
            avis.Content=Boite(contenu,erreur?"#FFE9D9":"#DEF3EB",9,10,false);
            avis.Visibility=Visibility.Visible;
        }
        private void Effacer(){avis.Visibility=Visibility.Collapsed;avis.Content=null;}
        private void Ouvrir(string cible) {
            try {service.Ouvrir(cible);} catch {Afficher("Windows n’a pas pu ouvrir ce lien. Vérifiez votre navigateur par défaut.",true);}
        }
        private void Guide(){
            var boite=new Window{Title="Guide du foyer  ·  Studio Maison",Owner=this,Width=655,Height=645,
                WindowStartupLocation=WindowStartupLocation.CenterOwner,Background=Brushes.White};
            var cont=P(T("Utiliser Studio Maison",25,Encre,650),Trou(0,18),
                Presentation("install","Nouveau foyer","Suivez les six étapes de la rubrique Installation. Chaque logement conserve son PC, ses appareils et ses propres comptes."),
                Filet(),Presentation("skill","Installer la skill","Dans Installation → Alexa, connectez le compte Amazon du foyer puis choisissez Installer la skill. Gestion Alexa permet de vérifier les autorisations, réparer le modèle ou désactiver la skill de développement."),
                Filet(),Presentation("maison","Commander sans ouvrir la skill","Dans Alexa Smart Home, sélectionnez les scripts Home Assistant à créer. Exposez-les ensuite à Alexa. Pour une routine personnelle, ouvrez Raccourcis et choisissez Préparer une routine."),
                Filet(),Presentation("speaker","Organiser le foyer","Ouvrez Pièces pour ajouter ou importer vos pièces depuis Home Assistant. Affectez à chacune un lecteur de Music Assistant. Le plafond vaut 5 % par défaut."),
                Filet(),Presentation("note","Écouter Qobuz","Dans Lecteur Qobuz, choisissez une ou plusieurs pièces. Écouter remplace les files sélectionnées. Pour partager une file, sélectionnez les membres exacts d’un groupe permanent Music Assistant."),
                Filet(),Presentation("mic","Commander depuis Alexa","Dites « Alexa, Studio Maison », puis une phrase proposée. Dans Conversation, vous pouvez enchaîner les demandes tant qu’Alexa écoute et choisir la pièce de chaque Echo."),
                Filet(),Presentation("flash","Personnaliser les commandes","Créez un raccourci, arrêtez le relais et synchronisez vos pièces dans Commandes Alexa. Relancez le relais, puis cliquez sur Tester les phrases."),
                Filet(),Presentation("ecoute","Parler pendant la musique","Conversation peut suspendre ou atténuer la musique à l’ouverture de la skill. Pour les autres demandes, Écoute locale propose une détection séparée avec le micro du PC, sur activation manuelle."),
                Filet(),Presentation("settings","Options de lecture","Dans une seule pièce, vous pouvez ajouter un titre à la file, régler la répétition, programmer un arrêt ou transférer la musique vers un lecteur libre. Pour jouer partout à la voix, choisissez d’abord les pièces à synchroniser."),
                Filet(),Presentation("settings","Modifier la configuration","Dans Réglages, arrêtez le relais avant de changer de serveur, de skill ou de sortie. Relancez-le ensuite. Fermer cette fenêtre ne coupe pas la musique."),
                Filet(),Presentation("cloud","Stabiliser la connexion","Tunnel Alexa permet d’utiliser un domaine Cloudflare. Sans domaine, gardez l’adresse temporaire. Un seul PC doit gérer la destination d’une même skill."),
                Filet(),Presentation("pulse","Vérifier le foyer","À la fin de l’installation, le test silencieux contrôle chaque pièce et les services. Consultez Diagnostic pour le relancer. Confirmez le son à l’oreille."),
                Trou(0,22),Duo(Lien("Guide illustré sur GitHub",()=>Ouvrir("https://github.com/sachaaaaaaaaaaaaaaaaaaaaaaaaaaa/ALEXAxQOBUZxPHANTOMULT/blob/main/BUREAU.md"),"book"),Bouton("Fermer",boite.Close,true)));
            cont.Margin=new Thickness(26);
            boite.Content=new ScrollViewer{Content=cont,VerticalScrollBarVisibility=ScrollBarVisibility.Auto};
            boite.ShowDialog();
        }
        private void ChangerEtat(Etat nouveau){
            if(nouveau.Oui("ok")&&nouveau.ContainsKey("piece"))pieceActive=nouveau.Lire("piece");
            if(etat.Oui("relais")!=nouveau.Oui("relais")||etat.Oui("routage")!=nouveau.Oui("routage"))bilan=null;
            if(!nouveau.Oui("ok")){etat=new Etat();if(vue<0||vue==4)Afficher(nouveau.Lire("message"),true);}
            else etat=nouveau;
            VerifierMicro();
            ValiderDiffusion();
            if(nouveau.ContainsKey("a_associer")||!etat.Oui("profil")){
                disponibles=(int)nouveau.Nombre("a_associer");ColorerMenu();
            }
            if(!adresseModifiee && Services.Adresse(etat.Lire("adresse")))adresse=etat.Lire("adresse");
            if(skill.Length==0)skill=etat.Lire("skill");
            bool ok=etat.Oui("connecte")&&etat.Oui("lecteur")&&etat.Oui("qobuz");
            etatEntete.Text=ok?"En ligne":etat.Oui("alexa_desactivee")?"Skill désactivée":etat.Oui("relais")?"À vérifier":etat.Oui("profil")?"Relais arrêté":"À configurer";
            signal.Background=etatEntete.Foreground=B(ok?Vert:"#925020");pastille.Background=B(ok?Menthe:"#FFEEDC");
            actualiserVue();
            PrevoirBilan();
        }
        private void PrevoirBilan(){
            // Une seule vérification automatique par configuration à la fin de l’assistant.
            if(!etat.Oui("relais"))debutAttente=DateTime.MinValue;
            if(vue!=2||etape!=5||bilan!=null||bilanAutomatique||!etat.Oui("relais"))return;
            if(debutAttente==DateTime.MinValue)debutAttente=DateTime.UtcNow;
            // En cas d’échec de connexion, afficher aussi le diagnostic et le refaire une fois le routage validé.
            if(!etat.Oui("routage")&&DateTime.UtcNow-debutAttente<TimeSpan.FromMinutes(1))return;
            bilanAutomatique=true;
            Dispatcher.BeginInvoke(DispatcherPriority.Background,new Action(()=>{
                bilanAutomatique=false;
                if(!ferme&&!occupe&&vue==2&&etape==5&&bilan==null&&etat.Oui("relais"))LancerBilan();
            }));
        }
        private async Task Rafraichir(bool force) {
            if(occupe||lectureEtat)return;
            lectureEtat=true;actualiser.IsEnabled=false;int v=versionEtat;
            try {
                if(force||vue==4||vue==3) lancement=await service.Windows("Demarrage");
                string piece=pieceActive;
                bool detecter=vue!=5&&(force||DateTime.UtcNow>=prochainInventaire);
                if(detecter)prochainInventaire=DateTime.UtcNow.AddSeconds(30);
                bool groupe=groupeLecteur;
                var r=await service.Appel("etat",new {adresse,piece,detecter,groupe,zones=Destinations()},25);
                if(v==versionEtat&&!ferme&&piece==pieceActive&&groupe==groupeLecteur)ChangerEtat(r);
            } catch {if(!ferme)Afficher("Impossible de vérifier le lecteur. Réessayez dans quelques instants.",true);}
            finally {lectureEtat=false;actualiser.IsEnabled=!occupe;}
        }
        private bool Confirmer(string question) {return MessageBox.Show(this,question,"Studio Maison",MessageBoxButton.YesNo,MessageBoxImage.Question,MessageBoxResult.No)==MessageBoxResult.Yes;}
        private async Task ActionLocale(string attente,Func<Task<Etat>> action,Action<Etat> suite=null,bool maj=true) {
            if(occupe)return;versionEtat++;occupe=true;surface.IsEnabled=false;actualiser.IsEnabled=false;
            Afficher(attente,false,true);
            Etat r;
            try {r=await action();}
            catch {r=Etat.Echec("Opération interrompue. Vérifiez l’état de l’installation.");}
            occupe=false;surface.IsEnabled=true;actualiser.IsEnabled=true;
            Afficher(r.Lire("message"),!r.Oui("ok"));
            if(suite!=null)suite(r);
            if(maj)await Rafraichir(true);
        }
    }
}
