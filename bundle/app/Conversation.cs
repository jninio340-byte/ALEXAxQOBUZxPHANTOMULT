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
        private bool modificationsConversation;

        private UIElement Conversation(){
            modificationsConversation=false;
            if(!etat.Oui("profil")){
                return Boite(P(Presentation("mic","Connectez votre foyer",
                    "Associez votre serveur dans Installation, puis configurez les pièces à commander avec Alexa."),
                    Trou(0,14),Commandes(Bouton("Reprendre l’installation",()=>Etape(0),true,"arrow"))));
            }
            return P(ReglagesConversation(),Trou(0,16),AssociationsEcho(),Trou(0,10),
                Commandes(Lien("Commandes Alexa",()=>Aller(7),"mic"),
                    Lien("Raccourcis",()=>Aller(9),"arrow"),Lien("Écoute locale",()=>Aller(10),"pc")));
        }

        private static void SelectionConversation(Button bouton,bool actif){
            bouton.Background=B(actif?Menthe:"White");
            bouton.BorderBrush=B(actif?"#72B9A5":Trait);
            bouton.Foreground=B(actif?Vert:Encre);
            AutomationProperties.SetItemStatus(bouton,actif?"Sélectionné":"Non sélectionné");
        }

        private static void InterrupteurConversation(Button bouton,bool actif,bool feminin=false){
            var statut=(actif?"Activé":"Désactivé")+(feminin?"e":"");
            if(AutomationProperties.GetItemStatus(bouton)==statut)return;
            var point=Boite(null,"White",8,0,false);
            point.Width=point.Height=14;
            point.HorizontalAlignment=actif?HorizontalAlignment.Right:HorizontalAlignment.Left;
            var piste=Boite(point,actif?Vert:"#718680",10,3,false);
            piste.Width=35;piste.Height=20;
            bouton.Content=H(Ligne(statut,14,actif?Vert:Gris,600),Trou(9),piste);
            bouton.Padding=M(8,5,8,5);bouton.BorderThickness=new Thickness(0);
            AutomationProperties.SetItemStatus(bouton,statut);
        }

        private UIElement ReglagesConversation(){
            var initial=etat.TryGetValue("conversation",out var configuration)&&configuration is IDictionary<string,object> donnees
                ? new Etat(donnees):new Etat();
            var pieces=PiecesDuLecteur().Select(p=>p.Lire("zone")).ToArray();
            var sorties=affectationsAffichees;
            var retenues=new HashSet<string>();
            var selectionInitiale=new HashSet<string>();
            var choix=new Dictionary<string,Button>();
            var modes=new Dictionary<string,Button>();
            string mode="aucun";
            bool enchainer=false,reprise=false;
            Action miseAJour=null;
            var dialogue=Bouton("Enchaîner les commandes",()=>{enchainer=!enchainer;miseAJour();});
            var restaurer=Bouton("Reprise automatique",()=>{reprise=!reprise;miseAJour();});
            var reduction=new Slider{Minimum=20,Maximum=100,TickFrequency=1,IsSnapToTickEnabled=true,
                IsMoveToPointEnabled=true,IsSelectionRangeEnabled=true,SelectionStart=20,
                SmallChange=1,LargeChange=10,VerticalAlignment=VerticalAlignment.Center,Foreground=B(Vert)};
            reduction.Resources[SystemColors.HighlightBrushKey]=B(Vert);
            AutomationProperties.SetName(reduction,"Réduction du volume");
            var niveau=T("",15,Vert,600);niveau.MinWidth=50;niveau.TextAlignment=TextAlignment.Right;
            var baisse=Colonnes(-3,12,-4,10,0);
            Placer(baisse,T("Réduction progressive",14,Encre,600));Placer(baisse,reduction,2);Placer(baisse,niveau,4);
            baisse.Margin=M(0,14);
            var delai=Liste("Délai de reprise");
            delai.ItemsSource=Enumerable.Range(0,11).Select(s=>s==0?"Sans délai":s+" s").ToArray();
            delai.Width=125;
            var ajustement=H(T("Délai",14,Gris),Trou(9),delai);
            var conseil=T("",13,Gris);
            var zones=new WrapPanel();
            foreach(string nom in pieces){
                var b=Bouton("Inclure "+nom,()=>{
                    if(!retenues.Add(nom))retenues.Remove(nom);
                    miseAJour();
                });
                b.Padding=M(11,5,11,5);b.Margin=M(0,0,8,7);b.MinHeight=34;
                b.Content=nom;choix.Add(nom,b);zones.Children.Add(b);
            }
            var liste=new ScrollViewer{Content=zones,MaxHeight=128,HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled,
                VerticalScrollBarVisibility=ScrollBarVisibility.Auto};
            var zoneChoix=P(Trou(0,14),T("Pièces concernées",14,Encre,600),Trou(0,8),liste,
                pieces.Length==0?Lien("Ajouter une pièce",()=>Aller(5),"speaker"):null,
                T("Un Echo associé agit uniquement sur sa pièce si elle est sélectionnée. Un Echo non associé agit sur toutes les pièces sélectionnées.",13,Gris),
                Filet(),Duo(H(T("Reprise automatique",14,Encre,600),Trou(8),restaurer),ajustement),
                Trou(0,3),conseil);
            Button Mode(string valeur,string texte){
                var b=Bouton(texte,()=>{mode=valeur;miseAJour();});
                b.Padding=M(13,7,13,7);b.MinHeight=36;modes.Add(valeur,b);return b;
            }
            var groupe=H(Mode("aucun","Inchangé"),Trou(7),Mode("pause","Pause"),Trou(7),Mode("attenuation","Atténuer"));
            var statut=T("",13,Gris);
            var annuler=Lien("Annuler",()=>Charger(),"back");
            Button enregistrer=null;
            enregistrer=Bouton("Enregistrer les réglages",Enregistrer,true,"check");
            int Pourcentage()=>(int)Math.Round(reduction.Value);
            string[] Selection()=>pieces.Where(retenues.Contains).ToArray();
            void Charger(){
                enchainer=initial.Oui("enchainer");
                mode=modes.ContainsKey(initial.Lire("mode"))?initial.Lire("mode"):"aucun";
                reprise=!initial.ContainsKey("reprise")||initial.Oui("reprise");
                reduction.Value=initial.Nombre("reduction",60);
                delai.SelectedIndex=Math.Max(0,Math.Min(10,(int)initial.Nombre("delai",2)));
                selectionInitiale=new HashSet<string>(initial.Liste("zones").OfType<string>());
                selectionInitiale.IntersectWith(pieces);
                retenues=new HashSet<string>(selectionInitiale);
                miseAJour();
            }
            void Actualiser(){
                bool interruption=mode!="aucun";
                bool invalide=interruption&&retenues.Count==0;
                bool changement=!etat.Oui("profil")||sorties!=affectationsAffichees;
                modificationsConversation=enchainer!=initial.Oui("enchainer")||
                    mode!=(initial.ContainsKey("mode")?initial.Lire("mode"):"aucun")||
                    reprise!=(!initial.ContainsKey("reprise")||initial.Oui("reprise"))||
                    Pourcentage()!=initial.Nombre("reduction",60)||delai.SelectedIndex!=initial.Nombre("delai",2)||
                    !retenues.SetEquals(selectionInitiale);
                InterrupteurConversation(dialogue,enchainer);
                InterrupteurConversation(restaurer,reprise,true);
                foreach(var m in modes)SelectionConversation(m.Value,m.Key==mode);
                foreach(var c in choix)SelectionConversation(c.Value,retenues.Contains(c.Key));
                reduction.SelectionEnd=reduction.Value;niveau.Text=Pourcentage()+" %";
                baisse.Visibility=mode=="attenuation"?Visibility.Visible:Visibility.Collapsed;
                zoneChoix.Visibility=interruption?Visibility.Visible:Visibility.Collapsed;
                ajustement.Visibility=reprise?Visibility.Visible:Visibility.Collapsed;
                conseil.Text=reprise?"Le délai commence en fin de session. Alexa peut encore parler à la reprise. Une pause volontaire reste en vigueur.":
                    mode=="pause"?"La musique restera en pause après la conversation.":"Le volume restera réduit après la conversation.";
                conseil.Foreground=B(reprise?Gris:"#874416");
                statut.Text=changement?"La sélection a changé. Rouvrez cette page.":invalide?"Choisissez au moins une pièce.":
                    modificationsConversation?"Modifications à enregistrer.":"Réglages de ce foyer.";
                statut.Foreground=B(invalide||changement?"#874416":Gris);
                annuler.Visibility=modificationsConversation?Visibility.Visible:Visibility.Collapsed;
                enregistrer.IsEnabled=modificationsConversation&&!invalide&&!changement;
            }
            void Enregistrer(){
                Actualiser();
                if(!enregistrer.IsEnabled)return;
                var demande=new {enchainer,mode,reduction=Pourcentage(),reprise,delai=delai.SelectedIndex,zones=Selection()};
                _=ActionLocale("Enregistrement des réglages de conversation…",
                    ()=>service.Appel("conversation",demande,25),r=>{
                        if(!r.Oui("ok")||!r.TryGetValue("conversation",out var valeur)||!(valeur is IDictionary<string,object> d))return;
                        initial=new Etat(d);etat["conversation"]=initial;Charger();
                    });
            }
            miseAJour=Actualiser;
            Charger();
            delai.SelectionChanged+=(s,e)=>Actualiser();
            reduction.ValueChanged+=(s,e)=>Actualiser();
            actualiserVue+=Actualiser;
            return Boite(P(Duo(P(T("Enchaîner les commandes",19,Encre,650),Trou(0,5),
                    T("Dites « Alexa, Studio Maison », puis votre commande. Alexa peut écouter la suivante pendant quelques secondes.",14,Gris)),dialogue),
                Filet(),Duo(T("Pendant la conversation",16,Encre,650),groupe),Trou(0,7),
                T("La musique réagit à l’ouverture de Studio Maison. Pour détecter le mot « Alexa » avec le micro du PC, utilisez Écoute locale.",14,Gris),
                baisse,zoneChoix,Filet(),Duo(statut,H(annuler,Trou(8),enregistrer))));
        }

        private UIElement AssociationsEcho(){
            var liste=P();
            var info=T("",14,Gris);
            var nom=Champ("Nom de cet Echo","",48);
            var piece=Liste("Pièce de cet Echo");
            string candidat="";
            bool detection=false,expiree=false;
            string[] zones=Array.Empty<string>(),dernieresLignes=Array.Empty<string>();
            var detecter=Bouton("Détecter un Echo",()=>Envoyer("detecter_echo",null),false,"search");
            var annuler=Lien("Annuler la détection",()=>Envoyer("annuler_echo",null),"back");
            var associer=Bouton("Associer cet Echo",Associer,true,"check");
            var entree=Colonnes(-3,12,-3,12,0);
            Placer(entree,Etiquette("Nom de cet Echo",nom));
            Placer(entree,Etiquette("Pièce de cet Echo",piece),2);
            associer.VerticalAlignment=VerticalAlignment.Bottom;Placer(entree,associer,4);
            entree.Margin=M(0,15);
            var configurer=Lien("Configurer les pièces vocales",()=>Aller(7),"mic");
            var activer=Lien("Ouvrir les réglages du relais",()=>Aller(3),"settings");

            void Envoyer(string action,object demande){
                _=ActionLocale("Mise à jour des appareils du foyer…",()=>service.Appel(action,demande,25),r=>{
                    if(!r.Oui("ok"))return;
                    detection=expiree=false;
                    foreach(var cle in new[]{"echos","attente_echo","candidat_echo"})
                        if(r.TryGetValue(cle,out var valeur))etat[cle]=valeur;
                    actualiserVue();
                });
            }
            void Associer(){
                if(candidat.Length==0||candidat!=etat.Lire("candidat_echo")||piece.SelectedIndex<1||nom.Text.Trim().Length==0)return;
                Envoyer("associer_echo",new {cle=candidat,nom=nom.Text.Trim(),zone=(string)piece.SelectedItem});
            }
            void Verifier(){
                associer.IsEnabled=candidat.Length>0&&piece.SelectedIndex>0&&nom.Text.Trim().Length>0&&etat.Oui("profil");
            }
            void Actualiser(){
                var echos=etat.Liste("echos").OfType<IDictionary<string,object>>().Select(e=>new Etat(e)).ToList();
                var signature=echos.SelectMany(e=>new[]{e.Lire("cle"),e.Lire("nom"),e.Lire("zone"),e.Lire("valide")}).ToArray();
                if(!dernieresLignes.SequenceEqual(signature)){
                    dernieresLignes=signature;liste.Children.Clear();
                    foreach(var echo in echos){
                        string id=echo.Lire("cle"),lieu=echo.Lire("zone"),appareil=echo.Lire("nom");
                        bool valide=!echo.ContainsKey("valide")||echo.Oui("valide");
                        var retirer=Lien("Retirer",()=>{
                            if(Confirmer("Retirer l’association de « "+appareil+" » à la pièce « "+lieu+" » ?"))
                                Envoyer("oublier_echo",new {cle=id});
                        },"minus");
                        AutomationProperties.SetName(retirer,"Retirer "+appareil);
                        var ligne=Colonnes(30,10,-1,12,-1,12,0);
                        Placer(ligne,Badge("mic",30));Placer(ligne,T(appareil,14,Encre,600),2);
                        Placer(ligne,T(valide?lieu:lieu+" · À réassocier",14,valide?Gris:"#874416"),4);Placer(ligne,retirer,6);
                        liste.Children.Add(Filet());liste.Children.Add(ligne);
                    }
                }
                bool attente=etat.Oui("attente_echo");
                bool actif=etat.Oui("relais")&&(etat.Oui("connecte")||etat.Oui("routage"));
                var autorisees=etat.Liste("zones_alexa").OfType<string>().ToArray();
                string cle=etat.Lire("candidat_echo");
                if(cle!=candidat||!zones.SequenceEqual(autorisees)){
                    candidat=cle;zones=autorisees;
                    nom.Text="";
                    piece.ItemsSource=new[]{"Choisir une pièce"}.Concat(zones).ToArray();
                    piece.SelectedIndex=0;
                }
                bool trouve=candidat.Length>0;
                if(detection&&!attente&&!trouve)expiree=true;
                detection=attente||trouve;
                entree.Visibility=trouve?Visibility.Visible:Visibility.Collapsed;
                annuler.Visibility=attente||trouve?Visibility.Visible:Visibility.Collapsed;
                detecter.Visibility=attente||trouve?Visibility.Collapsed:Visibility.Visible;
                detecter.IsEnabled=etat.Oui("profil")&&actif&&zones.Length>0;
                configurer.Visibility=zones.Length==0?Visibility.Visible:Visibility.Collapsed;
                activer.Visibility=!actif&&zones.Length>0?Visibility.Visible:Visibility.Collapsed;
                info.Text=trouve?"Appareil détecté. Vérifiez que vous venez d’ouvrir Studio Maison sur le bon Echo, puis indiquez son nom et sa pièce.":
                    attente?"Dans les 90 secondes, dites « Alexa, Studio Maison » sur l’Echo à associer. Évitez les autres Echo pendant cette étape.":
                    expiree?"Détection expirée ou plusieurs appareils détectés. Relancez la détection sur un seul Echo.":
                    zones.Length==0?"Synchronisez d’abord une ou plusieurs pièces avec Alexa.":
                    !actif?"Démarrez le relais et attendez la connexion à Alexa avant la détection.":
                    "Sans pièce précisée, un Echo associé commande sa pièce. Le nom que vous prononcez reste prioritaire.";
                info.Foreground=B(attente||trouve?Vert:expiree?"#874416":Gris);
                Verifier();
            }
            piece.SelectionChanged+=(s,e)=>Verifier();
            nom.TextChanged+=(s,e)=>Verifier();
            actualiserVue+=Actualiser;
            return Boite(P(Duo(T("Echo et pièces",19,Encre,650),H(detecter,annuler)),Trou(0,6),info,entree,
                Commandes(configurer,activer),liste));
        }
    }
}
