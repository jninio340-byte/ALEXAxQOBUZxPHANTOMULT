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
        private UIElement CommandesAlexa(){
            var pieces=PiecesDuLecteur().ToArray();
            if(!etat.Oui("profil")||pieces.Length==0){
                return Boite(P(Presentation("mic","Ajoutez votre première pièce",
                    "Associez votre serveur dans Installation puis choisissez les lecteurs à commander dans Pièces."),
                    Trou(0,16),Commandes(Bouton("Choisir les pièces",()=>Aller(5),true,"speaker"),
                        Lien("Installer le foyer",()=>Etape(0),"install"))));
            }
            int maximum=(int)etat.Nombre("max_alexa",20);
            var actives=new HashSet<string>(etat.Liste("zones_alexa").OfType<string>());
            var cases=new List<CheckBox>();
            var liste=P();
            var nombre=T("",14,Vert,600);
            var aide=T("",14,Gris);
            var maj=Bouton("Synchroniser la sélection",()=>{
                var selection=cases.Where(c=>c.IsChecked==true).Select(c=>(string)c.Tag).ToArray();
                if(!Confirmer("Envoyer à Amazon les noms des "+selection.Length+" pièces cochées, leurs phrases en français et les formulations de leurs raccourcis ? "+
                   "La skill Studio Maison de développement utilisera uniquement cette sélection. Les modèles personnalisés restent protégés."))return;
                _=ActionLocale("Synchronisation avec Amazon et compilation des commandes en français…",
                    ()=>service.Appel("synchroniser",new {zones=selection},320),r=>{
                        if(!r.Oui("ok"))return;
                        bilan=null;
                        etat["zones_alexa"]=r.Liste("zones_alexa").ToArray();
                        etat["synchronise"]=true;
                        etat["modele_actuel"]=true;
                        if(r.ContainsKey("exemples_commandes"))etat["exemples_commandes"]=r["exemples_commandes"];
                        Aller(7,true);
                    });
            },true,"refresh");
            void Actualiser(){
                int n=cases.Count(c=>c.IsChecked==true);
                bool bloque=etat.Oui("relais")||etat.Oui("restauration");
                nombre.Text=n+" sur "+pieces.Length+(pieces.Length>1?" pièces":" pièce");
                nombre.Foreground=B(n>maximum?"#874416":Vert);
                maj.IsEnabled=!bloque&&n>0&&n<=maximum&&etat.Oui("profil");
                aide.Text=etat.Oui("relais")?"Arrêtez le relais avant la synchronisation.":
                    etat.Oui("restauration")?"Restaurez la destination précédente avant de synchroniser.":
                    n==0?"Cochez les pièces à commander à la voix.":
                    n>maximum?"Sélectionnez au plus "+maximum+" pièces pour cette skill.":
                    "Les pièces non cochées restent disponibles dans le lecteur Qobuz.";
                aide.Foreground=B(maj.IsEnabled?Gris:"#874416");
            }
            foreach(var p in pieces){
                string zone=p.Lire("zone");
                bool active=actives.Contains(zone);
                var caseZone=new CheckBox{Tag=zone,IsChecked=etat.Oui("synchronise")||pieces.Length>maximum?active:true,
                    Content=T(zone,15,Encre,600),VerticalContentAlignment=VerticalAlignment.Center,
                    VerticalAlignment=VerticalAlignment.Center,Padding=M(7,0,0,0)};
                AutomationProperties.SetName(caseZone,"Commander "+zone+" avec Alexa");
                caseZone.Checked+=(s,e)=>Actualiser();caseZone.Unchecked+=(s,e)=>Actualiser();
                cases.Add(caseZone);
                var statut=T(active?"Active":"À synchroniser",13,active?Vert:"#874416",600);
                var ligne=Colonnes(-2,16,-4,14,0);
                Placer(ligne,caseZone);
                Placer(ligne,T("« "+p.Lire("exemple")+" »",14,Gris),2);
                Placer(ligne,statut,4);
                liste.Children.Add(Filet());liste.Children.Add(ligne);
            }
            actualiserVue+=Actualiser;
            var choix=Commandes(Lien("Tout cocher",()=>{foreach(var c in cases)c.IsChecked=true;},"check"),
                Lien("Tout décocher",()=>{foreach(var c in cases)c.IsChecked=false;},"minus"));
            var configuration=P(
                Boite(P(Duo(P(T("Pièces à commander",19,Encre,650),Trou(0,5),
                    T("Les noms cochés et les phrases des raccourcis correspondants seront envoyés à la skill de développement du foyer.",14,Gris)),
                    Lien("Modifier les pièces",()=>Aller(5),"speaker")),
                    Trou(0,12),Duo(choix,nombre),liste,Filet(),
                    Duo(aide,maj),Trou(0,12),
                    T("Le modèle français accepte jusqu’à "+maximum+" pièces. Un changement de nom nécessite une nouvelle synchronisation.",13,Gris))),
                Trou(0,16),Boite(P(PiloterRelais(),Filet(),
                    Presentation("mic","Essai avec les enceintes","Après compilation, démarrez le relais. Dans Test, dites « ouvre studio maison » puis essayez une phrase à faible volume. Le simulateur peut lancer la musique."),
                    Trou(0,12),Commandes(Lien("Console Alexa",ConsoleAlexa),Lien("Démarrage et test",()=>Etape(5),"arrow")))));
            return P(TestVocal(configuration),Trou(0,16),configuration);
        }
    }
}
