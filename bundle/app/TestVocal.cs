using System;
using System.Collections.Generic;
using System.Linq;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private UIElement TestVocal(FrameworkElement configuration){
            var introduction=T("",14,Gris);
            var progression=new ProgressBar{Minimum=0,Maximum=1,Height=5,Foreground=B(Vert),Background=B(Menthe),BorderThickness=new Thickness(0)};
            AutomationProperties.SetName(progression,"Progression du test Alexa");
            var statut=T("",15,Encre,600);
            AutomationProperties.SetLiveSetting(statut,AutomationLiveSetting.Polite);
            var detail=T("",13,Gris);
            var lignes=P();
            var defiler=new ScrollViewer{Content=lignes,MaxHeight=276,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,
                HorizontalScrollBarVisibility=ScrollBarVisibility.Disabled};
            var resultats=new List<Etat>();
            bool actif=false,interrompre=false,fermeture=false,ecartsSeuls=false;
            int total=0,ecarts=0,local=0;
            Button filtre=null,ouvrir=null,lancer=null,arreter=null;
            filtre=Lien("Voir les écarts",()=>{ecartsSeuls=!ecartsSeuls;AfficherLignes();},"search");
            var bilanTest=P(Filet(),Duo(statut,filtre),Trou(0,7),progression,Trou(0,6),detail,defiler);
            bilanTest.Visibility=Visibility.Collapsed;
            var exemples=P();
            exemples.Visibility=Visibility.Collapsed;
            ouvrir=Lien("Voir les exemples",()=>MontrerExemples(exemples.Visibility!=Visibility.Visible),"book");
            ouvrir.HorizontalAlignment=HorizontalAlignment.Left;
            lancer=Bouton("Tester les phrases",()=>_=Tester(),true,"pulse");
            arreter=Bouton("Interrompre",()=>{
                interrompre=true;
                statut.Text="Arrêt demandé";
                detail.Text="La requête en cours va se terminer. Aucune autre phrase ne sera envoyée.";
                ActualiserTest();
            },false,"stop");
            var carte=Boite(P(Duo(P(T("Test de reconnaissance",19,Encre,650),Trou(0,5),introduction),
                P(lancer,arreter)),Trou(0,6),ouvrir,exemples,bilanTest));
            carte.Unloaded+=(s,e)=>{fermeture=true;interrompre=true;};
            actualiserVue+=ActualiserTest;

            void ActualiserTest(){
                bool pret=etat.Oui("profil")&&etat.Oui("modele_actuel");
                introduction.Text=pret?
                    "Amazon analyse les phrases écrites des pièces synchronisées, sans micro ni musique.":
                    "Synchronisez les pièces avec la version 1.3 pour vérifier les phrases dans le profileur Amazon, sans lancer de musique.";
                lancer.IsEnabled=pret&&!actif;
                lancer.Visibility=actif?Visibility.Collapsed:Visibility.Visible;
                arreter.Visibility=actif?Visibility.Visible:Visibility.Collapsed;
                arreter.IsEnabled=actif&&!interrompre;
                configuration.IsEnabled=!actif;
                ouvrir.IsEnabled=!actif;
            }
            void MontrerExemples(bool montrer){
                exemples.Children.Clear();
                exemples.Visibility=montrer?Visibility.Visible:Visibility.Collapsed;
                string texte=montrer?"Masquer les exemples":"Voir les exemples";
                ouvrir.Content=H(I("book",17),Trou(9),Ligne(texte,14,Vert,600));
                AutomationProperties.SetName(ouvrir,texte);
                if(montrer)exemples.Children.Add(ExemplesVocaux());
            }
            void AfficherLignes(){
                lignes.Children.Clear();
                foreach(var r in resultats.Where(r=>!ecartsSeuls||!r.Oui("conforme")))
                    lignes.Children.Add(LigneVocale(r));
                filtre.Visibility=ecarts>0?Visibility.Visible:Visibility.Collapsed;
                string nom=ecartsSeuls?"Toutes les phrases":"Voir les écarts";
                filtre.Content=H(I("search",16),Trou(7),Ligne(nom,14,Vert,600));
                AutomationProperties.SetName(filtre,nom);
                defiler.ScrollToTop();
            }
            void Terminer(string titre,string message,bool alerte){
                statut.Text=titre;
                statut.Foreground=B(alerte?"#874416":Vert);
                progression.Foreground=B(alerte?"#BA692B":Vert);
                progression.IsIndeterminate=false;
                detail.Text=message;
                ecartsSeuls=ecarts>0;
                AfficherLignes();
            }
            async Task Tester(){
                if(actif||occupe||fermeture||!etat.Oui("modele_actuel"))return;
                actif=true;interrompre=false;ecartsSeuls=false;
                resultats.Clear();total=ecarts=local=0;
                MontrerExemples(false);AfficherLignes();ActualiserTest();
                bilanTest.Visibility=Visibility.Visible;
                statut.Foreground=B(Encre);statut.Text="Vérification du modèle français…";
                detail.Text="Lecture de la version compilée de Studio Maison chez Amazon.";
                progression.Value=0;progression.Foreground=B(Vert);progression.IsIndeterminate=true;
                try{
                    var plan=await service.Appel("preparer_voix",null,210);
                    if(fermeture)return;
                    string version=plan.Lire("version");
                    total=(int)plan.Nombre("total");local=(int)plan.Nombre("local");
                    if(!plan.Oui("ok")||total<=0||version.Length==0){
                        Terminer("Test indisponible",plan.Lire("message").Length>0?plan.Lire("message"):
                            "Vérifiez votre connexion Amazon et la compilation de la skill.",true);
                        return;
                    }
                    progression.IsIndeterminate=false;progression.Maximum=total;
                    for(int index=0;index<total&&!interrompre;index++){
                        statut.Text="Phrase "+(index+1)+" sur "+total+"  ·  "+ecarts+(ecarts<=1?" écart":" écarts");
                        detail.Text=local+" commandes vérifiées localement. "+(index==total-1?
                            "Dernière phrase et confirmation de la version Amazon…":"Analyse des phrases par Amazon…");
                        var r=await service.Appel("tester_voix",new {version,index},index==total-1?210:50);
                        if(fermeture)return;
                        if(!r.Oui("ok")||r.Nombre("index",-1)!=index||r.Nombre("total")!=total||
                            !r.ContainsKey("conforme")||r.Lire("phrase").Length==0){
                            Terminer("Test incomplet  ·  "+resultats.Count+" sur "+total,
                                r.Lire("message").Length>0?r.Lire("message"):"Réponse indisponible. Relancez le test.",true);
                            return;
                        }
                        resultats.Add(r);progression.Value=resultats.Count;
                        if(!r.Oui("conforme")){ecarts++;filtre.Visibility=Visibility.Visible;}
                        if(!ecartsSeuls||!r.Oui("conforme"))lignes.Children.Insert(0,LigneVocale(r));
                    }
                    if(interrompre&&resultats.Count<total){
                        Terminer("Test interrompu  ·  "+resultats.Count+" sur "+total,
                            "Résultats partiels. Relancez le test pour vérifier l’ensemble du modèle.",true);
                    }else{
                        Terminer((total-ecarts)+(total-ecarts<=1?" phrase reconnue sur ":" phrases reconnues sur ")+total,
                            ecarts>0?"Vérifiez les écarts avant d’utiliser ces phrases à la voix.":
                            "Les commandes et les paramètres correspondent aux exemples testés. Essayez ensuite votre Echo à faible volume.",ecarts>0);
                    }
                }catch(Exception){
                    if(!fermeture)Terminer("Test incomplet","Impossible de poursuivre. Vérifiez la connexion Amazon et réessayez.",true);
                }finally{
                    actif=false;
                    if(!fermeture)ActualiserTest();
                }
            }
            return carte;
        }

        private static FrameworkElement LigneVocale(Etat r){
            bool bon=r.Oui("conforme");
            var contenu=P(T("« "+r.Lire("phrase")+" »",14,Encre,600));
            if(bon)contenu.Children.Add(T("Reconnu · "+r.Lire("observe"),13,Vert));
            else{
                string resultat=r.Lire("classe")=="refus"?"Non reconnu":"Confusion";
                contenu.Children.Add(T(resultat+"  ·  Attendu — "+r.Lire("attendu"),13,"#874416",600));
                contenu.Children.Add(T("Réponse d’Alexa — "+r.Lire("observe"),13,Gris));
                if(r.Lire("conseil").Length>0)contenu.Children.Add(T(r.Lire("conseil"),13,Encre,500));
            }
            var ligne=Colonnes(30,11,-1);
            Placer(ligne,bon?Badge("check",30):Badge("info",30,"#FFE5D3","#874416"));
            Placer(ligne,contenu,2);
            var bloc=Boite(ligne,bon?"#F2F9F6":"#FFF5EA",9,12,false);
            bloc.Margin=M(0,9,5,0);
            return bloc;
        }

        private UIElement ExemplesVocaux(){
            var exemples=etat.Liste("exemples_commandes").OfType<IDictionary<string,object>>().Select(e=>new Etat(e)).ToList();
            var lignes=P();
            if(exemples.Count>0&&etat.Oui("modele_actuel")){
                lignes.Children.Add(T("Dites « ouvre studio maison », puis essayez une phrase de votre foyer.",14,Gris));
                foreach(var ex in exemples){
                    var ligne=Colonnes(-2,14,-4);
                    Placer(ligne,T(ex.Lire("action"),14,Encre,600));
                    Placer(ligne,T("« "+ex.Lire("phrase")+" »",14,Gris),2);
                    ligne.Margin=M(0,11);lignes.Children.Add(ligne);
                }
            }else{
                lignes.Children.Add(T("Après synchronisation, vous retrouverez ici les phrases de vos pièces.",14,Gris));
                lignes.Children.Add(Trou(0,10));
                lignes.Children.Add(T("Selon vos lecteurs, demandez la lecture aléatoire, la répétition du titre ou de la file, le mode muet ou le retour du son. Identifiez un morceau, ajoutez-le aux favoris ou ajoutez un titre à la file.",14,Encre));
                lignes.Children.Add(Trou(0,8));
                lignes.Children.Add(T("Vous pouvez aussi programmer un arrêt, transférer la musique vers une pièce libre ou demander une diffusion dans plusieurs pièces.",14,Encre));
            }
            return Boite(lignes,"#F3F8F6",9,14,false);
        }
    }
}
