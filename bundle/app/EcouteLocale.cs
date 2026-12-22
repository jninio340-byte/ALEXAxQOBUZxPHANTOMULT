using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Runtime.InteropServices;
using System.Speech.Recognition;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using static StudioMaison.V;

namespace StudioMaison
{
    internal sealed partial class Bureau
    {
        private SpeechRecognitionEngine micro;
        private Button voyantMicro;
        private string pieceMicro,signatureMicro;
        private string messageMicro="Microphone coupé.";
        private int dureeMicro;
        private bool reveilEnCours;
        private readonly Stopwatch dernierReveil=new Stopwatch();

        // Hors de la surface désactivée pendant les opérations sur le foyer.
        private UIElement VoyantMicro(){
            voyantMicro=Bouton("Couper le microphone",()=>ArreterMicro());
            voyantMicro.Content=H(I("mic",17,"#8B3216"),Trou(8),T("Micro actif  ·  Couper",13,"#8B3216",650));
            voyantMicro.Padding=M(6,9,6,9);voyantMicro.Background=B("#FFE3CF");
            voyantMicro.BorderBrush=B("#FFBD9B");voyantMicro.Margin=M(0,0,0,6);
            voyantMicro.Visibility=Visibility.Collapsed;
            AutomationProperties.SetLiveSetting(voyantMicro,AutomationLiveSetting.Assertive);
            PreviewKeyDown+=(s,e)=>{
                if(micro!=null&&e.Key==Key.Escape){e.Handled=true;ArreterMicro();}
            };
            Closing+=(s,e)=>ArreterMicro();
            Closed+=(s,e)=>ArreterMicro();
            StateChanged+=(s,e)=>{if(WindowState==WindowState.Minimized)ArreterMicro("Microphone coupé à la réduction de la fenêtre.");};
            IsVisibleChanged+=(s,e)=>{if(!IsVisible)ArreterMicro();};
            return voyantMicro;
        }

        private static RecognizerInfo MoteurLocal(){
            try{
                // Ne pas confier l’audio à un moteur tiers enregistré dans SAPI.
                var disponibles=SpeechRecognitionEngine.InstalledRecognizers().Where(r=>
                    r.AdditionalInfo.ContainsKey("Desktop")&&r.AdditionalInfo.TryGetValue("Vendor",out var editeur)
                    &&String.Equals(editeur,"Microsoft",StringComparison.OrdinalIgnoreCase)).ToArray();
                return disponibles.FirstOrDefault(r=>r.Culture.Name=="fr-FR")
                    ??disponibles.FirstOrDefault(r=>r.Culture.Name=="en-US");
            }catch(Exception){return null;}
        }

        private static SpeechRecognitionEngine PreparerMicro(RecognizerInfo info){
            var moteur=new SpeechRecognitionEngine(info);
            try{
                var mots=new GrammarBuilder{Culture=info.Culture};
                // Des alternatives proches réduisent les déclenchements sur « Alex » ou « Alexis ».
                mots.Append(new Choices("Alexa","Alex","Alexis","Alexia","Alexei","Alice","Alexander","Alexandra"));
                moteur.LoadGrammar(new Grammar(mots));
                moteur.EndSilenceTimeout=TimeSpan.FromMilliseconds(190);
                moteur.EndSilenceTimeoutAmbiguous=TimeSpan.FromMilliseconds(300);
                return moteur;
            }catch{moteur.Dispose();throw;}
        }

