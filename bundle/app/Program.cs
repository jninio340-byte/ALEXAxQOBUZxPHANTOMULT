using System;
using System.IO;
using System.Reflection;
using System.Threading;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Markup;
using System.Windows.Media;
using static StudioMaison.V;
[assembly: AssemblyTitle("Studio Maison")]
[assembly: AssemblyCompany("Studio Maison")]
[assembly: AssemblyProduct("Studio Maison")]
[assembly: AssemblyVersion("1.0.0.0")]
[assembly: AssemblyFileVersion("1.0.0.0")]
[assembly: System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.8")]
namespace StudioMaison
{
    internal static class Program
    {
        internal static ResourceDictionary Styles() {
            using(var flux=typeof(Program).Assembly.GetManifestResourceStream("Styles.xaml")) {
                if (flux==null) throw new InvalidDataException("Le thème de l’application est absent.");
                return (ResourceDictionary)XamlReader.Load(flux);
            }
        }
        [STAThread]
        public static void Main(string[] args) {
            AppContext.SetSwitch("Switch.System.IO.UseLegacyPathHandling",false);
            AppContext.SetSwitch("Switch.System.IO.BlockLongPaths",false);
            try {
                var app=new Application {ShutdownMode=ShutdownMode.OnLastWindowClose};
                app.Resources.MergedDictionaries.Add(Styles());
                using(var mutex=new Mutex(true,@"Local\StudioMaison.Bureau",out bool premiere)) {
                    if(!premiere) { MessageBox.Show("Studio Maison est déjà ouvert dans cette session.","Studio Maison"); return; }
                    app.Run(new Installation());
                }
            } catch (Exception ex) {
                MessageBox.Show("Impossible d’ouvrir Studio Maison.\n"+ex.GetBaseException().Message,"Studio Maison",MessageBoxButton.OK,MessageBoxImage.Error);
            }
        }
    }

    internal sealed class Installation : Window
    {
        private readonly TextBlock statut=T("Préparation du programme…",13,Gris);
        private readonly ProgressBar progression=new ProgressBar{Minimum=0, Maximum=100, Height=7, Foreground=B(Vert), BorderThickness=new Thickness(0),Background=B(Menthe)};
        private readonly StackPanel options=P(), travail=P();
        private bool enCours;
        internal Installation(bool? dejaInstalle=null) {
            Title="Studio Maison";WindowStartupLocation=WindowStartupLocation.CenterScreen;Width=548;SizeToContent=SizeToContent.Height;
            ResizeMode=ResizeMode.CanMinimize;Background=Brushes.White;FontFamily=new FontFamily("Segoe UI");
            var bandeau=Boite(H(Badge("marque",48,"#ADFFD8","#024A3E"),Trou(14),T("Studio Maison",26,"White",700)),"#0C3B34",0,28,false);
            var installer=Bouton("Installer et ouvrir",()=>Deployer(true),true,"install");
            var fermer=Bouton("Annuler",Close);fermer.Margin=M(0,0,10);
            options.Children.Add(T("Installer Studio Maison",25,Encre,650));
            options.Children.Add(Trou(0,10));
            options.Children.Add(T("Un seul endroit pour installer votre foyer, rechercher un titre sur Qobuz et piloter le lecteur du PC.",15,Gris));
            options.Children.Add(Trou(0,21));
            options.Children.Add(Aide("Le programme s’installe pour votre session Windows. Les comptes et la machine virtuelle restent sur ce PC. Aucun logiciel serveur n’est lancé à cette étape."));
            options.Children.Add(Trou(0,24));
            var bar=H(fermer,installer);bar.HorizontalAlignment=HorizontalAlignment.Right;options.Children.Add(bar);
            travail.Children.Add(statut);travail.Children.Add(Trou(0,12));travail.Children.Add(progression);
            travail.Visibility=Visibility.Collapsed;
            var corps=P(options,travail);corps.Margin=M(29,25,29,30);
            var page=P(bandeau,corps);page.Background=Brushes.White;Content=page;
            Closing+=(s,e)=>{if(enCours)e.Cancel=true;};
            var marque=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","StudioMaison",".studio-maison.install");
            if(dejaInstalle??File.Exists(marque)) {options.Visibility=Visibility.Collapsed;travail.Visibility=Visibility.Visible;Loaded+=(s,e)=>Deployer(false);}
        }
        private void Deployer(bool raccourci) {
            if(enCours)return;
            options.Visibility=Visibility.Collapsed;travail.Visibility=Visibility.Visible;enCours=true;
            var install=new Thread(()=>{
                try {
                    string racine=Deploiement.Installer((label,n)=>Dispatcher.Invoke(()=>{statut.Text=label;progression.Value=n;}),raccourci);
                    Dispatcher.Invoke(()=>{
                        var principale=new Bureau(new Services(racine));
                        Application.Current.MainWindow=principale;principale.Show();enCours=false;Close();
                    });
                } catch(Exception ex) {
                    Dispatcher.Invoke(()=>{enCours=false;MessageBox.Show(this,ex.GetBaseException().Message,"Installation interrompue",MessageBoxButton.OK,MessageBoxImage.Warning);Close();});
                }
            });
            install.SetApartmentState(ApartmentState.STA);install.Start();
        }
    }
}
