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
            if(args.ContainsKey("intention"))Intention=args.Lire("intention");
            string piece=args.Lire("piece")=="Cuisine"?"Cuisine":"Salon";
            var e = new Etat{{"ok",true},{"demarrage",Profil},{"profil",Profil},{"natif",Profil},{"serveur",Profil},
                {"relais",Relais},{"connecte",Relais},{"etat",Relais?"connecté":"arrêté"},{"lecteur",Profil},{"qobuz",Profil},
                {"automatique",Profil},{"routage",Relais},{"pret",Relais},{"piece",piece},{"plafond",piece=="Salon"?5:7},
                {"pieces",new[]{new Etat{{"zone","Salon"},{"cle","pc"},{"nom","Ce PC"},{"plafond",5}},
                                new Etat{{"zone","Cuisine"},{"cle","exemple"},{"nom","Enceinte cuisine"},{"plafond",7}}}},
                {"enceintes",new[]{new Etat{{"cle","pc"},{"nom","Ce PC"},{"protocole","Sendspin"},{"disponible",true},{"volume",4},{"maximum",5}},
                    new Etat{{"cle","exemple"},{"nom","Enceinte cuisine"},{"protocole","AirPlay"},{"disponible",true},{"volume",3},{"maximum",15}}}},
                {"controles",new[]{new Etat{{"nom","Music Assistant"},{"ok",true},{"message","Identité du serveur et accès au foyer confirmés."}},
                    new Etat{{"nom","Qobuz"},{"ok",true},{"message","Catalogue accessible."}},
                    new Etat{{"nom","Salon"},{"ok",true},{"message","Lecteur disponible à 4 %. Plafond de 5 %."}},
                    new Etat{{"nom","Cuisine"},{"ok",true},{"message","Lecteur disponible à 3 %. Plafond de 7 %."}},
                    new Etat{{"nom","Tunnel et Alexa"},{"ok",true},{"message","Adresse temporaire. Ouverture confirmée par le simulateur pour cette connexion."}}}},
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
                ChoisirPiece("Cuisine");Envoyer("Pause");
                if(pieceActive!="Cuisine"||Plafond()!=7||services.Intention!="PauseCuisine")throw new Exception("Pièce ou plafond incorrect");
                ChoisirPiece("Salon");
                Aller(3);capture("reglages");
                Etape(5);capture("fin");
                if(!services.Appels.Contains("bilan")||bilan==null||!bilan.Oui("pret"))throw new Exception("Bilan automatique absent");
                Aller(4);capture("diagnostic");
                services.Relais=false;ChangerEtat(services.Appel("etat").Result);
                Aller(5);capture("pieces");
                if(!services.Appels.Contains("enceintes"))throw new Exception("Détection absente");
                Aller(6);capture("tunnel");defilement.ScrollToEnd();capture("tunnel-formulaire");
                services.Relais=true;ChangerEtat(services.Appel("etat").Result);
                Width=930;Height=670;Aller(0);capture("compact");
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
                Console.WriteLine("OK. Foyer vierge et actif, six étapes, pièces, tunnel, contrôle automatique et lecteur Qobuz simulés, captures WPF.");
                return 0;
            }catch(Exception e){Console.Error.WriteLine(e);return 1;}
        }
    }
}
