using System;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Automation;
using System.Windows.Media;
using System.Windows.Shapes;
using System.Windows.Input;

namespace StudioMaison
{
    internal static class V
    {
        public const string Vert="#006F58", Menthe="#DDF5EC", Encre="#122D29", Gris="#566B66", Trait="#DCE5E1", Papier="#F4F7F6";
        public static Brush B(string couleur) { var b=new SolidColorBrush((Color)ColorConverter.ConvertFromString(couleur)); b.Freeze(); return b; }
        public static Thickness M(double g=0,double h=0,double d=0,double b=0) {return new Thickness(g,h,d,b);}
        public static TextBlock T(string texte,double taille=14,string couleur=Encre,int poids=400){
            return new TextBlock{Text=texte, FontSize=taille, Foreground=B(couleur),FontWeight=FontWeight.FromOpenTypeWeight(poids),
                    VerticalAlignment=VerticalAlignment.Center,TextWrapping=TextWrapping.Wrap};
        }
        public static TextBlock Ligne(string texte,double taille=14,string couleur=Encre,int poids=400) {
            var t=T(texte,taille,couleur,poids); t.TextWrapping=TextWrapping.NoWrap; t.TextTrimming=TextTrimming.CharacterEllipsis;return t;
        }
        public static StackPanel P(params UIElement[] enfants) {
            var p=new StackPanel();foreach(var el in enfants) if(el!=null)p.Children.Add(el);return p;
        }
        public static StackPanel H(params UIElement[] enfants) {
            var p=P(enfants);p.Orientation=Orientation.Horizontal;p.VerticalAlignment=VerticalAlignment.Center;return p;
        }
        public static FrameworkElement Trou(double x=0,double y=0) {return new Border{Width=x,Height=y};}
        public static Border Boite(UIElement contenu,string fond="White",double r=14,double interieur=20,bool bord=true){
            return new Border {Child=contenu, Background=B(fond), CornerRadius=new CornerRadius(r), Padding=new Thickness(interieur),
                BorderBrush=B(Trait),BorderThickness=new Thickness(bord?1:0)};
        }
        public static Grid Colonnes(params double[] largeurs) {
            var p=new Grid();foreach(double v in largeurs)p.ColumnDefinitions.Add(new ColumnDefinition{Width=v<0?new GridLength(-v,GridUnitType.Star):v==0?GridLength.Auto:new GridLength(v)});return p;
        }
        public static void Placer(Grid grille,UIElement elt,int col=0,int ligne=0) {
            Grid.SetColumn(elt,col);Grid.SetRow(elt,ligne);grille.Children.Add(elt);
        }
        public static Grid Duo(UIElement gauche,UIElement droite,double espace=14) {
            var g=Colonnes(-1,espace,0);Placer(g,gauche);Placer(g,droite,2);return g;
        }
        public static Border Filet(){return new Border{Height=1,Background=B(Trait),Margin=M(0,14,0,14)};}
        private static readonly Dictionary<string,string> Dessins=new Dictionary<string,string> {
            {"marque","M3 10V14 M7.5 6V18 M12 2V22 M16.5 5V19 M21 9V15"},
            {"home","M3 10 L12 2 21 10 V21 H15 V14 H9 V21 H3 Z"},
            {"grid","M3 3H10V10H3Z M14 3H21V10H14Z M3 14H10V21H3Z M14 14H21V21H14Z"},
            {"note","M9 17V5L21 2V15 M9 9L21 6 M9 17A3.5 3 0 1 1 8.999 16.99 M21 15A3.5 3 0 1 1 20.999 14.99"},
            {"settings","M3 6H7 M11 6H21 M3 18H13 M17 18H21 M3 12H14 M18 12H21 M11 6 A2 2 0 1 1 10.999 5.99 M18 12 A2 2 0 1 1 17.999 11.99 M17 18 A2 2 0 1 1 16.999 17.99"},
            {"install","M4 5L12 1L20 5V18L12 23L4 18Z M4 5L12 10L20 5 M12 10V23 M8 3L16 7"},
            {"pulse","M2 12H6L10 3L14 21L18 12H22"},
            {"refresh","M21 3V9H15 M3 21V15H9 M20 9C17 1 6 1 3 10 M4 15C7 23 18 23 21 14"},
            {"volume","M2 9H6L12 4V20L6 15H2Z M16 8Q20 12 16 16 M19 5Q26 12 19 19"},
            {"speaker","M6 2H18Q20 2 20 4V20Q20 22 18 22H6Q4 22 4 20V4Q4 2 6 2Z M14 7 A2 2 0 1 1 13.999 6.99 M16 15A4 4 0 1 1 15.999 14.99"},
            {"server","M2 3H22V10H2Z M2 14H22V21H2Z M6 6.5H7 M6 17.5H7"},
            {"cloud","M6 18C0 18 0 9 6 9C8 0 20 3 19 11C24 11 24 18 19 18Z"},
            {"discussion","M4 3H20Q22 3 22 5V15Q22 17 20 17H10L4 22V17H3Q2 17 2 15V5Q2 3 4 3Z M6 8H18 M6 12H14"},
            {"flash","M14 2L4 14H11L10 22L20 10H13Z"},
            {"ecoute","M3 9V15 M7 5V19 M11 8V16 M15 2V22 M19 7V17 M23 10V14"},
            {"skill","M12 2L21 6V12Q21 18 12 22Q3 18 3 12V6Z M8 12L11 15L16 9"},
            {"maison","M2 11L12 2L22 11 M5 9V21H19V9 M8 12Q12 8 16 12 M10 15Q12 13 14 15 M12 18V17"},
            {"mic","M8 5 A4 4 0 0 1 16 5V11A4 4 0 0 1 8 11Z M4 10V11A8 8 0 0 0 20 11V10 M12 19V23 M8 23H16"},
            {"open","M13 3H21V11 M21 3L10 14 M17 14V20Q17 21 16 21H4Q3 21 3 20V8Q3 7 4 7H10"},
            {"check","M4 12L9 17L20 6"},
            {"next","M4 4V20L16 12Z M20 4V20"},
            {"prev","M20 4V20L8 12Z M4 4V20"},
            {"play","M6 3L21 12L6 21Z"},
            {"pause","M5 4H9V20H5Z M15 4H19V20H15Z"},
            {"stop","M5 5H19V19H5Z"},
            {"arrow","M3 12H21M14 5L21 12L14 19"},
            {"back","M21 12H3M10 5L3 12L10 19"},
            {"right","M9 5L16 12L9 19"},
            {"search","M18 10A8 8 0 1 1 17.999 9.99 M16 16L22 22"},
            {"plus","M4 12H20 M12 4V20"}, {"minus","M4 12H20"},
            {"book","M12 6Q6 2 2 5V20Q6 17 12 21Q18 17 22 20V5Q18 2 12 6V21"},
            {"info","M22 12A10 10 0 1 1 21.999 11.99 M12 11V17 M12 7V7.3"},
            {"pc","M2 3H22V17H2Z M12 17V21M7 21H17"}
        };
        public static Viewbox I(string nom, double taille=19,string couleur=Vert) {
            bool plein=nom=="prev"||nom=="next"||nom=="play"||nom=="pause"||nom=="stop";
            var dessin=new Path { Data=Geometry.Parse(Dessins[nom]),Stroke=B(couleur), Fill=plein?B(couleur):null,
                StrokeThickness=nom=="marque"?2.45:1.75,StrokeStartLineCap=PenLineCap.Round,StrokeEndLineCap=PenLineCap.Round,StrokeLineJoin=PenLineJoin.Round};
            var c=new Canvas{Width=24,Height=24};c.Children.Add(dessin);
            return new Viewbox{Width=taille,Height=taille,Child=c,VerticalAlignment=VerticalAlignment.Center};
        }
        public static Border Badge(string picto, double taille=40,string fond=Menthe,string couleur=Vert) {
            var b=Boite(I(picto,taille*.54,couleur),fond,11,0,false);b.Width=b.Height=taille;b.VerticalAlignment=VerticalAlignment.Center;return b;
        }
        public static Button Bouton(string nom,Action clic,bool principal=false,string icone=null){
            var b=new Button();
            if(principal){b.Background=B(Vert);b.Foreground=Brushes.White;b.BorderThickness=new Thickness(0);}
            b.Content=icone==null?(object)nom:H(I(icone,17,principal?"White":Vert),Trou(9),Ligne(nom,14,principal?"White":Encre,600));
            AutomationProperties.SetName(b,nom);b.Click+=(s,e)=>clic();return b;
        }
        public static Button Picto(string nom,string dessin,Action clic,double taille=38,bool sombre=false) {
            var b=Bouton(nom,clic); b.Content=I(dessin,taille*.50,sombre?"White":Vert);
            b.Width=b.Height=b.MinHeight=taille;b.Padding=new Thickness(0);b.ToolTip=nom;
            if(sombre){b.Background=Brushes.Transparent;b.BorderBrush=Brushes.Transparent;}
            return b;
        }
        public static Button Lien(string nom,Action clic,string icone="open") {
            var b=Bouton(nom,clic,false,icone); b.Background=Brushes.Transparent;b.BorderThickness=new Thickness(0);b.Padding=M(5,6,5,6);b.MinHeight=33;return b;
        }
        public static Border Aide(string message,bool erreur=false) {
            var g=Colonnes(20,10,-1);Placer(g,I("info",18,erreur?"#9B461B":Vert));Placer(g,T(message,13,erreur?"#833D16":"#20554D"),2);
            return Boite(g,erreur?"#FFF0E1":"#E7F5EF",9,13,false);
        }
        public static TextBox Champ(string nom,string valeur="",int limite=120){
            var b=new TextBox{Text=valeur,MaxLength=limite};AutomationProperties.SetName(b,nom);return b;
        }
        public static ComboBox Liste(string nom){
            var b=new ComboBox();AutomationProperties.SetName(b,nom);return b;
        }
        public static UIElement Etiquette(string nom,UIElement champ){return P(T(nom,14,Encre,600),Trou(0,7),champ);}
        public static FrameworkElement Disque(double taille) {
            var c=new Canvas{Width=180,Height=180};
            Action<double,double,string,double> cercle=(centre,rayon,teinte,epaisseur)=>{
                var e=new Ellipse{Width=rayon*2,Height=rayon*2};Canvas.SetTop(e,centre-rayon);Canvas.SetLeft(e,centre-rayon);
                if(epaisseur>0){e.Stroke=B(teinte);e.StrokeThickness=epaisseur;}else e.Fill=B(teinte);
                c.Children.Add(e);
            };
            cercle(90,89,"#071E1C",0);
            for(double d=86;d>=36;d-=3.25)cercle(90,d,"#55377868",.85);
            var reflets=new Path {Data=Geometry.Parse("M90 90L12 47A89 89 0 0 1 50 11Z M90 90L168 133A89 89 0 0 1 130 169Z"),Fill=B("#225CBEA0")};
            c.Children.Add(reflets);
            cercle(90,34,"#92E3BE",0);cercle(90,29,"#6FBE9D",1);cercle(90,10,"#6FBE9D",1);cercle(90,4.5,"#0C3D35",0);
            return new Viewbox{Width=taille,Height=taille,Child=c,VerticalAlignment=VerticalAlignment.Center};
        }
    }
}
