using System;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.Linq;
using System.Collections.Generic;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Shapes;
using System.Windows.Automation;
using System.Windows.Media.Animation;
using System.Reflection;
using PathIO=System.IO.Path;
using ColorW=System.Windows.Media.Color;
using WButton=System.Windows.Controls.Button;
[assembly: AssemblyTitle("清水河 · 校园漫游")]
[assembly: AssemblyDescription("UE5 校园场景与飞行模式启动器")]
[assembly: AssemblyVersion("1.5.0.0")]
namespace QingCampus {
public sealed class Welcome : Window {
    const int W=1140,H=704;
    const string Paper="#FFF9EC", Soft="#CED9D4", Dim="#9BAEAA", Dark="#0E1B1E", Gold="#FFDC90", Coal="#0B191A";
    const string CN="Microsoft YaHei UI", Song="SimSun", Roman="Georgia", RomanUI="Segoe UI";
    static string Root=AppDomain.CurrentDomain.BaseDirectory;
    static string Ui=PathIO.Combine(Root,"Guide");
    readonly string[] keys={"Day","Dusk","Night"};
    readonly string[] names={"银杏大道","湖畔钟楼","西湖灯影"};
    readonly string[] tones={"白昼","黄昏","夜晚"};
    readonly string[] small={"GINKGO AVENUE","THE CLOCK TOWER","WEST LAKE"};
    readonly string[] sub={"沿着银杏树下的光斑向前，林间木屋就在路旁。","从东湖水面望向钟塔，沿湖岸追随最后一缕晚霞。","从西湖上空看彩色喷泉，沿水面寻找灯光的倒影。"};
    readonly string[] quality={"流畅  ·  720p","均衡  ·  900p","高清  ·  1080p"};
    readonly string[] qflags={"-ResX=1280 -ResY=720","-ResX=1600 -ResY=900","-ResX=1920 -ResY=1080"};
    readonly string[] settings={"sg.ShadowQuality 1,sg.EffectsQuality 1,sg.PostProcessQuality 1,r.ScreenPercentage 80","sg.ShadowQuality 2,sg.EffectsQuality 2,sg.PostProcessQuality 3,r.ScreenPercentage 100,r.Shadow.CSM.MaxCascades 2,r.Shadow.MaxCSMResolution 1536,r.Shadow.DistanceScale 0.72,r.SSR.Quality 2,r.AmbientOcclusionLevels 1","sg.ShadowQuality 3,sg.EffectsQuality 3,sg.PostProcessQuality 3,r.ScreenPercentage 100"};
    readonly double[] cardX={40,262,484};
    readonly string[] modes={"自由视角","角色飞行"};
    public readonly Canvas Page=new Canvas {Width=W,Height=H,Background=BrushOf(Dark),ClipToBounds=true};
    int choice=0,mode=0,qualityID=1,stopping=-1;
    bool places=false;
    int category=0;
    static readonly int[][] zones={new[]{21,22,0,1,2,3,4,5,6,7,8,9},new[]{10,11,12,13,14,15},new[]{16,17,18,19,20},Enumerable.Range(23,12).ToArray(),Enumerable.Range(35,12).ToArray(),Enumerable.Range(47,8).ToArray(),Enumerable.Range(55,12).ToArray(),Enumerable.Range(67,8).ToArray(),Enumerable.Range(75,7).ToArray()};
    static readonly string[] categories={"户外景点","室内空间","五处门厅","湖畔楼宇","秋景生活","桥岸湿地","场馆庭园","西湖银杏","校园日常"};
    static bool Inside(int n){return (n>=10 && n<=20) || n>=23;}
    void OpenPlaces(int tab){places=true;category=tab;Draw();}
    readonly string[][] land={
        new[]{"central","双湖鸟瞰","0","BugItGo -49400.00 70200.00 37900.00 -26.07 -57.30 0"},
        new[]{"cabins","林间木屋","9","BugItGo -10283.74 37715.89 173.00 2.70 96.88 0"},
        new[]{"cycles","林间单车","U","BugItGo -13689.52 40020.54 131.00 -3.42 -83.02 0"},
        new[]{"pathside","木屋步道","I","BugItGo -10468.11 38172.68 158.00 1.04 113.48 0"},
        new[]{"time_square","时间广场","8","BugItGo -4407.31 10873.30 161.00 3.87 125.18 0"},
        new[]{"motto","校训连廊","7","BugItGo 10717.70 -6774.90 318.00 1.90 -8.20 0"},
        new[]{"main","主楼广场","3","BugItGo -24232.10 39123.10 231.00 9.04 128.15 0"},
        new[]{"waterlight","湖心喷泉","4","BugItGo -34297.93 -4372.52 282.00 0.24 26.16 0"},
        new[]{"football","五人制球场","T","BugItGo 53641.58 21552.49 172.40 1.35 -118.00 0"},
        new[]{"tennis","网球场","Y","BugItGo 68886.99 36051.21 177.90 -0.04 107.00 0"},
        new[]{"atrium","图书馆中庭","5","BugItGo -16847.90 4874.60 902.00 15.20 -77.50 0"},
        new[]{"commons","图书馆阅览区","F1","BugItGo -18019.88 3779.08 416.40 -0.72 75.92 0"},
        new[]{"workshop","品学楼研讨室","F2","BugItGo 28835.47 -5823.46 179.60 0.32 74.41 0"},
        new[]{"seminar","立人楼研讨室","F3","BugItGo 13382.43 18228.72 179.60 0.31 141.68 0"},
        new[]{"dormitory","学知苑四人间","F4","BugItGo 18781.63 -52878.31 169.80 -1.25 -115.79 0"},
        new[]{"canteen","银桦餐厅","F5","BugItGo 2757.00 -44376.23 180.00 5.37 -68.77 0"},
        new[]{"LIB","图书馆门厅","小键盘 1","BugItGo -12781.00 6217.00 433.00 -2.00 -143.13 0"},
        new[]{"PIN","品学楼门厅","小键盘 2","BugItGo 19323.00 1320.00 191.00 -2.00 -53.93 0"},
        new[]{"LIR","立人楼门厅","小键盘 3","BugItGo 18056.00 8575.00 191.00 -2.00 82.52 0"},
        new[]{"DOR","学知苑 1 栋门厅","小键盘 4","BugItGo 16377.00 -52177.00 191.00 -2.00 66.27 0"},
        new[]{"DIN","银桦餐厅入口","小键盘 5","BugItGo 2606.00 -44175.00 191.00 -2.00 -68.84 0"},
        new[]{"avenue","银杏大道","1","BugItGo -13389.73 40444.50 178.00 10.19 -53.62 0"},
        new[]{"clock","湖畔钟楼","2","BugItGo 6991.90 44009.10 435.00 4.79 12.79 0"},
        new[]{"east_crown","钟楼穹顶","Shift + 1","BugItGo 16320.15 52249.24 3918.00 4.18 9.93 0","57.221"},
        new[]{"east_dial","钟面与指针","Shift + 2","BugItGo 19358.42 51998.18 3677.00 -2.87 33.36 0","48.456"},
        new[]{"east_bays","湖畔拱廊","Shift + 3","BugItGo 17700.00 48000.00 700.00 10.13 21.80 0","67.38"},
        new[]{"east_quay","水边平台","Shift + 4","BugItGo 15800.00 44800.00 600.00 -10.96 82.41 0","51.885"},
        new[]{"willow","湖岸柳影","Shift + 5","BugItGo 13896.27 48265.05 240.20 2.34 -1.63 0","77"},
        new[]{"boardwalk","木椅与栈道","Shift + 6","BugItGo 15921.58 48029.82 217.10 -4.13 -24.34 0","73"},
        new[]{"waterbirds","东湖水鸟","Shift + 7","BugItGo 11555.10 43107.00 87.50 -7.63 120.91 0","55.0"},
        new[]{"promenade","主楼灯径","Shift + 8","BugItGo -21511.57 46634.75 167.30 5.03 -172.66 0","78"},
        new[]{"steps","主楼石阶","Shift + 9","BugItGo -28568.86 41959.89 167.10 13.06 92.33 0","71"},
        new[]{"main_door","柱廊拱门","Shift + 0","BugItGo -28016.36 44457.48 575.00 7.94 144.70 0","79.1"},
        new[]{"arcade","品学楼连廊","Shift + T","BugItGo 15849.05 -6923.24 158.40 11.22 -19.43 0","74"},
        new[]{"basin","叠水喷泉","Shift + Y","BugItGo 12624.10 -7735.83 275.70 -9.49 61.94 0","65.4"},
        new[]{"autumnpath","银杏路缘","Shift + U","BugItGo -12828.12 40337.07 61.50 -0.86 -44.43 0","58"},
        new[]{"bough","仰望秋枝","Shift + I","BugItGo -12904.44 39336.02 218.00 42.52 156.55 0","70"},
        new[]{"hut","木屋门前","Shift + O","BugItGo -10531.16 38403.74 168.00 1.82 66.38 0","69"},
        new[]{"welcome","成电迎新牌","Shift + P","BugItGo 10917.24 -6840.37 217.20 3.13 -9.11 0","43.4"},
        new[]{"counter","借阅服务台","Shift + G","BugItGo -13287.76 6191.18 427.30 -8.09 -97.90 0","67"},
        new[]{"quiet","静读角","Shift + H","BugItGo -17905.35 2983.60 389.90 -9.93 -125.57 0","67"},
        new[]{"books","书架之间","Shift + J","BugItGo -20692.39 3678.12 420.30 -3.03 -144.82 0","73"},
        new[]{"display","信号演示","Shift + F1","BugItGo 28719.93 -5614.24 194.00 -0.16 53.06 0","68"},
        new[]{"worktable","协同设计","Shift + F2","BugItGo 13163.32 18242.53 151.50 4.47 133.25 0","68"},
        new[]{"clubs","学知苑公告栏","Shift + F3","BugItGo 16453.43 -51600.12 178.10 -3.49 133.69 0","66"},
        new[]{"window","面点窗口","Shift + F4","BugItGo 3595.90 -47670.23 185.00 6.46 -37.60 0","74"},
        new[]{"meal","午餐桌","Shift + F5","BugItGo 2788.01 -45233.21 161.20 -16.65 -64.01 0","56"},
        new[]{"westwalk","西湖木栈桥","M · 导览","BugItGo -38245.70 2932.20 228.50 -1.84 -9.02 0","73"},
        new[]{"westrail","木栏与浅岸","M · 导览","BugItGo -36398.00 3587.00 143.00 -2.43 -69.68 0","70"},
        new[]{"westisland","湖心岛双桥","M · 导览","BugItGo -41470.00 10340.00 6920.00 -35.77 -47.70 0","64"},
        new[]{"canal","红光右支渠","M · 导览","BugItGo -21949.17 -38546.59 172.80 2.53 118.97 0","70.3"},
        new[]{"ginkgobridge","银杏大道桥","M · 导览","BugItGo 12840.37 -967.81 174.20 -0.68 -133.67 0","65.7"},
        new[]{"walkers","银杏大道行人","M · 导览","BugItGo -13063.00 40261.00 154.00 -1.29 -38.66 0","60"},
        new[]{"egret","浅滩白鹭","M · 导览","BugItGo -40692.95 11445.36 69.00 -3.62 -164.05 0","39.8"},
        new[]{"lotus","荷塘新叶","M · 导览","BugItGo -41374.99 12404.37 88.60 -11.79 -134.49 0","41.2"},
        new[]{"sports","运动中心全景","M · 导览","BugItGo -26800.00 44600.00 23100.00 -30.96 53.40 0","72"},
        new[]{"arena","体育馆银顶","M · 导览","BugItGo -11975.00 65180.00 2810.00 -8.03 131.20 0","68"},
        new[]{"stand","田径场看台","M · 导览","BugItGo 18020.00 79940.00 2260.00 -6.71 -158.62 0","72"},
        new[]{"training","综合训练馆","M · 导览","BugItGo 63150.00 16200.00 3440.00 -10.30 -114.97 0","57"},
        new[]{"southtrack","体育场弯道","M · 导览","BugItGo 18311.52 82119.40 3600.00 -18.18 -146.15 0","72"},
        new[]{"northtrack","教学区田径场","M · 导览","BugItGo 68765.66 33171.73 9900.00 -28.39 -120.51 0","64"},
        new[]{"flagcourt","旗台与主楼","M · 导览","BugItGo -26022.80 37367.09 469.30 3.55 98.87 0","62"},
        new[]{"parterre","主楼花带","M · 导览","BugItGo -24590.17 41233.28 197.30 7.61 159.60 0","70"},
        new[]{"libfront","图书馆前庭","M · 导览","BugItGo -7899.51 10034.57 520.00 4.91 -141.93 0","68"},
        new[]{"libgarden","门前坡园","M · 导览","BugItGo -9660.72 6908.76 436.00 8.39 -153.94 0","76"},
        new[]{"plazalights","广场地灯","M · 导览","BugItGo -387.10 14976.73 4529.00 -35.94 -149.67 0","58"},
        new[]{"dialdetail","日晷刻度","M · 导览","BugItGo -4997.99 11542.02 411.00 -8.56 114.48 0","49"},
        new[]{"museum","电子科技博物馆","M · 导览","BugItGo -24786.501 9732.099 165.600 6.3104 -113.8081 0","88"},
        new[]{"lakegallery","西湖展廊","M · 导览","BugItGo -31962.518 6217.006 213.600 5.3831 7.1017 0","72"},
        new[]{"raft","西湖天鹅浮舍","M · 导览","BugItGo -37604.022 4675.399 137.800 -4.8618 -127.4715 0","42"},
        new[]{"swans","黑天鹅与雏鸟","M · 导览","BugItGo -38000.040 4659.175 54.600 -1.0890 -95.0232 0","67"},
        new[]{"fledglings","白羽掠波","M · 导览","BugItGo -37926.000 6121.000 235.000 -10.2468 -95.1858 0","67"},
        new[]{"ebikes","银杏树下停车处","M · 导览","BugItGo -12693.183 41228.265 129.900 -5.2184 -78.2806 0","57"},
        new[]{"leafcarpet","银杏扇叶近景","M · 导览","BugItGo -12443.599 39768.630 65.600 -49.0738 -40.8628 0","61"},
        new[]{"picnic","林间野餐","M · 导览","BugItGo -10021.076 38207.648 110.400 -15.7851 77.8707 0","65"},
        new[]{"radios","无线电小展厅","M · 导览","BugItGo -24884.605 8120.396 182.700 1.6125 -120.2687 0","71"},
        new[]{"bookhut","木屋书桌","M · 导览","BugItGo -10308.161 39056.201 211.100 -17.5128 21.7118 0","91"},
        new[]{"wavebench","品学楼实验课","M · 导览","BugItGo 28897.583 -5679.422 558.700 3.6662 80.2145 0","85"},
        new[]{"modeldesk","立人楼工作室","M · 导览","BugItGo 13244.542 18243.515 572.500 -5.1788 92.8948 0","62"},
        new[]{"roomtone","学知苑兴趣寝室","M · 导览","BugItGo 18795.798 -52905.585 491.000 0.0000 -129.1721 0","83"},
        new[]{"teashop","银桦茶铺","M · 导览","BugItGo 4797.948 -47649.341 703.700 0.5245 -68.9202 0","110"},
        new[]{"folio","图书馆西湖书展","M · 导览","BugItGo -20808.838 3704.434 913.600 2.8824 -159.8449 0","82"}
    };
    bool fullscreen=false,help=false,options=false,inPreview=false;
    Dictionary<string,ImageBrush> images=new Dictionary<string,ImageBrush>();
    static ColorW ColorOf(string c) {return (ColorW)ColorConverter.ConvertFromString(c);}
    static SolidColorBrush BrushOf(string c) {var b=new SolidColorBrush(ColorOf(c));b.Freeze();return b;}
    static LinearGradientBrush Fade(double a,params string[] colors){
        var b=new LinearGradientBrush();b.StartPoint=new Point(0,0);
        b.EndPoint=a==0?new Point(1,0):new Point(0,1);
        for(int i=0;i<colors.Length;i++) b.GradientStops.Add(new GradientStop(ColorOf(colors[i]),i/(double)(colors.Length-1)));
        b.Freeze();return b;
    }
    static T Add<T>(Canvas p,T e,double x,double y) where T:UIElement {
        Canvas.SetLeft(e,x);Canvas.SetTop(e,y);p.Children.Add(e);return e;
    }
    static Border Box(Canvas p,double x,double y,double w,double h,Brush b,double radius=0,string edge=null,double line=1){
        var z=new Border{Width=w,Height=h,Background=b,CornerRadius=new CornerRadius(radius)};
        if(edge!=null){z.BorderThickness=new Thickness(line);z.BorderBrush=BrushOf(edge);}
        return Add(p,z,x,y);
    }
    static TextBlock Text(Canvas p,string s,double x,double y,double size,string color=Paper,bool bold=false,string font=CN,double width=0,TextAlignment align=TextAlignment.Left){
        var l=new TextBlock{Text=s,FontFamily=new FontFamily(font),FontSize=size,Foreground=BrushOf(color),
                FontWeight=bold?FontWeights.SemiBold:FontWeights.Normal,TextAlignment=align,IsHitTestVisible=false};
        if(width>0)l.Width=width;
        TextOptions.SetTextFormattingMode(l,TextFormattingMode.Ideal);
        return Add(p,l,x,y);
    }
    static void Line(Canvas p,double x,double y,double x1,double y1,string c,double size=1){
        Add(p,new Line{X1=x,Y1=y,X2=x1,Y2=y1,Stroke=BrushOf(c),StrokeThickness=size,IsHitTestVisible=false},0,0);
    }
    static void Vector(Canvas p,double x,double y,string path,string c,double weight=1.5,bool fill=false) {
        var v=new System.Windows.Shapes.Path{Data=Geometry.Parse(path),Stroke=BrushOf(c),StrokeStartLineCap=PenLineCap.Round,
            StrokeEndLineCap=PenLineCap.Round,StrokeLineJoin=PenLineJoin.Round,StrokeThickness=weight,IsHitTestVisible=false};
        if(fill)v.Fill=BrushOf(c);
        Add(p,v,x,y);
    }
    static void Leaf(Canvas p,double x,double y,string c){
        Vector(p,x,y,"M 20,33 C 17,24 12,22 4,19 L 0,12 L 4,7 L 10,5 L 14,1 L 19,0 L 21,9 L 25,0 L 30,1 L 35,5 L 39,6 L 43,13 L 40,19 C 31,20 24,24 20,33 L 17,41 M 20,32 Q 21,18 11,6 M 21,31 Q 24,16 34,7 M 19,29 Q 15,19 3,12 M 22,29 Q 28,19 40,13 M 21,28 L 21,9",c,1.6);
    }
    static Canvas Hot(Canvas target,string title,double x,double y,double w,double h,Action action,bool shadow=true){
        var p=new Canvas{Width=w,Height=h,Background=Brushes.Transparent};
        var b=new WButton{Width=w,Height=h,Background=Brushes.Transparent,BorderThickness=new Thickness(0),
             Padding=new Thickness(0),Content=p,Cursor=Cursors.Hand,HorizontalContentAlignment=HorizontalAlignment.Stretch,
             VerticalContentAlignment=VerticalAlignment.Stretch};
        var t=new ControlTemplate(typeof(WButton));t.VisualTree=new FrameworkElementFactory(typeof(ContentPresenter));b.Template=t;
        AutomationProperties.SetName(b,title);
        b.Click+=delegate{action();};
        b.MouseEnter+=delegate {b.Opacity=shadow ? 0.83 : 0.92;};
        b.MouseLeave+=delegate {b.Opacity=1.0;};
        b.GotKeyboardFocus+=delegate {b.Opacity=.74;};
        b.LostKeyboardFocus+=delegate {b.Opacity=1.0;};
        Add(target,b,x,y);return p;
    }
    ImageBrush Photo(string name) {
        if(images.ContainsKey(name))return images[name];
        var bm=new BitmapImage();
        bm.BeginInit();bm.CacheOption=BitmapCacheOption.OnLoad;
        if(name.StartsWith("Places",StringComparison.Ordinal))bm.DecodePixelWidth=544;
        bm.UriSource=new Uri(PathIO.Combine(Ui,name+".png"),UriKind.Absolute);
        bm.EndInit();bm.Freeze();
        var img=new ImageBrush(bm){Stretch=Stretch.UniformToFill,AlignmentX=AlignmentX.Center,AlignmentY=AlignmentY.Center};
        img.Freeze();images.Add(name,img);return img;
    }
    string PickCard(int index){
        string path=PathIO.Combine("Places",keys[choice],land[index][0]);
        return File.Exists(PathIO.Combine(Ui,path+".png")) ? path : land[index][0];
    }
    public Welcome(bool preview) {
        inPreview=preview;
        Title="清水河 · 校园漫游 1.5";Background=BrushOf(Dark);WindowStyle=WindowStyle.None;
        WindowStartupLocation=WindowStartupLocation.CenterScreen;
        ResizeMode=ResizeMode.CanMinimize;UseLayoutRounding=true;SnapsToDevicePixels=true;
        double r=Math.Min(1.0,Math.Min((SystemParameters.WorkArea.Width-54.0)/W,(SystemParameters.WorkArea.Height-54.0)/H));
        Width=W*r;Height=H*r;Content=new Viewbox {Stretch=Stretch.Uniform,Child=Page};
        PreviewKeyDown+=Keys;
        Draw();
    }
    void Keys(object sender,KeyEventArgs e) {
        var k=e.Key;
        if(k==Key.Escape){if(help || options || places){help=false;options=false;places=false;Draw();}else Close();}
        else if(k==Key.F1 || k==Key.OemQuestion){options=false;places=false;help=!help;Draw();}
        else if(places && (k==Key.Left || k==Key.Right))OpenPlaces((category+(k==Key.Left?categories.Length-1:1))%categories.Length);
        else if(places && (k==Key.D1 || k==Key.D2 || k==Key.D3)){choice=(int)k-(int)Key.D1;Draw();}
        else if(places && (k==Key.G || k==Key.H))OpenPlaces(k==Key.H?2:0);
        else if(!help && !options && (k==Key.U || k==Key.I)) OpenPlaces(k==Key.U?7:8);
        else if(!help && !options && (k==Key.L || k==Key.P)) OpenPlaces(k==Key.L?5:6);
        else if(!help && !options && (k==Key.J || k==Key.K)) OpenPlaces(k==Key.J?3:4);
        else if(help || options || places)return;
        else if(k==Key.G || k==Key.H)OpenPlaces(k==Key.H?2:0);
        else if(k==Key.Left || k==Key.Right){choice=(choice+(k==Key.Left?2:1))%3;Draw();}
        else if(k==Key.D1 || k==Key.D2 || k==Key.D3){choice=(int)k-(int)Key.D1;Draw();}
        else if(k==Key.V){mode=1-mode;Draw();}
        else if(k==Key.Enter && !(Keyboard.FocusedElement is WButton))StartGame();
        else return;
        e.Handled=true;
    }
    void Draw() {
        var p=Page;p.Children.Clear();
        string scene=keys[choice];
        string lead=mode==1 && File.Exists(PathIO.Combine(Ui,"Air"+scene+".png"))?"Air"+scene:scene;
        Box(p,0,0,W,532,Photo(lead));
        Box(p,0,0,W,229,Fade(90,"#9E041112","#3B041112","#00041112"));
        Box(p,0,132,W,411,Fade(90,"#000D191C","#040D191C","#360C171B","#AE0C171A",Dark));
        Box(p,0,260,665,268,Fade(0,"#43091319","#0E091319","#00091319"));
        var bar=Add(p,new Border{Width=W,Height=78,Background=Brushes.Transparent},0,0);
        bar.MouseLeftButtonDown+=delegate(object sender,MouseButtonEventArgs e){if(!inPreview && e.ButtonState==MouseButtonState.Pressed)DragMove();};
        Leaf(p,41,29,Gold);
        Text(p,"清水河校园  1.5",98,27,20,Paper,true);
        Text(p,"U E S T C     /     Q I N G S H U I H E",99,57,9.2,"#ECEDE6",true,RomanUI);
        var go=Hot(p,"地标直达",690,29,117,37,delegate{OpenPlaces(7);});
        Box(go,0,0,117,37,BrushOf("#6D091B1D"),18,"#90FFDC90");
        Vector(go,18,9,"M8,20 C4,15 0,11 0,7 A8,8 0 0 1 16,7 C16,11 13,15 8,20 Z M5.4,7 A2.6,2.6 0 1 1 10.6,7 A2.6,2.6 0 1 1 5.4,7",Gold,1.35);
        Text(go,"地标直达",44,8,14,Gold);
        var k=Hot(p,"按键指南",818,29,116,37,delegate{help=true;Draw();});
        Box(k,0,0,116,37,BrushOf("#450B151B"),18,"#5BFCF8EA");
        Vector(k,15,11,"M0,1 L20,1 20,14 0,14 Z M4,5 L5,5 M9,5 L10,5 M14,5 L15,5 M5,10 L15,10",Paper,1.3);
        Text(k,"按键指南",44,8,14,Paper);
        var opt=Hot(p,"画面设置",943,29,39,37,delegate{options=true;Draw();});
        Box(opt,1,0,37,37,BrushOf("#450B151B"),19,"#5BFCF8EA");
        Vector(opt,11,11,"M0,3 L5,3 M9,3 L17,3 M5,1 L9,1 9,5 5,5 Z M0,12 L10,12 M14,12 L17,12 M10,10 L14,10 14,14 10,14 Z",Paper,1.4);
        Line(p,1001,37,1001,59,"#65FCEBD1");
        var mini=Hot(p,"最小化",1013,29,40,37,delegate{WindowState=WindowState.Minimized;});
        Line(mini,12,18,27,18,Paper,1.6);
        var closer=Hot(p,"退出",1060,29,40,37,delegate{Close();});
        Vector(closer,13,11,"M0,0 L14,14 M14,0 L0,14",Paper,1.55);
        Text(p,"0"+(choice+1).ToString()+"    /    03",44,348,13.2,Gold,true,RomanUI);
        Line(p,124,358,157,358,"#DCFFDC90",1.25);
        Text(p,small[choice],173,347,14,Gold,false,Roman);
        Text(p,names[choice],39,375,57,Paper,true,Song);
        Text(p,sub[choice],45,459,16.4,"#F1F2EB");
        var info=Hot(p,"当前画质，点击切换",856,451,245,34,delegate{options=true;Draw();});
        Text(info,(fullscreen?"全屏":"窗口")+"      /      "+quality[qualityID]+"    ▾",0,5,14,Soft,false,CN,245,TextAlignment.Right);
        Line(p,40,509,1101,509,"#37557677");
        Text(p,"选择时段",41,529,14.3,Soft,true);
        Text(p,"出发方式",759,529,14.3,Soft,true);
        Line(p,724,532,724,667,"#424D696A");
        for(int i=0;i<3;i++) {
            int j=i;bool active=i==choice;
            var card=Hot(p,tones[i]+" "+names[i],cardX[i],560,205,105,delegate{choice=j;Draw();});
            Box(card,2,2,201,101,Photo(keys[i]),9);
            Box(card,2,2,201,101,Fade(90,"#050C1314","#2A0C1314","#E30C1314"),9);
            if(!active)Box(card,2,2,201,101,BrushOf("#400C1314"),9);
            Box(card,0,0,205,105,Brushes.Transparent,10,active?Gold:"#4A95A29F",active?2.0:1.0);
            Text(card,tones[i],16,65,18,active?Gold:Paper,true);
            if(active) {
                Box(card,167,13,24,24,BrushOf(Gold),12);
                Vector(card,173,21,"M1,4 L5,8 12,0",Coal,2.0);
            }
        }
        for(int i=0;i<2;i++){
            int j=i;
            var item=Hot(p,modes[i],758+i*175,556,167,43,delegate{mode=j;Draw();});
            Box(item,0,1,167,40,BrushOf(i==mode?"#29413F":"#162A2C"),8,i==mode?"#719D8F":"#2A4343");
            Vector(item,27,13,i==0?"M0,8 Q9,-4 18,8 Q9,20 0,8 Z M6,8 A3,3 0 1 1 12,8 A3,3 0 1 1 6,8":"M0,8 L20,0 12,17 9,11 0,8 Z M9,11 L19,1",i==mode?Paper:Dim,1.45);
            Text(item,modes[i],59,10,15,i==mode?Paper:Dim,i==mode);
        }
        var launch=Hot(p,"出发",758,610,342,55,StartGame);
        Box(launch,0,0,342,55,BrushOf(Gold),9);
        Text(launch,mode==0?"开始漫游":"开始飞行",0,13,19,Coal,true,CN,332,TextAlignment.Center);
        Vector(launch,291,21,"M0,6 L21,6 M15,0 L21,6 15,12",Coal,1.8);
        if(help || options || places)foreach(var b in Page.Children.OfType<WButton>())b.IsTabStop=false;
        if(places)Landmarks();else if(help || options)Modal();
    }
    void Landmarks(){
        var blocker=Hot(Page,"返回",0,0,W,H,delegate{places=false;Draw();},false);
        Box(blocker,0,0,W,H,BrushOf("#BC081215"));
        var p=Add(Page,new Canvas {Width=970,Height=598,Background=Brushes.Transparent},85,53);
        Box(p,0,0,970,598,BrushOf("#112427"),18,"#435954");
        Text(p,"地标直达",36,13,21,Paper,true);
        Text(p,tones[choice]+"    /    "+modes[category==0?mode:0],36,45,12.5,Gold,true);
        for(int index=0;index<categories.Length;index++){
            int tab=index;
            bool active=tab==category;
            var selector=Hot(p,categories[tab],176+tab*79,21,74,38,delegate{OpenPlaces(tab);});
            Box(selector,0,0,74,38,BrushOf(active?"#334641":"#192F31"),9,active?"#BEA974":"#30474A");
            Text(selector,categories[tab],0,9,13.6,active?Gold:Soft,active,CN,74,TextAlignment.Center);
        }
        var back=Hot(p,"返回",893,18,50,50,delegate{places=false;Draw();});
        Vector(back,17,18,"M0,0 L14,14 M14,0 L0,14",Paper,1.7);
        Line(p,36,78,934,78,"#375051");
        int[] items=zones[category];
        for(int k=0;k<items.Length;k++){
            int i=items[k];
            int cols=(category==0 || category>=3)?4:category==2 && k<2?2:3;
            int row=category==2?(k<2?0:1):k/cols;
            int col=category==2 && row==1?k-2:k%cols;
            if(category==8 && items.Length==7){
                cols=k<3?3:4;row=k<3?0:1;col=k<3?k:k-3;
            }
            double w=(898.0-(cols-1)*12)/cols, h=(category==5 || category>=7)?216:(category==0 || category>=3)?140:216;
            double x=36+col*(w+12),y=94+row*(h+12);
            double keyW=category>=3?81:category==2?74:36;
            var tile=Hot(p,land[i][1],x,y,w,h,delegate{stopping=i;StartGame();stopping=-1;});
            Box(tile,0,0,w,h,Photo(PickCard(i)),9);
            Box(tile,0,0,w,h,Fade(90,"#1409181D","#05081719","#29061417","#F507181B"),9,"#504B6968");
            Box(tile,w-keyW-11,11,keyW,24,BrushOf("#D60D1E20"),6,"#687B8781");
            Text(tile,land[i][2],w-keyW-11,14,12.5,Paper,true,(category==2 || category>=5)?CN:RomanUI,keyW,TextAlignment.Center);
            Text(tile,land[i][1],15,h-40,(category==0 || category>=3)?16:18,Paper,true);
            Vector(tile,w-32,h-32,"M0,11 L10,1 M1,1 L10,1 10,10",Gold,1.65);
        }
        string hint=category>=5?"选图出发。按 1、2、3 换时段。进入后按 M 看地图，按 P 构图。":category>=3?"近景使用慢速自由视角。按 1、2、3 换时段，漫游时用图上的组合键直达。":category==0?"选择图片即可出发。按 1、2、3 切换白昼、黄昏和夜晚。":"室内自动切换到慢速自由视角。按 1、2、3 选择时段，出发后按 X 恢复巡游速度。";
        Text(p,hint,37,553,14,Soft);
        Text(p,"←  →   切换分类        Esc   返回",646,553,14,Soft,false,CN,286,TextAlignment.Right);
    }
    void Modal() {
        var layer=Hot(Page,"返回",0,0,W,H,delegate{help=false;options=false;Draw();},false);
        Box(layer,0,0,W,H,BrushOf("#BA061012"));
        var p=Add(Page,new Canvas {Width=788,Height=498,Background=Brushes.Transparent},176,97);
        Box(p,0,0,788,498,BrushOf("#112427"),19,"#475958");
        Text(p,help?"按键指南":"画面设置",38,30,26,Paper,true);
        var quit=Hot(p,"完成",717,24,45,45,delegate{help=false;options=false;Draw();});
        Vector(quit,15,15,"M0,0 L14,14 M14,0 L0,14",Paper,1.7);
        Line(p,38,89,750,89,"#375051");
        if(help) {
            var list=new []{
                new[]{"W A S D","前后左右移动"},new[]{"移动鼠标","改变视线与飞行朝向"},
                new[]{"Q  /  E","下降与上升"},new[]{"Z  /  X  /  C","慢行、巡游、加速"},
                new[]{"F6  F7  F8","白昼、黄昏、夜晚"},new[]{"V  B  N","三个时段的角色飞行"},
                new[]{"1  2  3  4","大道、钟楼、主楼、喷泉"},new[]{"5  6  7","中庭、阅览区、校训连廊"},
                new[]{"8  9  0","日晷、木屋、校园鸟瞰"},new[]{"F1  F2  F3","图书馆、品学楼、立人楼"},
                new[]{"F4  F5","四人间、银桦餐厅"},new[]{"Home","回到银杏大道"},
                new[]{"T  /  Y","五人制球场、网球场"},new[]{"U  /  I","林间单车、木屋步道"},
                new[]{"F9  /  F10","截图与确认退出"},new[]{"Alt + Enter","切换全屏与窗口"}
            };
            for(int i=0;i<list.Length;i++){
                int col=i%2,row=i/2;double x=38+col*367,y=99+row*41;
                Box(p,x,y,103,33,BrushOf("#1B3436"),6,"#334C4B");
                Text(p,list[i][0],x,y+6.6,13.7,Gold,true,CN,103,TextAlignment.Center);
                Text(p,list[i][1],x+119,y+6.2,15,Paper);
            }
            Line(p,38,431,750,431,"#375051");
            Text(p,"按 U 或 I 看新景。漫游时按 M 打开地图，C 看当前位置，X 看所选视点，F 收藏。",40,450,14,Soft);
        } else {
            Text(p,"画质",39,114,15,Soft,true);
            string[] hints={"适合低功耗模式","适合日常漫游","适合大屏和截图"};
            for(int i=0;i<3;i++){
                int j=i;
                var item=Hot(p,quality[i],39+241*i,149,228,91,delegate{qualityID=j;Draw();});
                Box(item,0,0,228,91,BrushOf(i==qualityID?"#263D3D":"#172D30"),9,i==qualityID?Gold:"#365251");
                Text(item,quality[i],16,16,17,i==qualityID?Gold:Paper,true);
                Text(item,hints[i],17,51,14,Soft);
            }
            Text(p,"窗口",39,268,15,Soft,true);
            for(int i=0;i<2;i++){
                bool z=i==1;string title=z?"全屏":"窗口模式";
                var a=Hot(p,title,39+i*241,303,228,52,delegate{fullscreen=z;Draw();});
                Box(a,0,0,228,52,BrushOf(z==fullscreen?"#263D3D":"#172D30"),9,z==fullscreen?Gold:"#365251");
                Text(a,title,0,15,16,z==fullscreen?Gold:Paper,true,CN,228,TextAlignment.Center);
            }
            Line(p,38,390,750,390,"#375051");
            Text(p,"启动时使用这里的画质。进入校园后按 Esc 可调整更多选项。",39,429,14,Soft);
            var done=Hot(p,"完成",582,413,166,46,delegate{options=false;Draw();});
            Box(done,0,0,166,46,BrushOf(Gold),8);
            Text(done,"完成",0,11,16,Coal,true,CN,166,TextAlignment.Center);
        }
    }
    string Args() {
        string game=mode==1 && !Inside(stopping)?"?game=/Game/Qing/Flight/BP_GlideMode.BP_GlideMode_C":"";
        return "/Game/Qing/Maps/"+keys[choice]+game+" -d3d11 -NoSplash -NoScreenMessages "+(fullscreen?"-fullscreen ":"-windowed ")+
               qflags[qualityID]+" -QingQuality="+qualityID+(stopping>=0?" -QingPlace="+land[stopping][0]:"")+" -ExecCmds=\""+settings[qualityID]+",t.MaxFPS 60\"";
    }
    void StartGame() {
        if(inPreview)return;
        var file=PathIO.Combine(Root,"QingCampus.exe");
        var missing=!File.Exists(file) || !Directory.Exists(PathIO.Combine(Root,"QingCampus","Content","Paks"))
                || !File.Exists(PathIO.Combine(Root,"QingCampus","Binaries","Win64","QingCampus.exe"));
        if(missing){
            MessageBox.Show("缺少运行文件。请完整解压 Windows 版，再从同一目录启动。",Title,MessageBoxButton.OK,MessageBoxImage.Warning);
            return;
        }
        try{
            var inf=new ProcessStartInfo(file,Args()) {WorkingDirectory=Root,UseShellExecute=false,WindowStyle=ProcessWindowStyle.Normal};
            Process.Start(inf);Close();
        }catch(Exception ex) {MessageBox.Show(ex.Message,Title);}
    }
    void Preview(string path) {
        Page.Measure(new Size(W,H));Page.Arrange(new Rect(0,0,W,H));Page.UpdateLayout();
        var im=new RenderTargetBitmap(W,H,96,96,PixelFormats.Pbgra32);im.Render(Page);
        var outp=new PngBitmapEncoder();outp.Frames.Add(BitmapFrame.Create(im));
        using(var f=File.Create(path))outp.Save(f);
    }
    void Test(string dir){
        Directory.CreateDirectory(dir);
        string[] pn={"Day","Dusk","Night","Air","Guide","Settings","Landmarks","Rooms","Lobbies","Lakeside","Autumn","Westwalk","Courts","GinkgoLake","CampusLife"};
        for(int i=0;i<pn.Length;i++) {
            choice=i<6?i%3:0; mode=(i==3 || i==4)?1:0; help=i==4;options=i==5;places=i>=6;category=places?i-6:0;
            Draw();Preview(PathIO.Combine(dir,pn[i]+".png"));
        }
        for(int t=1;t<3;t++){
            choice=t;
            for(int n=0;n<categories.Length;n++){
                places=true;category=n;Draw();
                Preview(PathIO.Combine(dir,pn[6+n]+"_"+keys[t]+".png"));
            }
        }
        var list=new List<string>();
        for(int t=0;t<3;t++)for(int m=0;m<2;m++)for(int q=0;q<3;q++)for(int f=0;f<2;f++){
            choice=t;mode=m;qualityID=q;fullscreen=f>0;list.Add(Args());
        }
        if(list.Distinct().Count()!=36)throw new Exception("Inconsistent settings");
        File.WriteAllLines(PathIO.Combine(dir,"profiles.txt"),list,Encoding.UTF8);
        list.Clear();choice=0;qualityID=1;fullscreen=false;mode=1;
        if(!Enumerable.SequenceEqual(zones.SelectMany(z=>z).OrderBy(i=>i),Enumerable.Range(0,land.Length)))throw new Exception("Check thumbnail coverage");
        for(int n=0;n<land.Length;n++){
            stopping=n;string command=Args();
            if(Inside(n)==command.Contains("BP_GlideMode") || !command.Contains(" -QingPlace="+land[n][0]+" "))throw new Exception("Check bookmark "+n);
            list.Add(command);
        }
        File.WriteAllLines(PathIO.Combine(dir,"landmarks.txt"),list,Encoding.UTF8);
    }
    [STAThread] public static int Main(string[] args) {
        bool check=args.Length==2 && args[0]=="--preview";
        try {
            var app=new Application();
            var w=new Welcome(check);
            if(check){w.Test(args[1]);return 0;}
            return app.Run(w);
        } catch(Exception e){
            if(check)File.WriteAllText(PathIO.Combine(Root,"PreviewError.txt"),e.ToString());
            else MessageBox.Show("无法打开校园启动器，请检查 Guide 文件夹。您也可以直接打开 QingCampus.exe。\n"+e.Message,"清水河校园");
            return 1;
        }
    }
}
}
