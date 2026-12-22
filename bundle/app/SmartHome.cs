using System;
using System.Collections.Generic;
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
        private UIElement SmartHome(){
            if(!etat.Oui("profil")||!Services.Adresse(etat.Lire("adresse")))
                return Boite(P(Presentation("home","Associez votre serveur",
                    "Terminez l’association du serveur dans Installation → Audio. Vous pourrez ensuite proposer des scripts Home Assistant à Alexa."),
                    Trou(0,16),Commandes(Bouton("Reprendre l’installation",()=>Etape(0),true,"arrow"),
                        Lien("Gestion Alexa",()=>Aller(11),"settings"))));
            return new AssistantSmartHome(this).Page;
        }

        private sealed class AssistantSmartHome
        {
            public readonly StackPanel Page;
            private readonly Bureau app;
            private readonly string hote,skillInitiale;
            private readonly TextBlock etatConnexion=T("",17,Encre,650),detail=T("",13,Gris);
            private readonly Button[] onglets=new Button[4];
            private readonly StackPanel panneau=P();
            private PasswordBox saisie;
            private int onglet;
            private Etat apercu;
            private Action actualiser=()=>{};

            private Etat Liaison=>app.etat.TryGetValue("smart_home",out var valeur)&&valeur is IDictionary<string,object> d
                ?new Etat(d):new Etat();
            private bool MemeFoyer=>app.etat.Oui("profil")&&hote==app.etat.Lire("adresse")&&skillInitiale==app.etat.Lire("skill");
            private int Port=>(Liaison.Oui("associe")?Liaison.Nombre("port",app.port):app.port)==8123?8123:80;
            private string Url(int port)=>"http://"+hote+":"+port;
            private void OuvrirHa(string page,int? port=null){
                if(MemeFoyer)app.Ouvrir(Url(port??Port)+"/_my_redirect/"+page+"/");
            }

            public AssistantSmartHome(Bureau bureau){
                app=bureau;
                hote=app.etat.Lire("adresse");
                skillInitiale=app.etat.Lire("skill");
                var titres=new[]{"Accès","Scripts","Liaison Alexa","Entretien"};
                var barre=Colonnes(-1,5,-1,5,-1,5,-1);
                for(int i=0;i<titres.Length;i++){
                    int indice=i;
                    var b=Bouton(titres[i],()=>Afficher(indice));
                    b.Padding=M(4,7,4,7);b.MinHeight=36;
                    onglets[i]=b;Placer(barre,b,i*2);
                }
                var regler=Lien("Réglages du relais",()=>app.Aller(3),"settings");
                var gerer=Lien("Gestion Alexa",()=>app.Aller(11),"settings");
                app.actualiserVue+=()=>{
                    bool voirRelais=Liaison.Oui("associe")&&!app.etat.Oui("relais");
                    regler.Visibility=voirRelais?Visibility.Visible:Visibility.Collapsed;
                    gerer.Visibility=voirRelais?Visibility.Collapsed:Visibility.Visible;
                };
                var resume=Duo(P(etatConnexion,Trou(0,4),detail),P(regler,gerer));
                Page=P(Boite(P(resume,Trou(0,15),barre)),Trou(0,15),panneau);
                app.actualiserVue+=Actualiser;
                Page.Unloaded+=(s,e)=>saisie?.Clear();
                Afficher(Liaison.Oui("associe")?1:0,false);
                bool charge=false;
                Page.Loaded+=(s,e)=>{
                    if(charge)return;
                    charge=true;
                    if(onglet==1&&apercu==null)Analyser();
                };
            }

            private void Actualiser(){
                var lien=Liaison;
                bool disponible=MemeFoyer,actif=lien.Oui("associe");
                int n=(int)lien.Nombre("nb_scripts");
                etatConnexion.Text=!disponible?"Foyer à vérifier":!actif?"Accès Home Assistant à préparer":
                    lien.Oui("ecoute")?"Écoute des scripts active":"Écoute des scripts à vérifier";
                etatConnexion.Foreground=B(disponible&&actif&&lien.Oui("ecoute")?Vert:Encre);
                string message=lien.Lire("etat");
                detail.Text=!disponible?"Le serveur ou la skill a changé. Rouvrez Alexa Smart Home.":
                    !actif?(message.Length>0?message:"Préparez des commandes fixes à utiliser sans prononcer « Studio Maison »."):
                    !app.etat.Oui("relais")?"Démarrez le relais 1.5 dans Réglages pour recevoir les commandes.":
                    (n>0?n+(n==1?" script actif":" scripts actifs")+"  ·  ":"")+
                    (message.Length>0?message:"Vérifiez le relais et le jeton du foyer.");
                if(!disponible){saisie?.Clear();apercu=null;}
                panneau.IsEnabled=disponible;
                actualiser();
            }

            private void Afficher(int index,bool charger=true,bool reparer=false){
                saisie?.Clear();saisie=null;
                onglet=index;
                app.defilement.ScrollToTop();
                for(int i=0;i<onglets.Length;i++){
                    bool actif=onglet==i;
                    onglets[i].Background=B(actif?Menthe:"White");
                    onglets[i].Foreground=B(actif?Vert:Encre);
                    onglets[i].BorderBrush=B(actif?"#72B9A5":Trait);
                    AutomationProperties.SetItemStatus(onglets[i],actif?"Sélectionné":"Non sélectionné");
                }
                actualiser=()=>{};
                panneau.Children.Clear();
                if(index==0)panneau.Children.Add(Acces());
                else if(index==2)panneau.Children.Add(GuideAlexa());
                else if(!Liaison.Oui("associe"))
                    panneau.Children.Add(Boite(P(app.Presentation("server","Autorisez l’accès local",
                        "Associez Home Assistant à ce PC pour vérifier et gérer les scripts du foyer."),
                        Trou(0,14),app.Commandes(Bouton("Configurer l’accès",()=>Afficher(0),true,"arrow")))));
                else{
                    panneau.Children.Add(Scripts(index==3,reparer));
                    if(index==3)panneau.Children.Add(Entretien());
                }
                Actualiser();
                if(charger&&(index==1||index==3)&&apercu==null)Analyser();
            }

            private UIElement Acces(){
                bool deja=Liaison.Oui("associe");
                var secret=saisie=new PasswordBox{
                    MaxLength=8192,MinHeight=42,Padding=M(10,8,10,8),FontSize=15,
                    VerticalContentAlignment=VerticalAlignment.Center,BorderThickness=new Thickness(0),
                    Background=Brushes.Transparent
                };
                var ports=Liste("Port de Home Assistant");
                ports.Width=96;ports.ItemsSource=new[]{80,8123};ports.SelectedItem=Port;
                var consentement=new CheckBox{VerticalContentAlignment=VerticalAlignment.Center};
                var autorisation=T("",14,Encre);
                consentement.Content=autorisation;
                AutomationProperties.SetName(consentement,"Autoriser l’accès à Home Assistant sur ce PC");
                AutomationProperties.SetName(secret,"Jeton Home Assistant");
                var cadre=Boite(secret,"White",8,0);cadre.BorderBrush=B("#BACBC5");
                secret.IsKeyboardFocusWithinChanged+=(s,e)=>cadre.BorderBrush=B(secret.IsKeyboardFocusWithin?Vert:"#BACBC5");
                var connecter=Bouton(deja?"Remplacer le jeton":"Associer Home Assistant",()=>{
                    if(app.occupe||!MemeFoyer||consentement.IsChecked!=true)return;
                    using(var cle=secret.SecurePassword)if(cle.Length==0)return;
                    int cible=(int)ports.SelectedItem;
                    if(deja&&!app.Confirmer("Remplacer l’accès local enregistré pour ce foyer ? Les scripts existants seront conservés."))return;
                    if(!MemeFoyer){secret.Clear();return;}
                    _=app.ActionLocale("Vérification de l’accès Home Assistant…",()=>{
                        try{return app.service.Appel("smart_connecter",new{adresse=hote,port=cible,jeton=secret.Password.Trim()},45);}
                        finally{secret.Clear();consentement.IsChecked=false;}
                    },r=>{
                        if(!Recevoir(r))return;
                        apercu=null;Afficher(1);
                    },false);
                },true,"check");
                void Verifier(){
                    using(var cle=secret.SecurePassword)connecter.IsEnabled=MemeFoyer&&consentement.IsChecked==true&&cle.Length>0;
                }
                void Destination(){
                    consentement.IsChecked=false;
                    autorisation.Text="J’autorise l’envoi à "+Url((int)ports.SelectedItem)+" et la conservation du jeton sur ce PC.";
                    Verifier();
                }
                ports.SelectionChanged+=(s,e)=>Destination();
                secret.PasswordChanged+=(s,e)=>Verifier();
                consentement.Checked+=(s,e)=>Verifier();consentement.Unchecked+=(s,e)=>Verifier();
                Destination();
                var liens=app.Commandes(Lien("Sécurité du profil",()=>OuvrirHa("profile_security",(int)ports.SelectedItem)),
                    Lien("Raccourcis",()=>app.Aller(9),"flash"));
                var acces=Boite(P(Duo(P(T(deja?"Renouveler l’accès local":"Autoriser Home Assistant",19,Encre,650),Trou(0,5),
                    T("Dans le profil administrateur, ouvrez Sécurité et créez un jeton d’accès longue durée dédié à Studio Maison.",14,Gris)),
                    H(T("Port",14,Gris),Trou(8),ports)),Trou(0,9),liens,Trou(0,6),
                    Etiquette("Jeton Home Assistant",cadre),Trou(0,10),
                    Aide("Ce jeton administrateur circule en HTTP non chiffré sur le réseau local. Windows le chiffre dans votre profil pour les prochains démarrages. Utilisez uniquement un réseau de confiance.",true),
                    Trou(0,15),consentement,Trou(0,15),
                    Duo(T("Le jeton sert à gérer les scripts et à recevoir leurs commandes. Vérifiez l’adresse et le port.",13,Gris),connecter)));
                return P(acces,Trou(0,15),Boite(Duo(P(T("Après l’association",16,Encre,650),Trou(0,4),
                    T("Examinez les scripts proposés, puis liez Home Assistant à Alexa. La connexion locale ne crée aucune routine Amazon.",14,Gris)),
                    Bouton("Voir les étapes",()=>Afficher(2),false,"arrow"))));
            }

            private UIElement GuideAlexa(){
                return Boite(P(T("Utiliser les scripts avec Alexa",19,Encre,650),Trou(0,6),
                    T("Ces étapes se font dans Home Assistant et l’application Alexa. Une liaison existante peut être réutilisée.",14,Gris),
                    Filet(),app.Presentation("cloud","1. Relier le foyer",
                        "Connectez le compte Nabu Casa dans Home Assistant Link (Cloud). Un abonnement peut être nécessaire. Si Alexa est déjà configurée, passez à la suite."),
                    Trou(0,6),app.Commandes(Lien("Home Assistant Link",()=>OuvrirHa("cloud")),
                        Lien("Guide officiel",()=>app.Ouvrir("https://support.nabucasa.com/hc/en-us/articles/25619363899677-Configuring-Amazon-Alexa-to-work-with-Home-Assistant"))),
                    Filet(),app.Presentation("settings","2. Choisir les scripts accessibles",
                        "Dans Paramètres → Assistants vocaux, activez Alexa puis ouvrez Exposer. Sélectionnez uniquement les scripts que vous souhaitez commander."),
                    Trou(0,6),app.Commandes(Lien("Assistants vocaux",()=>OuvrirHa("voice_assistants")),
                        Lien("Voir les scripts",()=>Afficher(1),"arrow")),
                    Filet(),app.Presentation("mic","3. Associer le compte Amazon",
                        "Sur le téléphone, ouvrez Skills et jeux, activez Home Assistant Smart Home et confirmez la liaison Nabu Casa. Dites « Alexa, détecte mes appareils »."),
                    Trou(0,6),app.Commandes(Lien("Skill en France",()=>app.Ouvrir("https://www.amazon.fr/Home-Assistant/dp/B0772J1QKB"))),
                    Aide("Essayez « Alexa, active Pause musique salon » en reprenant le nom du script exposé.")));
            }

            private UIElement Entretien(){
                var oublier=Bouton("Oublier l’accès",()=>{
                    if(!MemeFoyer||!Liaison.Oui("associe")||!app.Confirmer(
                        "Retirer le jeton de ce PC ? Les scripts non retirés resteront dans Home Assistant sans pouvoir commander Studio Maison. Révoquez ensuite le jeton dans le profil Home Assistant."))return;
                    _=app.ActionLocale("Retrait de l’accès local…",()=>app.service.Appel("smart_oublier",null,45),r=>{
                        if(!Recevoir(r))return;
                        apercu=null;Afficher(0);
                    },false);
                });
                oublier.Foreground=B("#99411F");
                return P(Trou(0,14),Boite(P(Duo(P(T("Accès de ce PC",17,Encre,650),Trou(0,4),
                    T("Retirez d’abord les scripts gérés. Oublier l’accès laisse les comptes, les lecteurs et la skill Studio Maison en place.",14,Gris)),oublier),
                    Trou(0,10),app.Commandes(Lien("Renouveler le jeton",()=>Afficher(0),"refresh"),
                        Lien("Sécurité du profil",()=>OuvrirHa("profile_security"))))));
            }

            private bool Recevoir(Etat r){
                if(!MemeFoyer||!Page.IsLoaded)return false;
                if(r.TryGetValue("smart_home",out var liaison)&&liaison is IDictionary<string,object> d)
                    app.etat["smart_home"]=new Etat(d);
                Actualiser();
                return r.Oui("ok");
            }

            private void Analyser(bool reparer=false){
                if(app.occupe||!Liaison.Oui("associe")||!MemeFoyer)return;
                _=app.ActionLocale("Comparaison des scripts avec Home Assistant…",
                    ()=>app.service.Appel("smart_apercu",null,600),r=>{
                        var ok=Recevoir(r);
                        apercu=ok&&r.ContainsKey("scripts")?r:null;
                        Afficher(reparer&&ok?1:onglet,false,reparer&&ok);
                    },false);
            }

            private UIElement Scripts(bool retrait,bool reparer){
                var boutons=app.Commandes(Lien("Actualiser l’aperçu",()=>Analyser(),"refresh"),
                    Lien("Vérifier et réparer",()=>Analyser(true),"settings"),
                    Lien("Ouvrir les scripts",()=>OuvrirHa("scripts")));
                var intro=T(retrait?"Retirer des scripts":"Scripts du foyer",19,Encre,650);
                var texte=T(retrait?"Seuls les scripts gérés et reconnus sont disponibles au retrait. Les actions toujours configurées seront proposées de nouveau.":
                    reparer?"Les corrections des scripts gérés sont présélectionnées. Vérifiez les cases cochées avant de synchroniser.":
                    "Choisissez les commandes à créer ou à mettre à jour. Les scripts déjà conformes et les conflits restent inchangés.",14,Gris);
                var liste=P();
                var contenu=P(intro,Trou(0,4),texte,Trou(0,7),boutons);
                var controles=new List<CheckBox>();
                var actions=app.etat.Liste("actions_raccourcis").OfType<IDictionary<string,object>>()
                    .Select(x=>new Etat(x)).ToDictionary(x=>x.Lire("action"),x=>x.Lire("libelle"));
                actions["Son"]="Rétablir le son";
                var compteur=T("",13,Gris,600);
                var appliquer=Bouton(retrait?"Retirer la sélection":"Synchroniser la sélection",()=>{
                    var choix=controles.Where(c=>c.IsChecked==true).Select(c=>(string)c.Tag).ToArray();
                    if(choix.Length==0||!MemeFoyer||apercu==null||!Liaison.Oui("associe"))return;
                    string version=apercu.Lire("version");
                    var nombre=choix.Length+(choix.Length>1?" scripts":" script");
                    var noms=controles.Where(c=>c.IsChecked==true).Take(4).Select(c=>((TextBlock)c.Content).Text);
                    if(!app.Confirmer(retrait?"Retirer "+nombre+" de Home Assistant ? Les autres scripts et les comptes seront conservés.\n\n"+
                        String.Join("\n",noms)+(choix.Length>4?"\n…":""):
                        "Créer ou mettre à jour "+nombre+" dans Home Assistant ? Vous choisirez ensuite les scripts à exposer à Alexa."))return;
                    if(!MemeFoyer||apercu==null||version!=apercu.Lire("version"))return;
                    _=app.ActionLocale(retrait?"Retrait des scripts sélectionnés…":"Synchronisation des scripts sélectionnés…",
                        ()=>app.service.Appel(retrait?"smart_retirer":"smart_synchroniser",new{version,selection=choix},600),r=>{
                            Recevoir(r);
                            apercu=r.ContainsKey("scripts")&&r.Lire("version").Length>0?r:null;
                            Afficher(onglet,false);
                        },false);
                },!retrait,retrait?null:"check");
                if(retrait)appliquer.Foreground=B("#99411F");
                bool tous=false;
                void Cocher(bool valeur){
                    tous=true;
                    foreach(var c in controles)c.IsChecked=valeur;
                    tous=false;
                    Compter();
                }
                void Compter(){
                    if(tous)return;
                    int n=controles.Count(c=>c.IsChecked==true);
                    compteur.Text=n+" sur "+controles.Count+(controles.Count>1?" scripts disponibles":" script disponible");
                    appliquer.IsEnabled=n>0&&apercu!=null&&apercu.Lire("version").Length>0&&Liaison.Oui("associe")&&MemeFoyer;
                }
                if(apercu==null){
                    contenu.Children.Add(Aide("Actualisez l’aperçu pour vérifier les scripts et les droits du compte."));
                }else{
                    foreach(var d in apercu.Liste("scripts").OfType<IDictionary<string,object>>()){
                        var ligne=new Etat(d);
                        string etat=ligne.Lire("etat"),nom=ligne.Lire("nom"),cle=ligne.Lire("cle");
                        bool gere=ligne.Oui("gere"),probleme=etat=="erreur"||etat=="conflit";
                        bool choixPossible=retrait?gere&&(etat=="ok"||etat=="creer"||etat=="modifier"||etat=="retirer"):
                            etat=="creer"||etat=="modifier";
                        if(retrait&&!gere&&!probleme)continue;
                        string libelle=etat=="creer"?(gere?"Manquant":"À créer"):etat=="modifier"?"À mettre à jour":
                            etat=="ok"?"Conforme":etat=="retirer"?"Obsolète":etat=="conflit"?"Conflit":"À vérifier";
                        var cocher=new CheckBox{Tag=cle,VerticalAlignment=VerticalAlignment.Center,IsEnabled=choixPossible&&cle.Length>0,
                            IsChecked=reparer&&gere&&choixPossible,Content=T(nom,14,Encre,600),Padding=M(7),VerticalContentAlignment=VerticalAlignment.Center};
                        AutomationProperties.SetName(cocher,"Sélectionner "+nom);
                        if(cocher.IsEnabled){
                            controles.Add(cocher);cocher.Checked+=(s,e)=>Compter();cocher.Unchecked+=(s,e)=>Compter();
                        }
                        var zone=ligne.Lire("zone");
                        var indication=ligne.Lire("detail");
                        var nomPiece=Ligne(zone,14,Encre,500);nomPiece.ToolTip=zone;
                        var operation=ligne.Lire("action");
                        string libelleAction=actions.TryGetValue(operation,out var action)?action:operation;
                        var sujet=Ligne(libelleAction,13,Gris);sujet.ToolTip=libelleAction;
                        var rang=Colonnes(-4,10,-2,10,115);
                        Placer(rang,cocher);Placer(rang,P(nomPiece,sujet),2);
                        Placer(rang,T(libelle,13,probleme||etat=="retirer"?"#874416":Vert,600),4);
                        var trait=Filet();trait.Margin=M(0,8);
                        liste.Children.Add(trait);liste.Children.Add(rang);
                        if(indication.Length>0&&(probleme||etat=="modifier"||etat=="retirer")){
                            var info=T(indication,13,probleme?"#874416":Gris);info.Margin=M(24,3);
                            liste.Children.Add(info);
                        }
                    }
                    if(liste.Children.Count==0)
                        contenu.Children.Add(Aide(retrait?"Aucun script géré à retirer.":"Vérifiez vos pièces et vos raccourcis avant de réessayer."));
                    else{
                        if(controles.Count>0)contenu.Children.Add(Duo(app.Commandes(
                            Lien("Tout cocher",()=>Cocher(true),"check"),
                            Lien("Tout décocher",()=>Cocher(false),"minus")),compteur));
                        liste.Margin=M(0,0,9);
                        contenu.Children.Add(new ScrollViewer{Content=liste,MaxHeight=245,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,
                            HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled});
                        if(controles.Count>0){
                            contenu.Children.Add(Filet());
                            contenu.Children.Add(Duo(T(retrait?"L’accès local reste actif après le retrait.":
                                "Vérifiez les scripts cochés avant de les envoyer au serveur.",13,Gris),appliquer));
                        }
                    }
                    actualiser=Compter;Compter();
                }
                return P(Boite(contenu),Trou(0,9),app.Commandes(Lien("Raccourcis",()=>app.Aller(9),"flash"),
                    Lien("Pièces",()=>app.Aller(5),"speaker"),retrait?Lien("Retour aux scripts",()=>Afficher(1),"back"):
                    Lien("Continuer vers Alexa",()=>Afficher(2),"arrow")));
            }
        }
    }
}
