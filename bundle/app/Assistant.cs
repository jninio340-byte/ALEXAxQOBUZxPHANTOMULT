using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Media;
using static StudioMaison.V;
namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private readonly string[] etapes={"Foyer","Serveur","Qobuz","Alexa","Audio","Démarrage"};
        private string nomProvisoire;
        private Etat amazon=new Etat(),sorties=new Etat();
        private int carte=0;
        private DateTime attenteVM;
        private bool detectionEnCours,adresseModifiee;
        private string sortieChoisie;
        private const string Console="https://developer.amazon.com/alexa/console/ask";
        private void ConsoleAlexa(){
            string id=etat.Lire("skill");
            if(System.Text.RegularExpressions.Regex.IsMatch(id,@"^amzn1\.ask\.skill\.[a-f0-9-]{36}$"))
                Ouvrir(Console+"/test/"+id+"/development/fr_FR/");
            else Ouvrir(Console);
        }
        private void PageHA(string chemin){
            if(!Services.Adresse(adresse)){Afficher("Détectez le serveur ou saisissez son adresse dans Installation.",true);return;}
            Ouvrir("http://"+adresse+(port==8123?":8123":"")+chemin);
        }
        private void AccueilMA(bool source){PageHA("/app/d5369777_music_assistant"+(source?"/settings/music":""));}
        private void Etape(int index){
            if(index<0||index>=etapes.Length)return;
            etape=index;Aller(2);
            if(vue!=2)return;
            if(index==1 && machine.Count==0)VerifierMachine();
            if(index==4 && sorties.Count==0)DetecterSorties();
        }
        private bool GarderNom(){
            string n=(nomProvisoire??nom).Trim();
            if(n.Length<1||n.Length>48||n.Any(char.IsControl)){Afficher("Donnez un nom au foyer, en 48 caractères maximum.",true);return false;}
            try{service.Nom(n);nom=n;nomFoyer.Text=n;return true;}
            catch{Afficher("Impossible de conserver ce nom dans le profil Windows.",true);return false;}
        }
        private UIElement NomFoyer(){
            var champ=Champ("Nom du foyer",nomProvisoire??nom,48);
            champ.TextChanged+=(s,e)=>nomProvisoire=champ.Text;
            return Etiquette("Nom du foyer",champ);
        }
        private UIElement Assistant(){
            var ligne=Colonnes(-1,-1,-1,-1,-1,-1);
            for(int i=0;i<etapes.Length;i++){
                int numero=i;bool ici=numero==etape;
                var b=Bouton(etapes[i],()=>Etape(numero));b.Padding=M(4,8,4,8);b.Margin=M(1,0,1,0);
                b.Background=ici?B(Vert):Brushes.Transparent;b.BorderThickness=new Thickness(0);
                string color=ici?"White":Gris;
                var num=Boite(T((i+1).ToString(),12,ici?Vert:Gris,650),ici?"#D6FEE8":"#EBF1EF",14,0,false);
                num.Width=num.Height=23;num.HorizontalAlignment=HorizontalAlignment.Center;num.Child.SetValue(FrameworkElement.HorizontalAlignmentProperty,HorizontalAlignment.Center);
                var txt=T(etapes[i],13.5,color,600);txt.HorizontalAlignment=HorizontalAlignment.Center;b.Content=P(num,Trou(0,4),txt);
                Placer(ligne,b,i);
            }
            var p=P();string h="",introduction="";
            switch(etape){
                case 0:
                    h=etat.Oui("profil")?"Votre foyer":"Bienvenue dans Studio Maison";
                    introduction="Préparez le PC de la maison et choisissez où écouter votre musique.";
                    p.Children.Add(NomFoyer());
                    p.Children.Add(Trou(0,22));
                    p.Children.Add(Presentation("server","Préparer le serveur","Home Assistant et Music Assistant pilotent la musique sur votre réseau."));
                    p.Children.Add(Filet());
                    p.Children.Add(Presentation("mic","Connecter vos comptes","Vous validerez Qobuz et Amazon dans le navigateur, sans communiquer vos mots de passe à Studio Maison."));
                    p.Children.Add(Filet());
                    p.Children.Add(Presentation("speaker","Choisir les lecteurs","Écoutez sur ce PC ou associez les enceintes de Music Assistant aux pièces de votre choix."));
                    if(etat.Oui("profil")) {p.Children.Add(Trou(0,18));p.Children.Add(Aide("Ce PC possède déjà un foyer associé. Vous pouvez vérifier chaque étape sans recommencer l’installation."));}
                    break;
                case 1:
                    h="Serveur de la maison";
                    introduction="Sur le PC qui hébergera la musique, vérifiez les prérequis puis préparez la machine virtuelle.";
                    p.Children.Add(Serveur());
                    break;
                case 2:
                    h="Connecter Qobuz";
                    introduction="Utilisez les pages de votre serveur local. Revenez ici après chaque validation.";
                    p.Children.Add(EtapeMusique());
                    break;
                case 3:
                    h="Installer Studio Maison sur Alexa";
                    introduction="Utilisez le compte développeur Amazon des Echo de ce foyer. La skill reste en développement.";
                    p.Children.Add(Alexa());
                    break;
                case 4:
                    h="Où écouter la musique ?";
                    introduction="Associez le serveur une seule fois, puis choisissez les haut-parleurs du PC ou vos enceintes réseau.";
                    p.Children.Add(SortiesAudio());
                    break;
                case 5:
                    h="Démarrage et vérification";
                    introduction="Activez le démarrage Windows et lancez le relais. Le test silencieux démarrera dès la confirmation d’Amazon.";
                    p.Children.Add(Commandes(Lien("Pièces et plafonds",()=>Aller(5),"speaker"),Lien("Commandes Alexa",()=>Aller(7),"mic"),Lien(etat.Oui("fixe")?"Tunnel Alexa fixe":"Configurer une adresse fixe",()=>Aller(6),"cloud")));
                    p.Children.Add(Filet());p.Children.Add(Demarrage());p.Children.Add(Filet());p.Children.Add(PiloterRelais());
                    p.Children.Add(Filet());p.Children.Add(T("Avant le premier démarrage, synchronisez vos pièces et raccourcis dans Commandes Alexa. Relancez le relais puis cliquez sur Tester les phrases. Le test écrit n’envoie aucun ordre de lecture.",14,Gris));
                    p.Children.Add(Trou(0,9));p.Children.Add(Commandes(Bouton("Ouvrir la console Alexa",ConsoleAlexa,false,"open")));
                    break;
            }
            var retour=Lien("Retour",()=>Etape(etape-1),"back");retour.HorizontalAlignment=HorizontalAlignment.Left;retour.Visibility=etape==0?Visibility.Hidden:Visibility.Visible;
            var suivant=Bouton(etape==5?"Voir le tableau de bord":"Continuer",()=>{
                if(etape==0&&!GarderNom())return;
                if(etape==5){Aller(0);return;}
                if(etape==1&&!Services.Adresse(adresse)){Afficher("Détectez d’abord Home Assistant ou indiquez l’adresse IPv4 privée du serveur.",true);return;}
                Etape(etape+1);
            },true,"arrow");
            var contenu=P(T(h,23,Encre,650),Trou(0,7),T(introduction,14.5,Gris),Trou(0,22),p);
            var page=P(Boite(ligne,"White",13,6),Trou(0,16),Boite(contenu,"White",15,25));
            if(etape==5){
                page.Children.Add(Trou(0,16));page.Children.Add(Bilan());
                page.Children.Add(Trou(0,16));page.Children.Add(Duo(retour,suivant));
            }
            else {contenu.Children.Add(Filet());contenu.Children.Add(Duo(retour,suivant));}
            return page;
        }
        private UIElement Presentation(string ico,string entete,string texte){
            var grid=Colonnes(42,14,-1);Placer(grid,Badge(ico,42));Placer(grid,P(T(entete,15,Encre,650),Trou(0,3),T(texte,14,Gris)),2);return grid;
        }
        private WrapPanel Commandes(params Button[] boutons){
            var g=new WrapPanel();
            foreach(var b in boutons){b.Margin=M(0,0,9,7);g.Children.Add(b);}return g;
        }
        private UIElement Serveur(){
            var interfaceReseau=Liste("Carte du réseau domestique");
            interfaceReseau.Items.Add(new ComboBoxItem{Content="Sélection automatique si un seul réseau",Tag=0});
            interfaceReseau.SelectedIndex=0;
            foreach(object item in machine.Liste("cartes")){
                var lan=new Etat((IDictionary<string,object>)item);
                var option=new ComboBoxItem{Content=lan.Lire("nom"),Tag=(int)lan.Nombre("index")};
                interfaceReseau.Items.Add(option);if((int)option.Tag==carte)interfaceReseau.SelectedItem=option;
            }
            interfaceReseau.SelectionChanged+=(s,e)=>{var choix=interfaceReseau.SelectedItem as ComboBoxItem;if(choix!=null)carte=(int)choix.Tag;};
            var diag=Bouton("Vérifier le PC",()=>VerifierMachine(),false,"pulse");
            var inst=Bouton(machine.Oui("vm")?"Reprendre le serveur":"Installer le serveur",()=>{
                if(!Confirmer("Studio Maison va préparer ou reprendre la VM sur ce PC. Si besoin, VirtualBox sera installé et Home Assistant OS téléchargé. Le réseau peut être brièvement interrompu. Continuer ?"))return;
                _=ActionLocale("Préparation du serveur. L’installation peut prendre plusieurs minutes…",()=>service.Windows("Installer",carte),r=>{
                    if(r.Oui("ok")){
                        machine["vm"]=true;machine["virtualbox"]=true;machine["message"]=r.Lire("message");
                        if(Services.Adresse(r.Lire("adresse"))){adresse=r.Lire("adresse");port=(int)r.Nombre("port",80);adresseModifiee=true;}
                        else {attenteVM=DateTime.UtcNow.AddMinutes(25);Afficher("La VM démarre. Détection automatique en cours… Le premier démarrage peut prendre 20 minutes.");}
                    }
                    Aller(2,true);
                },false);
            },true,"install");
            inst.IsEnabled=machine.Oui("ok")&&!etat.Oui("relais");
            var statut=machine.Count==0?"Vérifiez votre PC avant une première installation.":machine.Lire("message");
            return P(Commandes(diag,inst),Trou(0,7),T(statut,14,Gris),Trou(0,13),
                Etiquette("Réseau domestique",interfaceReseau),Trou(0,14),
                Aide("Prévoyez Windows x64, la virtualisation activée, 8 Go de RAM et au moins 8 Go libres. La machine virtuelle utilise 4 Go de RAM et deux processeurs virtuels."),
                Filet(),AdresseServeur());
        }
        private async Task AttendreServeur(){
            if(detectionEnCours||occupe)return;
            detectionEnCours=true;
            try{
                var r=await service.Windows("Detecter");
                if(ferme||occupe||vue!=2||etape!=1||attenteVM<=DateTime.UtcNow||!r.Oui("ok")||!Services.Adresse(r.Lire("adresse")))return;
                adresse=r.Lire("adresse");port=(int)r.Nombre("port",80);adresseModifiee=true;attenteVM=DateTime.MinValue;
                machine["message"]=r.Lire("message");Aller(2);
                Afficher("Home Assistant est disponible. Cliquez sur Continuer pour ouvrir l’accueil.");
            } finally{detectionEnCours=false;}
        }
        private void VerifierMachine(){
            _=ActionLocale("Vérification de Windows, de la virtualisation et du réseau…",()=>service.Windows("Diagnostic"),r=>{
                machine=r;if(r.Oui("ok"))Effacer();Aller(vue,true);
            },false);
        }
        private UIElement AdresseServeur(){
            var ip=Champ("Adresse IPv4 de Home Assistant",adresse,15);
            ip.TextChanged+=(s,e)=>{adresse=ip.Text.Trim();adresseModifiee=true;attenteVM=DateTime.MinValue;};
            var d=Bouton("Détecter la VM",()=>_=ActionLocale("Recherche de la machine associée…",()=>service.Windows("Detecter"),r=>{
                if(r.Oui("ok")&&Services.Adresse(r.Lire("adresse"))){adresse=r.Lire("adresse");ip.Text=adresse;port=(int)r.Nombre("port",80);}
            },false),false,"search");
            var choix=Liste("Port de Home Assistant");choix.Width=95;choix.ItemsSource=new[]{"80","8123"};choix.SelectedIndex=port==8123?1:0;
            choix.SelectionChanged+=(s,e)=>port=choix.SelectedIndex==1?8123:80;
            return P(T("Adresse locale de Home Assistant",14,Encre,600),Trou(0,7),
                Duo(ip,H(choix,Trou(10),d),10),Trou(0,8),
                T("Le premier démarrage peut prendre 20 minutes. Si le serveur existe déjà, indiquez son IPv4 privée. Exemple : 192.168.1.25.",13,Gris));
        }
        private UIElement EtapeMusique(){
            return P(AdresseServeur(),Filet(),
                Presentation("home","1. Créez le compte propriétaire","Terminez l’accueil sur le bon serveur, puis revenez dans cette fenêtre."),
                Trou(0,9),Commandes(Bouton("Ouvrir Home Assistant",()=>PageHA("/"),false,"open")),Trou(0,11),
                Presentation("install","2. Ajoutez Music Assistant","Installez et démarrez l’application officielle ou sélectionnez votre serveur existant."),
                Trou(0,9),Commandes(Bouton("Ajouter l’intégration",()=>PageHA("/_my_redirect/config_flow_start/?domain=music_assistant"),false,"open")),Trou(0,11),
                Presentation("note","3. Ajoutez Qobuz","Dans Musique, activez une seule source Qobuz. Pour vos enceintes réseau, vérifiez les protocoles dans Paramètres → Lecteurs. Le lecteur Web est facultatif."),
                Trou(0,9),Commandes(Bouton("Ouvrir Music Assistant",()=>AccueilMA(false),true,"open"),Lien("Sources musicales",()=>AccueilMA(true))));
        }
        private string Identifiant(){return skill.Trim();}
        private UIElement Alexa(){
            var connexion=Bouton("Connexion Amazon",AutoriserAmazon,false,"open");
            var installer=Bouton("Installer la skill",()=>OperationAlexa("installer_alexa"),true,"install");
            connexion.VerticalAlignment=installer.VerticalAlignment=VerticalAlignment.Center;
            var manuel=AlexaManuelle();
            manuel.Visibility=optionsAlexaOuvertes?Visibility.Visible:Visibility.Collapsed;
            var ouvrir=Lien("Configuration manuelle",()=>{
                optionsAlexaOuvertes=!optionsAlexaOuvertes;
                manuel.Visibility=optionsAlexaOuvertes?Visibility.Visible:Visibility.Collapsed;
            },"settings");
            var etatRelais=T("",14,"#874416");
            actualiserVue+=()=>{
                installer.IsEnabled=!AlexaBloquee();
                etatRelais.Text=ConsigneRelaisAlexa();
                etatRelais.Visibility=AlexaBloquee()?Visibility.Visible:Visibility.Collapsed;
            };
            return P(
                Duo(P(T("1. Autoriser Studio Maison",16,Encre,650),Trou(0,5),
                    T("Validez la connexion dans le navigateur, puis dans la fenêtre Amazon. Répondez non à la proposition de lier AWS.",14,Gris)),connexion),
                Filet(),
                Duo(P(T("2. Installer la skill en français",16,Encre,650),Trou(0,5),
                    T("Studio Maison réutilise ou crée la skill, puis compile les commandes. Le premier démarrage du relais peut être nécessaire pour activer les tests.",14,Gris)),installer),
                Trou(0,9),etatRelais,
                amazon.Lire("message").Length>0?Aide(amazon.Lire("message"),!amazon.Oui("ok")):null,
                Trou(0,9),Commandes(Lien("Gestion Alexa",()=>Aller(11),"pulse"),ouvrir),manuel);
        }
        private UIElement AlexaManuelle(){
            var id=Champ("Identifiant de la skill Studio Maison",skill,64);
            id.TextChanged+=(s,e)=>skill=id.Text.Trim();
            var lookup=Bouton("Retrouver ma skill",()=>ChercherSkill("etat"),false,"search");
            var creer=Bouton("Créer une skill",()=>ChercherSkill("creer"),false,"open");
            var config=Bouton("Configurer et compiler",()=>{
                if(AlexaBloquee()){Afficher(ConsigneRelaisAlexa(),true);return;}
                if(Confirmer("Vérifier Studio Maison, importer le modèle français dans le brouillon de démonstration et activer les tests de développement ? Aucune publication sur le store."))ChercherSkill("configurer");
            },false,"check");
            actualiserVue+=()=>{config.IsEnabled=creer.IsEnabled=!AlexaBloquee();};
            return P(Filet(),T("Configuration manuelle",16,Encre,650),Trou(0,6),
                T("Retrouvez le brouillon existant. Si Amazon exige une création manuelle, choisissez Studio Maison, French (FR), Music & Audio, Custom, Provision your own puis Start from Scratch.",14,Gris),
                Trou(0,11),Commandes(lookup,creer,Lien("Ouvrir la console",()=>Ouvrir(Console))),Trou(0,10),
                Etiquette("Identifiant de la skill",id),Trou(0,5),T("Collez seulement le Skill ID de ce foyer, de la forme amzn1.ask.skill.…",13,Gris),
                Trou(0,12),Commandes(config,Lien("Voir le modèle",()=>Ouvrir(service.Chemin(@"pilote\fr-FR.json")))));
        }
        private void AutoriserAmazon(){
            if(!Confirmer("L’outil officiel ASK CLI va ouvrir la connexion Amazon. Utilisez le compte développeur du foyer et répondez non à l’association AWS. Continuer ?"))return;
            try {
                var app=service.ConnexionAmazon();
                diagnosticAlexa=null;amazon=new Etat();
                Aller(vue);
                Afficher("Terminez la connexion dans le navigateur et la fenêtre Amazon, puis "+(vue==2?"cliquez sur « Installer la skill ».":"cliquez sur « Vérifier Alexa »."));
                if(app!=null)app.Dispose();
            } catch{Afficher("L’outil de connexion Amazon est indisponible.",true);}
        }
        private void ChercherSkill(string action){
            _=ActionLocale(action=="configurer"?"Vérification et compilation du modèle chez Amazon…":"Vérification du compte Amazon…",
                ()=>service.Appel(action,new {skill=Identifiant()},action=="configurer"?300:80,true),r=>{
                    amazon=r;diagnosticAlexa=null;if(r.Lire("skill").Length>0)skill=r.Lire("skill");Aller(2);
                    if(r.Oui("console")&&action=="creer")Ouvrir(Console+"/create-new-skill/name");
                },false);
        }
        private void AssocierServeur(){
            if(!Services.Adresse(adresse)||Identifiant().Length<30){Afficher("Indiquez l’IPv4 du serveur et l’identifiant de la skill dans les étapes précédentes.",true);return;}
            if(etat.Oui("profil")&&!Confirmer("Remplacer l’association locale ? Il faudra reconfigurer les sorties, les pièces et le tunnel fixe. Les comptes externes seront conservés."))return;
            _=ActionLocale("Autorisez Music Assistant dans le navigateur, puis revenez ici…",
                ()=>service.Appel("connecter",new {adresse,skill=Identifiant()},350),r=>{if(r.Oui("ok"))bilan=null;});
        }
        private UIElement SortiesAudio(){
            var assoc=Bouton(etat.Oui("profil")?"Réassocier le serveur":"Associer le serveur",AssocierServeur,false,"open");
            assoc.IsEnabled=!etat.Oui("relais");
            var devices=Liste("Sortie audio du PC");
            var liste=sorties.Liste("sorties").Select(Convert.ToString).ToArray();
            foreach(var nomSortie in liste) {
                var item=new ComboBoxItem{Content=nomSortie.Replace("portaudio:directsound:",""),Tag=nomSortie};
                devices.Items.Add(item);
                if(nomSortie==(sortieChoisie??etat.Lire("sortie")))devices.SelectedItem=item;
            }
            if(devices.Items.Count==0){devices.Items.Add("Recherchez les sorties disponibles");devices.SelectedIndex=0;devices.IsEnabled=false;}
            if(devices.SelectedIndex<0)devices.Text="Choisissez les haut-parleurs";
            var activer=Bouton("Associer cette sortie",()=>{
                var item=devices.SelectedItem as ComboBoxItem;
                if(item==null){Afficher("Choisissez une sortie audio.",true);return;}
                if(!Confirmer("Utiliser « "+item.Content+" » pour le lecteur autonome de ce foyer ?"))return;
                _=ActionLocale("Appairage du lecteur Sendspin…",()=>service.Appel("associer",new {sortie=(string)item.Tag},95),r=>{if(r.Oui("ok"))bilan=null;});
            },true,"speaker");
            var scanner=Bouton("Détecter",DetecterSorties,false,"refresh");
            devices.SelectionChanged+=(s,e)=>{var sel=devices.SelectedItem as ComboBoxItem;sortieChoisie=sel==null?null:(string)sel.Tag;};
            actualiserVue+=()=>{assoc.IsEnabled=!etat.Oui("relais");activer.IsEnabled=etat.Oui("profil")&&!etat.Oui("relais")&&liste.Length>0;};
            var pieces=Bouton("Choisir les enceintes",()=>Aller(5),false,"speaker");
            actualiserVue+=()=>{
                pieces.IsEnabled=etat.Oui("profil");
                assoc.Content=etat.Oui("profil")?"Réassocier le serveur":"Associer le serveur";
            };
            return P(Presentation("cloud","Connexion du foyer","Autorisez Music Assistant dans le navigateur. Si le serveur est déjà associé, passez directement au choix des lecteurs."),
                Trou(0,11),Commandes(assoc),Filet(),
                Duo(P(T("Enceintes réseau",15,Encre,600),Trou(0,4),T("Choisissez vos pièces et leurs plafonds de volume. Pour y inclure ce PC, associez d’abord sa sortie ci-dessous.",14,Gris)),pieces),
                Filet(),T("Sortie audio Windows",15,Encre,600),Trou(0,9),
                Duo(devices,scanner),Trou(0,12),Commandes(activer),Trou(0,6),
                Aide(etat.Oui("relais")?"Le relais fonctionne. Arrêtez-le dans Réglages avant de modifier l’association.":"Sans affectation personnalisée, le salon utilise le PC. Le plafond de ce lecteur ne dépasse jamais 5 %."));
        }
        private void DetecterSorties(){
            _=ActionLocale("Lecture des sorties audio Windows…",()=>service.Appel("sorties"),r=>{
                sorties=r;Aller(vue,true);
            },false);
        }
    }
}
