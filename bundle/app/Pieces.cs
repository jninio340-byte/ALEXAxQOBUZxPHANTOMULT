using System;
using System.Collections.Generic;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private UIElement Pieces(){
            if(!etat.Oui("profil")){
                return Boite(P(Presentation("server","Associez Music Assistant",
                    "Dans Installation, terminez les étapes Serveur, Qobuz et Alexa, puis associez le serveur à l’étape Audio."),
                    Trou(0,17),Commandes(Bouton("Reprendre l’installation",()=>Etape(0),true,"arrow"))));
            }
            var contenu=P();
            var resume=T("Recherche des lecteurs de Music Assistant…",14,Gris);
            var relais=P(Filet(),PiloterRelais());
            Action miseAJour=()=>{};
            actualiserVue+=()=>{
                relais.Visibility=etat.Oui("relais")||etat.Oui("restauration")?Visibility.Visible:Visibility.Collapsed;
                miseAJour();
            };
            void Detecter(){
                _=ActionLocale("Recherche des lecteurs du foyer…",()=>service.Appel("enceintes",null,25),r=>{
                    contenu.Children.Clear();
                    miseAJour=()=>{};
                    if(!r.Oui("ok")){
                        resume.Text="Vérifiez la connexion à Music Assistant et réessayez.";
                        return;
                    }
                    var lecteurs=r.Liste("enceintes").OfType<IDictionary<string,object>>().Select(v=>new Etat(v)).ToList();
                    int n=lecteurs.Count(l=>l.Oui("disponible"));
                    resume.Text=n==0?"Aucun lecteur utilisable pour le moment.":n==1?"Un lecteur disponible.":n+" lecteurs disponibles.";
                    var affectations=r.Liste("pieces").OfType<IDictionary<string,object>>().Select(v=>new Etat(v)).ToList();
                    // Avant le premier choix audio, le profil conserve le salon par défaut du mode PC.
                    if(!etat.Oui("natif")&&!etat.Oui("automatique"))affectations.RemoveAll(p=>p.Lire("cle")=="pc");
                    var salon=new ChoixSortie("Salon",lecteurs,affectations);
                    var cuisine=new ChoixSortie("Cuisine",lecteurs,affectations);
                    var conseil=T("",13,Gris,500);
                    var enregistrer=Bouton("Enregistrer les pièces",()=>EnregistrerPieces(salon,cuisine),true,"check");
                    miseAJour=()=>{
                        bool doublon=salon.Cle!=""&&salon.Cle==cuisine.Cle;
                        bool pret=salon.Valide&&cuisine.Valide&&!doublon;
                        bool actif=etat.Oui("relais")||etat.Oui("restauration");
                        conseil.Text=doublon?"Sélectionnez deux lecteurs différents.":
                            !pret?"Choisissez un lecteur disponible pour chaque pièce activée.":
                            etat.Oui("restauration")?"Restaurez la destination Alexa avant d’enregistrer.":
                            actif?"Arrêtez le relais en haut de la page avant d’enregistrer.":
                            "L’enregistrement ne modifie ni le volume actuel ni la musique en cours.";
                        conseil.Foreground=B(pret&&!actif?Gris:"#90511C");
                        relais.Visibility=actif?Visibility.Visible:Visibility.Collapsed;
                        enregistrer.IsEnabled=etat.Oui("profil")&&pret&&!actif;
                    };
                    salon.Modifie=cuisine.Modifie=miseAJour;
                    var ligne=ChoixSortie.LignePiece(T("Pièce",13,Gris,600),T("Lecteur",13,Gris,600),T("Plafond",13,Gris,600));
                    contenu.Children.Add(Boite(P(T("Lecteur par pièce",19,Encre,650),Trou(0,5),
                        T("Choisissez une sortie pour le salon. Vous pouvez aussi activer la cuisine.",14,Gris),
                        Trou(0,18),ligne,Trou(0,8),salon.Ligne,Trou(0,15),cuisine.Ligne,Trou(0,18),
                        Aide("Le plafond limite les commandes de Studio Maison. Commencez à faible volume. Le PC accepte de 1 à 5 % et les enceintes réseau de 1 à 15 %."),
                        Filet(),Duo(conseil,enregistrer))));
                    miseAJour();
                    var indisponibles=lecteurs.Where(l=>!l.Oui("disponible")).ToList();
                    if(indisponibles.Count>0){
                        var liste=P(T("Lecteurs à vérifier",17,Encre,650));
                        foreach(var appareil in indisponibles){
                            liste.Children.Add(Trou(0,10));
                            liste.Children.Add(T(ChoixSortie.Libelle(appareil),14,Encre,600));
                            liste.Children.Add(T(appareil.Lire("raison"),13,Gris));
                        }
                        contenu.Children.Add(Trou(0,15));contenu.Children.Add(Boite(liste));
                    }
                },false);
            }
            var haut=Boite(P(Duo(P(T("Enceintes du foyer",19,Encre,650),Trou(0,5),resume),
                Bouton("Actualiser les lecteurs",Detecter,false,"refresh")),Trou(0,12),
                T("Une enceinte manque ? Vérifiez le réseau et activez son protocole dans Music Assistant, sous Paramètres → Lecteurs.",14,Gris),
                Trou(0,6),Commandes(Lien("Music Assistant",()=>AccueilMA(false)),Lien("Associer la sortie du PC",()=>Etape(4),"pc")),relais));
            var lecteur=Lien("Lecteur Qobuz",()=>Aller(1),"note");lecteur.HorizontalAlignment=HorizontalAlignment.Left;
            var page=P(haut,Trou(0,15),contenu,Trou(0,12),
                Duo(lecteur,Lien("Continuer vers Démarrage",()=>Etape(5),"arrow")));
            bool charge=false;
            page.Loaded+=(s,e)=>{if(!charge){charge=true;Detecter();}};
            return page;
        }

        private sealed class ChoixSortie
        {
            public readonly string Zone;
            public readonly UIElement Ligne;
            private readonly ComboBox lecteur,plafond;
            private readonly TextBlock detail=T("",13,Gris);
            private Etat initial;
            public Action Modifie=()=>{};
            private Etat Choix {get{return (lecteur.SelectedItem as ComboBoxItem)?.Tag as Etat;}}
            public string Cle {get{return Choix?.Lire("cle")??"";}}
            public int Niveau {get{return Choix?.Oui("disponible")==true?plafond.SelectedIndex+1:0;}}
            public bool Valide {get{return Cle=="" ? Zone=="Cuisine"&&lecteur.SelectedIndex==0 : Choix.Oui("disponible")&&Niveau>0;}}
            public void ConfirmerChoix(){
                initial=Cle==""?null:new Etat{{"cle",Cle},{"plafond",Niveau}};
            }
            public static string Libelle(Etat e){
                return String.Join("  ·  ",new[]{e.Lire("nom"),e.Lire("protocole")}.Where(t=>t.Length>0));
            }
            public static Grid LignePiece(UIElement nom,UIElement sortie,UIElement volume){
                var g=Colonnes(113,12,-1,12,100);
                Placer(g,nom);Placer(g,sortie,2);Placer(g,volume,4);return g;
            }
            public ChoixSortie(string zone,List<Etat> lecteurs,List<Etat> pieces){
                Zone=zone;
                string article=zone=="Salon"?"du salon":"de la cuisine";
                lecteur=Liste("Lecteur "+article);plafond=Liste("Plafond "+article);
                initial=pieces.FirstOrDefault(e=>e.Lire("zone")==zone);
                lecteur.Items.Add(new ComboBoxItem{Content=zone=="Salon"?"Choisir un lecteur":"Désactivée"});
                lecteur.SelectedIndex=0;
                foreach(var e in lecteurs.Where(l=>l.Oui("disponible"))){
                    var item=new ComboBoxItem{Content=Libelle(e),Tag=e};
                    lecteur.Items.Add(item);
                    if(e.Lire("cle")==initial?.Lire("cle"))lecteur.SelectedItem=item;
                }
                // Ne jamais remplacer en silence une enceinte mémorisée si elle ne répond plus.
                if(initial!=null&&lecteur.SelectedIndex==0){
                    var absent=new ComboBoxItem{Content=initial.Lire("nom")+"  ·  Indisponible",Tag=initial,IsEnabled=false};
                    lecteur.Items.Add(absent);lecteur.SelectedItem=absent;
                }
                var nom=H(Badge("speaker",32,"#EDF6F2"),Trou(8),T(zone,15,Encre,600));
                detail.Margin=M(125,5);
                Ligne=P(LignePiece(nom,lecteur,plafond),detail);
                void Adapter(){
                    var e=Choix;
                    bool actif=e!=null&&e.Oui("disponible");
                    int maximum=actif?Math.Max(1,Math.Min(Cle=="pc"?5:15,(int)e.Nombre("maximum",5))):0;
                    plafond.IsEnabled=actif;
                    plafond.Opacity=actif?1:0.6;
                    plafond.ItemsSource=actif?Enumerable.Range(1,maximum).Select(i=>i+" %").ToArray():new[]{"—"};
                    int valeur=Cle==initial?.Lire("cle")?(int)initial.Nombre("plafond",5):5;
                    plafond.SelectedIndex=actif?Math.Min(maximum,Math.Max(1,valeur))-1:0;
                    lecteur.ToolTip=(lecteur.SelectedItem as ComboBoxItem)?.Content;
                    Actualiser();
                }
                lecteur.SelectionChanged+=(s,e)=>Adapter();
                plafond.SelectionChanged+=(s,e)=>Actualiser();
                Adapter();
            }
            private void Actualiser(){
                var e=Choix;
                int volume=(int)(e?.Nombre("volume",-1)??-1);
                bool tropFort=Niveau>0&&volume>Niveau;
                detail.Text=e==null?"":!e.Oui("disponible")?"Lecteur indisponible. Actualisez la liste ou choisissez une autre sortie.":
                    tropFort?"Volume actuel "+volume+" %. Baissez-le avant la lecture.":
                    volume>=0?"Volume actuel "+volume+" %.":e.Lire("raison");
                detail.Visibility=detail.Text.Length==0?Visibility.Collapsed:Visibility.Visible;
                detail.Foreground=B(tropFort||!Valide?"#90511C":Gris);
                Modifie();
            }
        }

        private void EnregistrerPieces(ChoixSortie salon,ChoixSortie cuisine){
            if(occupe||etat.Oui("relais")||etat.Oui("restauration")||!salon.Valide||!cuisine.Valide||salon.Cle==cuisine.Cle)return;
            var pieces=new[]{salon,cuisine}.Where(p=>p.Cle!="")
                .Select(p=>new{zone=p.Zone,cle=p.Cle,plafond=p.Niveau}).ToArray();
            _=ActionLocale("Enregistrement des pièces…",async ()=>{
                var r=await service.Appel("pieces",new{pieces},25);
                if(r.Oui("ok")){
                    bilan=null;
                    if(cuisine.Cle=="")pieceActive="Salon";
                    // Invalider l’ancien lecteur avant de réactiver les commandes de transport.
                    var courant=await service.Appel("etat",new {adresse,piece=pieceActive},25);
                    ChangerEtat(courant);
                    if(!courant.Oui("ok"))return Etat.Echec("Pièces enregistrées. Actualisez le tableau de bord pour vérifier les lecteurs.");
                }
                return r;
            },r=>{
                if(!r.Oui("ok"))return;
                salon.ConfirmerChoix();cuisine.ConfirmerChoix();
                Afficher("Pièces enregistrées. Démarrez le relais pour les commander avec Alexa.");
            },false);
        }
    }
}
