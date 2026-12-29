using System;
using System.Diagnostics;
using System.IO;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Media.Effects;

namespace AortaSetup
{
    internal enum Page { Welcome, Options, Work, Done, Manage, Remove, Error }

    internal sealed class Wizard : Window
    {
        const int W=620, H=664;
        const string Ink="#FFF5EE", Soft="#C8BCC4", Red="#FF8898", Paper="#151317";
        readonly Grid shell = new Grid { Width=W+36, Height=H+36 };
        readonly Canvas card = new Canvas { Width=W, Height=H };
        readonly Canvas body = new Canvas { Width=W, Height=H };
        readonly bool motion;
        Operation action;
        Page page;
        TextBlock progress;
        bool desktop, reboot;
        string error;
        Action back;

        static SolidColorBrush Brush(string hex)
        {
            return new SolidColorBrush((Color)ColorConverter.ConvertFromString(hex));
        }

        static BitmapImage Art(string name)
        {
            using (var stream=Package.Resource(name)) {
                var image = new BitmapImage();
                image.BeginInit();
                image.StreamSource=stream;
                image.CacheOption=BitmapCacheOption.OnLoad;
                image.EndInit();
                image.Freeze();
                return image;
            }
        }

        static T Put<T>(Canvas canvas, T item, double x, double y) where T : FrameworkElement
        {
            Canvas.SetLeft(item,x);
            Canvas.SetTop(item,y);
            canvas.Children.Add(item);
            return item;
        }

        internal Wizard(bool capture=false)
        {
            motion = !capture && SystemParameters.ClientAreaAnimation;
            using(var style=Package.Resource("Theme.xaml")) Resources=(ResourceDictionary)XamlReader.Load(style);
            Title="Aorta Setup";
            Icon=Art("mark.png");
            FontFamily=new FontFamily("Segoe UI");
            WindowStyle=WindowStyle.None;
            ResizeMode=ResizeMode.NoResize;
            AllowsTransparency=true;
            Background=Brushes.Transparent;
            WindowStartupLocation=WindowStartupLocation.CenterScreen;
            var area=SystemParameters.WorkArea;
            double fit=capture ? 1 : Math.Min(1,Math.Min((area.Height-4)/shell.Height,(area.Width-4)/shell.Width));
            Width=shell.Width*fit;
            Height=shell.Height*fit;
            Content=new Viewbox { Child=shell, Stretch=Stretch.Uniform };
            shell.Children.Add(new Border { Width=W, Height=H, CornerRadius=new CornerRadius(34),
                Background=Brush(Paper), Effect=new DropShadowEffect { BlurRadius=18, ShadowDepth=4, Opacity=.58 } });
            shell.Children.Add(card);
            card.Clip=new RectangleGeometry(new Rect(0,0,W,H),34,34);
            var sky=Put(card,new Image { Width=W, Height=H, Source=new Night().Draw() },0,0);
            RenderOptions.SetBitmapScalingMode(sky,BitmapScalingMode.NearestNeighbor);
            sky.MouseLeftButtonDown+=(s,e)=>DragMove();
            Put(card,body,0,0);
            Put(card,new Border { Width=W,Height=H,CornerRadius=new CornerRadius(34),BorderThickness=new Thickness(1),
                BorderBrush=Brush("#30FFE5D8"),IsHitTestVisible=false },0,0);
            Closing+=(s,e)=>e.Cancel=page==Page.Work;
            PreviewKeyDown+=(s,e)=>{
                if(e.Key==Key.Escape && page!=Page.Work) {
                    e.Handled=true;
                    if(back!=null) back(); else Close();
                }
            };
            if(!capture) Start();
        }

        void Start()
        {
            try {
                action=Package.Detect();
                ShowPage(action==Operation.Repair ? Page.Manage : Page.Welcome);
            } catch(Exception e) { Fail(e); }
        }

        TextBlock Text(string text, double y, double size, string color=Ink, bool bold=false, double width=526)
        {
            return Put(body,new TextBlock {
                Text=text, Width=width, Foreground=Brush(color), FontSize=size, TextAlignment=TextAlignment.Center,
                FontWeight=bold ? FontWeights.Bold : FontWeights.Normal, TextWrapping=TextWrapping.Wrap
            }, (W-width)/2, y);
        }

        Button ButtonAt(string label, double x, double y, double width, double height, Action click,
                        string background="Transparent", string color=Ink)
        {
            var button=Put(body,new Button { Width=width, Height=height, Content=label,
                Background=Brush(background), Foreground=Brush(color), Padding=new Thickness(0) },x,y);
            AutomationProperties.SetName(button,label);
            button.Click+=(s,e)=>click();
            return button;
        }

        void Primary(string label, Action click, bool arrow=true)
        {
            var button=ButtonAt(label,194,585,232,60,click,Red,"#291017");
            button.IsDefault=true;
            button.FontSize=18;
            if(arrow) {
                var line=new StackPanel { Orientation=Orientation.Horizontal };
                line.Children.Add(new TextBlock { Text=label, VerticalAlignment=VerticalAlignment.Center });
                line.Children.Add(new System.Windows.Shapes.Path {
                    Data=Geometry.Parse("M 0,8 H 17 M 10,1 L 17,8 10,15"), Stroke=button.Foreground, StrokeThickness=2,
                    Margin=new Thickness(14,2,0,0), VerticalAlignment=VerticalAlignment.Center });
                button.Content=line;
            }
        }