        private Etat ConfigurationMicro(){
            object valeur;
            return etat.TryGetValue("conversation",out valeur)&&valeur is IDictionary<string,object> options
                   ?new Etat(options):new Etat();
        }
        private string SignatureMicro(string zone){
            var options=ConfigurationMicro();
            var mode=options.Lire("mode");
            var piece=Piece(zone);
            if(!etat.Oui("profil")||!etat.Oui("relais")||piece==null||
               (mode!="pause"&&mode!="attenuation")||!options.Liste("zones").OfType<string>().Contains(zone))return null;
            return String.Join("\n",etat.Lire("skill"),etat.Lire("adresse"),piece.Lire("cle"),etat.Lire("sortie"),
                zone,mode,options.Lire("reprise"),options.Lire("delai"),options.Lire("reduction"));
        }
        private void VerifierMicro(){
            if(micro!=null&&signatureMicro!=SignatureMicro(pieceMicro))
                ArreterMicro("Microphone coupé. Vérifiez le relais et les réglages de la pièce.");
        }
        private void ArreterMicro(string message="Microphone coupé."){
            var courant=micro;
            if(courant==null)return;
            micro=null;pieceMicro=signatureMicro=null;
            courant.SpeechRecognized-=MotReconnu;
            courant.RecognizeCompleted-=EcouteTerminee;
            try{courant.RecognizeAsyncCancel();}
            catch(Exception e)when(e is InvalidOperationException||e is COMException){}
            try{courant.Dispose();}
            catch(Exception e)when(e is InvalidOperationException||e is COMException){
                message="Le moteur Windows ne répond plus. Fermez Studio Maison et vérifiez le périphérique.";
            }
            dernierReveil.Reset();
            voyantMicro.Visibility=Visibility.Collapsed;
            Title="Studio Maison";
            messageMicro=message;
            if(!ferme)actualiserVue();
        }
        private void DemarrerMicro(RecognizerInfo info,string zone,int duree){
            string signature=SignatureMicro(zone);
            if(micro!=null||occupe||signature==null||info==null||duree<3||duree>20||
                ferme||!IsVisible||WindowState==WindowState.Minimized)return;
            if(!Confirmer("Activer le micro par défaut du PC pour détecter « Alexa » dans la pièce « "+zone+
                " » ? Le traitement reste sur ce PC. Réduisez ou fermez la fenêtre, ou appuyez sur Échap pour couper le micro."))return;
            if(ferme||!IsVisible||WindowState==WindowState.Minimized||signature!=SignatureMicro(zone))return;
            try{
                micro=PreparerMicro(info);
                pieceMicro=zone;dureeMicro=duree;signatureMicro=signature;
                micro.SpeechRecognized+=MotReconnu;
                micro.RecognizeCompleted+=EcouteTerminee;
                voyantMicro.Visibility=Visibility.Visible;
                voyantMicro.ToolTip="Détection locale dans la pièce « "+zone+" » · Couper avec Échap";
                Title="Studio Maison  ·  Micro actif";
                micro.SetInputToDefaultAudioDevice();
                micro.RecognizeAsync(RecognizeMode.Multiple);
                messageMicro="Micro actif pour « "+zone+" ». Prononcez « Alexa », puis marquez une courte pause.";
            }catch(Exception){
                ArreterMicro();
                messageMicro="Écoute indisponible. Vérifiez le microphone par défaut et les autorisations des applications de bureau dans Windows.";
            }
            actualiserVue();
        }
        private void EcouteTerminee(object sender,RecognizeCompletedEventArgs e){
            if(Dispatcher.HasShutdownStarted)return;
            Dispatcher.BeginInvoke(new Action(()=>{
                if(sender==micro)ArreterMicro("L’écoute a été interrompue. Vérifiez le microphone par défaut.");
            }));
        }
        private void MotReconnu(object sender,SpeechRecognizedEventArgs e){
            // Ni son ni transcription ne quittent le moteur de reconnaissance Windows.
            if(Dispatcher.HasShutdownStarted||e.Result==null||!(e.Result.Confidence>=0.80f)||
               !String.Equals(e.Result.Text,"Alexa",StringComparison.OrdinalIgnoreCase))return;
            Dispatcher.BeginInvoke(new Action(()=>_=ReveilMicro(sender)));
        }
        private async System.Threading.Tasks.Task ReveilMicro(object source){
            VerifierMicro();
            if(ferme||source!=micro||micro==null||reveilEnCours||
               (dernierReveil.IsRunning&&dernierReveil.Elapsed.TotalSeconds<dureeMicro))return;
            dernierReveil.Restart();
            reveilEnCours=true;
            try{
                var resultat=await service.Appel("reveil_local",new {zone=pieceMicro,duree=dureeMicro},12);
                if(ferme||source!=micro)return;
                messageMicro=resultat.Oui("ok")?"« Alexa » détecté à "+DateTime.Now.ToString("HH:mm:ss")+
                    ". "+resultat.Lire("message"):resultat.Lire("message");
                actualiserVue();
            }catch(Exception){
                if(source==micro)ArreterMicro("Microphone coupé. Le relais n’a pas répondu.");
            }finally{reveilEnCours=false;}
        }

