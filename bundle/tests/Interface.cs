using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using System.Threading.Tasks;
using System.Windows.Automation;
namespace StudioMaison
{
    internal class ServicesFictifs : Services
    {
        public readonly List<string> Appels=new List<string>();
        public bool Profil;
        public bool Relais;
        public string Intention;
        public readonly List<string> Options=new List<string>();
        public string[] Zones;
        public bool Groupe;
        public ServicesFictifs(bool associe):base(Path.GetTempPath()){ Profil=Relais=associe; }
        internal override string Nom(){return "Maison";}
        internal override void Nom(string n){}
        internal override void Ouvrir(string cible) {throw new Exception("Navigation non prévue");}
        internal override System.Diagnostics.Process ConnexionAmazon(){throw new Exception("Accès non prévu");}
        internal override Task<Etat> Windows(string action, int carte=0){
            Appels.Add(action);
            return Task.FromResult(new Etat{{"ok",true},{"demarrage",Profil},{"vm",Profil},{"virtualbox",Profil},
                {"adresse","192.168.10.8"},{"port",80},{"message","Vérification terminée."}});
        }
        internal override Task<Etat> Appel(string action,object data=null,int attente=20,bool alexa=false){
            Appels.Add(action);
            var args=data==null?new Etat():Etat.Parser(new System.Web.Script.Serialization.JavaScriptSerializer().Serialize(data));
            if(action=="option")Options.Add(args.Lire("operation"));
            if(action=="diagnostic_alexa")return Task.FromResult(new Etat{
                {"ok",true},{"active",true},{"autorise",true},{"geree",true},{"skill","amzn1.ask.skill.exemple"},
                {"message","Skill de développement prête."},{"controles",new[]{
                    new Etat{{"nom","Profil Amazon"},{"ok",true},{"message","Profil ASK de Studio Maison présent."}},
                    new Etat{{"nom","Compte développeur"},{"ok",true},{"message","Accès à une organisation Amazon confirmé."}},
                    new Etat{{"nom","Brouillon Studio Maison"},{"ok",true},{"message","Brouillon français existant, aucun doublon créé."}},
                    new Etat{{"nom","Destination de développement"},{"ok",true},{"message","Destination du kit vérifiée."}},
                    new Etat{{"nom","Modèle français"},{"ok",true},{"message","Modèle reconnu et compilé."}},
                    new Etat{{"nom","Tests de développement"},{"ok",true},{"message","Tests activés."}}}}});
            var smart=new Etat{{"associe",Profil},{"port",80},{"ecoute",Relais},
                {"etat",Relais?"Écoute des scripts Home Assistant active.":"En attente du relais."},{"nb_scripts",2}};
            if(action=="smart_apercu")return Task.FromResult(new Etat{{"ok",true},{"version","demo"},
                {"smart_home",smart},{"scripts",new[]{
                    new Etat{{"cle","1"},{"nom","Pause musique"},{"zone","Salon"},{"action","Pause"},{"etat","ok"},{"detail","Déjà synchronisé."},{"gere",true}},
                    new Etat{{"cle","2"},{"nom","Ambiance jazz"},{"zone","Salon"},{"action","Playlist"},{"etat","creer"},{"detail","Prêt à créer."},{"gere",false}},
                    new Etat{{"cle","3"},{"nom","Musique suivante"},{"zone","Cuisine"},{"action","Suivant"},{"etat","ok"},{"detail","Déjà synchronisé."},{"gere",true}},
                    new Etat{{"cle","4"},{"nom","Couper le son"},{"zone","Bureau"},{"action","Muet"},{"etat","creer"},{"detail","Prêt à créer."},{"gere",false}}}}});
            if(action=="preparer_voix")return Task.FromResult(new Etat{{"ok",true},{"total",4},{"version","fictive"},{"local",66}});
            if(action=="tester_voix"){
                int index=(int)args.Nombre("index",-1);
                if(args.Lire("version")!="fictive"||index!=Appels.Count(n=>n=="tester_voix")-1)
                    throw new Exception("Test de reconnaissance hors séquence");
                string[] phrases={"coupe le son au salon","stop au salon","mets en pause dans le salon","joue au salon le titre get lucky"};
                string[] actions={"Sourdine · Salon","Arrêt · Salon","Pause · Salon","Titre · Salon · get lucky"};
                return Task.FromResult(new Etat{{"ok",true},{"total",4},{"index",index},{"conforme",true},{"classe","conforme"},
                    {"phrase",phrases[index]},{"attendu",actions[index]},{"observe",actions[index]},{"conseil",""}});
            }
            if(args.ContainsKey("intention")){
                Intention=args.Lire("intention");Zones=args.Liste("zones").OfType<string>().ToArray();Groupe=args.Oui("groupe");
            }
            string piece=args.Lire("piece");
            if(piece!="Cuisine"&&piece!="Bureau")piece="Salon";
            var e = new Etat{{"ok",true},{"demarrage",Profil},{"profil",Profil},{"natif",Profil},{"serveur",Profil},
                {"smart_home",smart},{"alexa_desactivee",false},
                {"relais",Relais},{"connecte",Relais},{"etat",Relais?"connecté":"arrêté"},{"lecteur",Profil},{"qobuz",Profil},
                {"automatique",Profil},{"routage",Relais},{"pret",Relais},{"piece",piece},{"plafond",piece=="Salon"?5:piece=="Bureau"?4:7},
                {"zones_alexa",new[]{"Salon","Cuisine"}},{"max_alexa",20},{"a_associer",Profil?1:0},
                {"conversation",new Etat{{"enchainer",true},{"mode","attenuation"},{"reduction",60},
                    {"reprise",true},{"delai",2},{"zones",new[]{"Salon","Cuisine"}}}},
                {"echos",new[]{new Etat{{"cle","demo"},{"nom","Echo du salon"},{"zone","Salon"},{"valide",true}}}},
                {"actions_raccourcis",new[]{
                    new Etat{{"action","Playlist"},{"libelle","Jouer une playlist"},{"champ","recherche"}},
                    new Etat{{"action","Pause"},{"libelle","Pause"},{"champ",""}},
                    new Etat{{"action","Volume"},{"libelle","Régler le volume"},{"champ","niveau"}}}},
                {"raccourcis",new[]{
                    new Etat{{"phrase","ambiance jazz"},{"action","Playlist"},{"zone","Salon"},{"valeur","Jazz"},{"actif",true},{"routine","dis à studio maison ambiance jazz"}},
                    new Etat{{"phrase","pause café"},{"action","Pause"},{"zone","Cuisine"},{"valeur",""},{"actif",false},{"routine","dis à studio maison pause café"}}}},
                {"modele_actuel",Profil},{"synchronise",Profil},{"muet",false},{"aleatoire",false},{"repetition","off"},{"minuterie",0},
                {"groupe",args.Oui("groupe")},{"nomGroupe",args.Oui("groupe")?"Rez-de-chaussée":""},
                {"pieces",new[]{new Etat{{"zone","Salon"},{"cle","pc"},{"nom","Ce PC"},{"plafond",5},{"exemple","joue au salon le titre get lucky"}},
                    new Etat{{"zone","Cuisine"},{"cle","exemple"},{"nom","Enceinte cuisine"},{"plafond",7},{"exemple","joue dans la cuisine le titre get lucky"}},
                    new Etat{{"zone","Bureau"},{"cle","bureau"},{"nom","Bibliothèque"},{"plafond",4},{"exemple","joue au bureau le titre get lucky"}}}},
                {"enceintes",new[]{new Etat{{"cle","pc"},{"nom","Ce PC"},{"protocole","Sendspin"},{"disponible",true},{"volume",4},{"maximum",5}},
                    new Etat{{"cle","exemple"},{"nom","Enceinte cuisine"},{"protocole","AirPlay"},{"disponible",true},{"volume",3},{"maximum",15}},
                    new Etat{{"cle","bureau"},{"nom","Bibliothèque"},{"protocole","Sonos"},{"disponible",true},{"volume",3},{"maximum",15}},
                    new Etat{{"cle","libre"},{"nom","Enceinte terrasse"},{"protocole","Google Cast"},{"disponible",true},{"volume",2},{"maximum",15}}}},
                {"controles",new[]{new Etat{{"nom","Music Assistant"},{"ok",true},{"message","Identité du serveur et accès au foyer confirmés."}},
                    new Etat{{"nom","Qobuz"},{"ok",true},{"message","Catalogue accessible."}},
                    new Etat{{"nom","Salon"},{"ok",true},{"message","Lecteur disponible à 4 %. Plafond de 5 %."}},
                    new Etat{{"nom","Cuisine"},{"ok",true},{"message","Lecteur disponible à 3 %. Plafond de 7 %."}},
                    new Etat{{"nom","Bureau"},{"ok",true},{"message","Lecteur disponible à 3 %. Plafond de 4 %."}},
                    new Etat{{"nom","Tunnel et Alexa"},{"ok",true},{"message","Adresse temporaire. Ouverture confirmée par le simulateur pour cette connexion."}},
                    new Etat{{"nom","Commandes Alexa"},{"ok",true},{"message","2 pièces commandables sur 3. Vérifiez la sélection dans Commandes Alexa."}}}},
                {"acces",Profil},{"lecture",Profil?"playing":"idle"},{"titre",Profil?"Get Lucky":""},{"artiste",Profil?"Daft Punk":""},
                {"album",Profil?"Random Access Memories":""},{"position",73},{"duree",369},{"volume",Profil?4:-1},
                {"sortie",Profil?"portaudio:directsound:Speakers (Realtek(R) Audio)":""},
                {"adresse",Profil?"192.168.10.8":""},{"skill",Profil?"amzn1.ask.skill.exemple":""},
                {"sorties",new[]{"portaudio:directsound:Speakers (Realtek(R) Audio)"}},
                {"resultats",new[]{new Etat{{"titre","Get Lucky"},{"artiste","Daft Punk"},{"album","Random Access Memories"},{"cle","fictif"},{"duree",369}}}}};
            return Task.FromResult(e);
        }
    }
    internal sealed partial class Bureau
    {
        private static IEnumerable<T> Elements<T>(DependencyObject racine) where T:DependencyObject{
            for(int i=0;i<VisualTreeHelper.GetChildrenCount(racine);i++){
                var enfant=VisualTreeHelper.GetChild(racine,i);
                if(enfant is T element)yield return element;
                foreach(var e in Elements<T>(enfant))yield return e;
            }
        }
        private void Cliquer(string nom){
            UpdateLayout();
            var b=Elements<Button>(this).First(btn=>AutomationProperties.GetName(btn)==nom&&btn.IsVisible);
            if(!b.IsEnabled)throw new Exception("Bouton indisponible : "+nom);
            b.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        }
        internal void Capturer(string chemin){
            var cont=(FrameworkElement)Content;
            UpdateLayout();
            Dispatcher.Invoke(DispatcherPriority.ApplicationIdle,new Action(()=>{}));cont.UpdateLayout();
            var rendu=new RenderTargetBitmap((int)Math.Ceiling(cont.ActualWidth),(int)Math.Ceiling(cont.ActualHeight),96,96,PixelFormats.Pbgra32);
            rendu.Render(cont);
            var enc=new PngBitmapEncoder();enc.Frames.Add(BitmapFrame.Create(rendu));
            using(var f=File.Create(chemin))enc.Save(f);
        }
        internal void Essai(string dossier,ServicesFictifs services){
            ShowActivated=false;ShowInTaskbar=false;WindowStartupLocation=WindowStartupLocation.Manual;Left=-30000;Top=-30000;Show();
            horloge.Stop();
            Action<string> capture=n=>Capturer(Path.Combine(dossier,n+".png"));
            if(!services.Profil) {
                if(vue!=2||etape!=0)throw new Exception("Assistant absent");
                capture("nouveau");
                for(int i=1;i<6;i++) {Etape(i);capture("config"+i);}
            } else {
                if(vue!=0||!etat.Oui("profil"))throw new Exception("Foyer non reconnu");
                capture("accueil");
                Aller(1);recherche.Text="Get Lucky";Rechercher();
                if(!services.Appels.Contains("rechercher")||listeResultats.Children.Count<3)throw new Exception("Recherche absente");
                capture("lecteur");Choisir("fictif");if(!services.Appels.Contains("choisir")||services.Intention!="TitreSalon")throw new Exception("Choix non transmis");
                Cliquer("Options de lecture");capture("options-lecture");
                Cliquer("Aléatoire");Cliquer("Ajouter à la file");Cliquer("Options de lecture");
                if(!services.Options.SequenceEqual(new[]{"Aleatoire","Ajouter"}))throw new Exception("Options absentes");
                ChoisirPiece("Cuisine");Envoyer("Pause");
                if(pieceActive!="Cuisine"||Plafond()!=7||services.Intention!="PauseSalon"||!services.Zones.SequenceEqual(new[]{"Cuisine"}))throw new Exception("Pièce ou plafond incorrect");
                ChoisirPiece("Bureau");Envoyer("Pause");
                if(Plafond()!=4||!services.Zones.SequenceEqual(new[]{"Bureau"}))throw new Exception("Pièce personnalisée absente");
                ChoisirPiece("Salon");
                foreach(var cle in new[]{"pc","enceinte-fictive"}){
                    var entree=new Etat{{"zone","Séjour"},{"nom","Lecteur fictif"},{"cle",cle},{"plafond",100}};
                    var sortie=new Etat{{"nom","Lecteur fictif"},{"cle",cle},{"maximum",100},{"disponible",true},{"volume",4}};
                    var ligne=new LignePiece(entree,new List<Etat>{sortie},()=>{},_=>{});
                    if(ligne.Niveau!=100||!ligne.Valide)throw new Exception("Plafond étendu non affiché");
                    ligne.MettreAJour(new List<Etat>());
                    if(ligne.Niveau!=100)throw new Exception("Plafond perdu pendant une indisponibilité");
                }
                var ancienPlafond=etat["plafond"];
                etat["plafond"]=100;
                if(Plafond()!=100)throw new Exception("La barre de volume limite le plafond du lecteur");
                etat["plafond"]=ancienPlafond;
                Cliquer("Plusieurs pièces");ToutSelectionner(true);Envoyer("Pause");
                if(services.Zones.Length!=3||services.Groupe)throw new Exception("Lecture multi absente");
                Envoyer("Volume","2");
                if(!services.Zones.SequenceEqual(new[]{"Salon"}))throw new Exception("Volume non isolé");
                capture("multiroom");ChoisirGroupe(true);Envoyer("Pause");
                if(!services.Groupe||services.Zones.Length!=3)throw new Exception("File commune absente");
                ChoisirGroupe(false);ToutSelectionner(false);
                Aller(3);capture("reglages");
                Etape(5);capture("fin");
                if(!services.Appels.Contains("bilan")||bilan==null||!bilan.Oui("pret"))throw new Exception("Bilan automatique absent");
                Aller(4);capture("diagnostic");
                services.Relais=false;ChangerEtat(services.Appel("etat").Result);
                Aller(5);capture("pieces");
                if(!services.Appels.Contains("enceintes"))throw new Exception("Détection absente");
                Cliquer("Ajouter une pièce");
                if(!modificationsPieces)throw new Exception("L’ajout doit être conservé pendant les actualisations");
                Cliquer("Annuler les modifications");
                if(modificationsPieces)throw new Exception("Annulation non prise en compte");
                Aller(7);capture("commandes-alexa");
                if(Elements<CheckBox>(this).Count(c=>c.IsChecked==true)!=2)throw new Exception("Sélection Alexa incomplète");
                Cliquer("Tester les phrases");capture("test-vocal");
                if(!services.Appels.Contains("preparer_voix")||services.Appels.Count(n=>n=="tester_voix")!=4)throw new Exception("Test vocal absent");
                Cliquer("Tout décocher");
                if(Elements<Button>(this).Any(b=>AutomationProperties.GetName(b)=="Synchroniser la sélection"&&b.IsEnabled))throw new Exception("Sélection vide acceptée");
                Cliquer("Tout cocher");
                Aller(9);capture("raccourcis");Cliquer("Nouveau raccourci");capture("nouveau-raccourci");Cliquer("Annuler");
                Cliquer("Préparer une routine");capture("routine");
                Cliquer("Préparer l’action");capture("routine-action");
                Cliquer("Vérifier la routine");capture("routine-verification");Cliquer("Mes raccourcis");
                Aller(11);Cliquer("Vérifier Alexa");capture("gestion-alexa");
                if(!services.Appels.Contains("diagnostic_alexa"))throw new Exception("Diagnostic Amazon absent");
                Aller(6);capture("tunnel");defilement.ScrollToEnd();capture("tunnel-formulaire");
                services.Relais=true;ChangerEtat(services.Appel("etat").Result);
                Aller(12);capture("smart-home");
                if(!services.Appels.Contains("smart_apercu"))throw new Exception("Aperçu des scripts absent");
                Cliquer("Liaison Alexa");capture("liaison-alexa");Cliquer("Accès");capture("acces-smart-home");
                Aller(8);capture("conversation");
                if(modificationsConversation)throw new Exception("Le chargement modifie la conversation.");
                Aller(10);capture("ecoute-locale");
                if(services.Appels.Contains("reveil_local")||Elements<Button>(this).Any(b=>
                    AutomationProperties.GetName(b)=="Activer le micro"&&b.IsEnabled))
                    throw new Exception("Activation du microphone sans accord.");
                Width=930;Height=670;Aller(0);capture("compact");
                Aller(11);capture("gestion-compact");Aller(12);capture("smart-compact");
                Aller(8);capture("conversation-compact");Aller(9);capture("raccourcis-compact");Aller(10);capture("ecoute-compact");
                Aller(5);capture("pieces-compact");Aller(6);capture("tunnel-compact");
            }
            Close();
        }
    }
    internal static class TestInterface {
        [STAThread] public static int Main(string[] args){
            try {
                var app=new Application{ShutdownMode=ShutdownMode.OnExplicitShutdown};
                app.Resources.MergedDictionaries.Add(Program.Styles());
                var preparation=new Installation(false){ShowInTaskbar=false,ShowActivated=false,
                    WindowStartupLocation=WindowStartupLocation.Manual,Left=-30000,Top=-30000};
                preparation.Show();preparation.UpdateLayout();
                var zone=(FrameworkElement)preparation.Content;
                var rendu=new RenderTargetBitmap((int)Math.Ceiling(zone.ActualWidth),(int)Math.Ceiling(zone.ActualHeight),96,96,PixelFormats.Pbgra32);
                var dessin=new DrawingVisual();
                using(var dc=dessin.RenderOpen()){
                    dc.DrawRectangle(Brushes.White,null,new Rect(zone.RenderSize));
                    dc.DrawRectangle(new VisualBrush(zone),null,new Rect(zone.RenderSize));
                }
                rendu.Render(dessin);
                var image=new PngBitmapEncoder();image.Frames.Add(BitmapFrame.Create(rendu));
                using(var f=File.Create(Path.Combine(args[0],"installation-exe.png")))image.Save(f);
                preparation.Close();
                foreach(bool p in new[]{true,false}){
                    var moteur=new ServicesFictifs(p);var b=new Bureau(moteur);b.Essai(args[0],moteur);
                }
                Console.WriteLine("OK. Foyers vierge et actif, diagnostic Alexa, Smart Home, routines, conversation et commandes audio simulés. Micro inactif et captures WPF.");
                return 0;
            }catch(Exception e){Console.Error.WriteLine(e);return 1;}
        }
    }
}