        void Header(int step, Action goBack=null)
        {
            back=goBack;
            if(goBack!=null) ButtonAt("‹  Back",14,12,94,42,goBack,"#AD170F18");
            if(page!=Page.Work) {
                var close=ButtonAt("×",561,12,44,44,Close,"#AD170F18");
                close.FontSize=23;
                close.FontWeight=FontWeights.Normal;
                AutomationProperties.SetName(close,"Close");
            }
            if(step<0) return;
            var track=new StackPanel { Orientation=Orientation.Horizontal };
            for(int i=0;i<4;i++) {
                track.Children.Add(new Border { Width=step==i ? 33 : 17, Height=4, Margin=new Thickness(3,0,3,0),
                    Background=Brush(step>=i ? Ink : "#66695366"), CornerRadius=new CornerRadius(2) });
            }
            Put(body,track,256,31);
            AutomationProperties.SetName(track,"Step " + (step+1) + " of 4");
        }

        void Mark(double y, double size)
        {
            var icon=Put(body,new Image { Source=Icon, Width=size, Height=size,
                Effect=new DropShadowEffect { BlurRadius=18, ShadowDepth=3, Opacity=.48, Color=Colors.Black }
            }, (W-size)/2,y);
            if(!motion) return;
            var beat=new DoubleAnimationUsingKeyFrames { RepeatBehavior=RepeatBehavior.Forever };
            double[] times={0,.15,.28,.39,.55,1.7}, scales={1,1.055,1,1.025,1,1};
            for(int i=0;i<times.Length;i++)
                beat.KeyFrames.Add(new LinearDoubleKeyFrame(scales[i], KeyTime.FromTimeSpan(TimeSpan.FromSeconds(times[i]))));
            var transform=new ScaleTransform();
            icon.RenderTransformOrigin=new Point(.5,.5);
            icon.RenderTransform=transform;
            transform.BeginAnimation(ScaleTransform.ScaleXProperty,beat);
            transform.BeginAnimation(ScaleTransform.ScaleYProperty,beat);
        }

        void ShowPage(Page next)
        {
            page=next;
            body.Children.Clear();
            bool update=action==Operation.Update;
            switch(next) {
                case Page.Welcome:
                    Header(0);
                    Mark(297,82);
                    Text(update ? "Update Aorta" : "Welcome to Aorta",399,34,Ink,true);
                    Text(update ? "Keep your themes, preferences and projects." : "A desktop code editor built with Blood.",458,17,Soft);
                    Text("v"+Build.Version+"   /   Windows x64",505,13,"#B09DA9").FontFamily=new FontFamily("Consolas");
                    Primary("Continue",()=>ShowPage(Page.Options));
                    break;
                case Page.Options:
                    Header(1,()=>ShowPage(Page.Welcome));
                    Text(update ? "Update Aorta" : "Install Aorta",306,32,Ink,true);
                    Text(update ? "Your current shortcut choices will be kept." : "Setup adds Aorta to your Start menu for this account.",364,16,Soft);
                    Text("INSTALL LOCATION",424,12,Red,true);
                    var folder=Text(Package.Root,449,15,Ink,false,550);
                    folder.FontFamily=new FontFamily("Consolas");
                    folder.MaxHeight=58;
                    folder.TextTrimming=TextTrimming.CharacterEllipsis;
                    folder.ToolTip=Package.Root;
                    if(!update) {
                        var choice=new CheckBox { Content="Create a desktop shortcut", IsChecked=desktop };
                        choice.Checked+=(s,e)=>desktop=true;
                        choice.Unchecked+=(s,e)=>desktop=false;
                        var row=new StackPanel { Width=W };
                        choice.HorizontalAlignment=HorizontalAlignment.Center;
                        row.Children.Add(choice);
                        Put(body,row,0,514);
                    }
                    Primary(update ? "Update Aorta" : "Install Aorta",Run);
                    break;
                case Page.Manage:
                    Header(-1);
                    Mark(291,74);
                    Text("Manage Aorta",387,32,Ink,true);
                    Text("Repair missing files or remove Aorta from this account.",448,16,Soft);
                    ButtonAt("Uninstall Aorta",223,507,174,46,()=>ShowPage(Page.Remove),"Transparent",Red);
                    Primary("Repair Aorta",Run);
                    break;
                case Page.Remove:
                    Header(-1,()=>ShowPage(Page.Manage));
                    Mark(301,76);
                    Text("Uninstall Aorta?",401,32,Ink,true);
                    Text("Setup will remove the editor and its shortcuts.\nYour files and preferences will stay on this PC.",463,16,Soft);
                    Primary("Uninstall",()=>{ action=Operation.Remove; Run(); },false);
                    break;
                case Page.Work:
                    Header(2);
                    Mark(294,74);
                    string verb=action==Operation.Install ? "Installing" : update ? "Updating" :
                                action==Operation.Repair ? "Repairing" : "Removing";
                    Text(verb+" Aorta",391,32,Ink,true);
                    progress=Text("Checking the installation package",451,16,Soft);
                    var line=Put(body,new Canvas { Width=360, Height=5, ClipToBounds=true, Background=Brush("#392832") },130,526);
                    var pulse=Put(line,new Border { Width=110,Height=5,Background=Brush(Red),CornerRadius=new CornerRadius(3) },125,0);
                    if(motion) pulse.BeginAnimation(Canvas.LeftProperty,new DoubleAnimation(-110,360,TimeSpan.FromSeconds(1.3))
                        { RepeatBehavior=RepeatBehavior.Forever });
                    break;
                case Page.Done:
                    bool removed=action==Operation.Remove;
                    Header(removed ? -1 : 3);
                    Mark(302,80);
                    Text(removed ? "Aorta was removed" : "Aorta is ready",407,33,Ink,true);
                    Text(reboot ? "Restart Windows to finish setup." : removed ? "Your files and preferences are still here." :
                        "You can open Aorta anytime from the Start menu.",470,16,Soft);
                    if(removed || reboot) Primary("Done",Close,false);
                    else {
                        ButtonAt("Close",18,591,99,48,Close,"Transparent",Soft);
                        Primary("Launch Aorta",Launch);
                    }
                    break;
                case Page.Error:
                    Header(-1);
                    Text("Setup needs attention",351,30,Ink,true);
                    var message=Text(error,421,16,Soft,false,468);
                    message.MaxHeight=134;
                    message.TextTrimming=TextTrimming.CharacterEllipsis;
                    message.ToolTip=error;
                    Primary("Try again",Start,false);
                    break;
            }
            if(next!=Page.Done && next!=Page.Work) ButtonAt("Cancel",18,591,99,48,Close,"Transparent",Soft);
            if(motion) body.BeginAnimation(OpacityProperty,new DoubleAnimation(.3,1,TimeSpan.FromMilliseconds(200)));
        }