        private UIElement EcouteLocale(){
            var info=MoteurLocal();
            var piece=Liste("Pièce du microphone");
            var duree=Liste("Durée de l’interruption locale");
            duree.ItemsSource=Enumerable.Range(3,18).Select(n=>n+" s").ToArray();
            duree.SelectedIndex=(micro==null?8:dureeMicro)-3;
            var etatMicro=T("",15,Encre,600);
            var indication=T("",14,Gris);
            var explication=T("",14,Gris);
            var consentement=new CheckBox{Content=T("J’autorise l’écoute du mot « Alexa » sur le micro de ce PC pour cette session.",14,Encre,500),
                VerticalContentAlignment=VerticalAlignment.Center,Padding=M(6,0)};
            AutomationProperties.SetName(consentement,"Autoriser l’écoute locale pour cette session");
            var demarrer=Bouton("Activer le micro",()=>{
                if(consentement.IsChecked==true&&piece.SelectedIndex>0)
                    DemarrerMicro(info,piece.SelectedItem as string,duree.SelectedIndex+3);
            },true,"mic");
            var arreter=Bouton("Couper le micro",()=>ArreterMicro(),false,"stop");
            var choix=Colonnes(-2,14,-1);
            Placer(choix,Etiquette("Pièce du microphone",piece));Placer(choix,Etiquette("Durée de l’interruption",duree),2);
            void ActualiserBouton(){
                demarrer.IsEnabled=info!=null&&micro==null&&consentement.IsChecked==true&&
                    piece.SelectedIndex>0&&piece.SelectedItem is string zone&&SignatureMicro(zone)!=null;
            }
            void AnnulerAccord(){consentement.IsChecked=false;ActualiserBouton();}
            consentement.Checked+=(s,e)=>ActualiserBouton();
            consentement.Unchecked+=(s,e)=>ActualiserBouton();
            piece.SelectionChanged+=(s,e)=>AnnulerAccord();
            duree.SelectionChanged+=(s,e)=>AnnulerAccord();
            string[] zones=null;
            actualiserVue+=()=>{
                var options=ConfigurationMicro();
                var nouveaux=options.Liste("zones").OfType<string>().Where(n=>Piece(n)!=null).ToArray();
                bool actif=micro!=null;
                if(zones==null||!zones.SequenceEqual(nouveaux)){
                    zones=nouveaux;piece.ItemsSource=new[]{"Choisir une pièce"}.Concat(zones).ToArray();
                    piece.SelectedIndex=Array.IndexOf(zones,pieceMicro)+1;
                    AnnulerAccord();
                }
                bool pause=options.Lire("mode")=="pause",attenuer=options.Lire("mode")=="attenuation";
                bool pret=info!=null&&etat.Oui("relais")&&etat.Oui("profil")&&zones.Length>0&&(pause||attenuer);
                if(!pret||actif)AnnulerAccord();
                choix.IsEnabled=pret&&!actif;
                consentement.IsEnabled=pret;
                consentement.Visibility=demarrer.Visibility=actif?Visibility.Collapsed:Visibility.Visible;
                arreter.Visibility=actif?Visibility.Visible:Visibility.Collapsed;
                etatMicro.Text=messageMicro;
                etatMicro.Foreground=B(actif?"#99421A":Encre);
                indication.Text=info==null?"Installez un moteur de reconnaissance vocale Windows de bureau en français ou en anglais américain.":
                    !etat.Oui("profil")?"Associez d’abord le serveur dans Installation.":
                    !pause&&!attenuer||zones.Length==0?"Choisissez le mode et les pièces de l’interruption dans Conversation.":
                    !etat.Oui("relais")?"Démarrez le relais 1.4 pour activer la détection locale.":
                    (pause?"Pause de la musique":"Réduction du volume de "+options.Lire("reduction")+" %")+
                    (options.Oui("reprise")?". Retour après la durée choisie et le délai de "+options.Lire("delai")+" s.":". Retour automatique désactivé.");
                explication.Text=info==null?"Moteur non disponible.":info.Culture.Name=="fr-FR"?
                    "Moteur local Windows en français.":"Moteur local Windows en anglais américain. La détection peut être moins précise en français.";
                ActualiserBouton();
            };
            return P(Boite(P(Duo(P(etatMicro,Trou(0,6),indication),arreter),Trou(0,11),
                    Commandes(Lien("Réglages de conversation",()=>Aller(8),"settings")))),
                Trou(0,16),Boite(P(Presentation("mic","Détection du mot « Alexa »",
                    "Le microphone du PC repère le mot, même pour une question comme la météo. Il ne reçoit aucun signal d’activation de l’Echo et peut se tromper."),
                    Trou(0,10),explication,Filet(),choix,Trou(0,15),
                    Aide("La voix est traitée sur ce PC. Aucun son ni texte n’est enregistré. Seules la pièce et la durée sont transmises au relais local."),
                    Trou(0,16),consentement,Trou(0,14),Commandes(demarrer),Trou(0,3),
                    T("Coupez le micro dans la barre latérale ou avec Échap. Réduire ou fermer la fenêtre arrête l’écoute. Elle reste désactivée au prochain lancement.",13,Gris))));
        }
    }
}