        void Fail(Exception e)
        {
            error=e.Message;
            ShowPage(Page.Error);
        }

        async void Run()
        {
            if(page==Page.Work) return;
            ShowPage(Page.Work);
            try {
                reboot=await Task.Run(()=>Package.Run(action,desktop,
                    label=>Dispatcher.BeginInvoke(new Action(()=>progress.Text=label))));
                ShowPage(Page.Done);
            } catch(Exception e) { Fail(e); }
        }

        void Launch()
        {
            try {
                Process.Start(new ProcessStartInfo(Package.Editor) {
                    UseShellExecute=false, WorkingDirectory=Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments)
                });
                Close();
            } catch(Exception e) { Fail(e); }
        }

#if SCREENSHOTS
        internal void Capture(string output)
        {
            Directory.CreateDirectory(output);
            void Save(string name, Page view, Operation operation) {
                action=operation;
                error="Save your work and close Aorta before continuing.";
                desktop=true;
                ShowPage(view);
                shell.Measure(new Size(shell.Width,shell.Height));
                shell.Arrange(new Rect(0,0,shell.Width,shell.Height));
                shell.UpdateLayout();
                var image=new RenderTargetBitmap((int)shell.Width,(int)shell.Height,96,96,PixelFormats.Pbgra32);
                image.Render(shell);
                var png=new PngBitmapEncoder();
                png.Frames.Add(BitmapFrame.Create(image));
                using(var file=File.Create(Path.Combine(output,name+".png"))) png.Save(file);
            }
            foreach(Page view in Enum.GetValues(typeof(Page)))
                Save(view.ToString(), view, view==Page.Manage || view==Page.Remove ? Operation.Repair : Operation.Install);
            Save("Repair", Page.Work, Operation.Repair);
            Save("Update", Page.Welcome, Operation.Update);
            Save("UpdateOptions", Page.Options, Operation.Update);
            Save("Updating", Page.Work, Operation.Update);
            Save("Removing", Page.Work, Operation.Remove);
            Save("Removed", Page.Done, Operation.Remove);
        }
#endif
        [STAThread]
        static int Main(string[] args)
        {
            try {
                if(args.Length==1 && args[0]=="--verify") {
                    using(var input=Package.Resource("Aorta.msi")) Package.Verify(input);
                    return 0;
                }
                var app=new Application();
#if SCREENSHOTS
                new Wizard(true).Capture(args[0]);
                return 0;
#else
                using(var mutex=new Mutex(true,@"Local\GridShift.Aorta.Setup",out bool acquired)) {
                    if(!acquired) { MessageBox.Show("Aorta Setup is already running.","Aorta Setup"); return 1; }
                    return app.Run(new Wizard());
                }
#endif
            } catch(Exception e) {
                if(args.Length==0) MessageBox.Show(e.Message,"Aorta Setup",MessageBoxButton.OK,MessageBoxImage.Error);
                else Console.Error.WriteLine(e);
                return 1;
            }
        }
    }
}
