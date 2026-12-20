using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows;
using System.Windows.Automation;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Markup;
using System.Windows.Media;
using System.Windows.Media.Animation;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using Shape = System.Windows.Shapes.Path;

class Status {
    public string service{get;set;} public string wa{get;set;} public string mcp{get;set;}
    public bool owned{get;set;} public bool retry{get;set;} public bool show{get;set;}
    public bool paused{get;set;} public string startup{get;set;} public string startup_note{get;set;}
    public bool can_uninstall{get;set;}
    public string hint{get;set;} public string time{get;set;} public string qr{get;set;}
    public string helper{get;set;} public string busy{get;set;} public string[] events{get;set;}
}

partial class MonitorView {
    const string mint="#59E5B0", soft="#ABB5BA", white="#F3F6F7", ink="#0C3025";
    const string url="http://127.0.0.1:18457/mcp";
    const string amber="#FFC377", red="#FF9C90";
    readonly Window win;
    readonly Signal art=new Signal();
    Status s;
    string current="Home", action="check", history="",lastQr=null;
    string accountAction="";
    int client;
    bool confirming, waiting, openingQR, uninstalling;
    readonly TextBlock[] states=new TextBlock[3], titles=new TextBlock[3];
    readonly Border[] dots=new Border[3];
    readonly Button[] clients=new Button[3];
    readonly JavaScriptSerializer json=new JavaScriptSerializer();
    readonly DispatcherTimer feedback=new DispatcherTimer { Interval=TimeSpan.FromMilliseconds(1800) };
    static readonly Dictionary<string,string> paths=new Dictionary<string,string>{
        {"Overview","M3,3H10V10H3Z M14,3H21V10H14Z M3,14H10V21H3Z M14,14H21V21H14Z"},
        {"Agents","M14 3v4m5-4v4M11 7h11v3a5.5 5.5 0 0 1-11 0Z M16.5 15.5V17a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4v-3 M2 11h4v3H2Z"},
        {"Activity","M2 12H7L10 4L14 20L17 12H22"},
        {"Settings","M10 2H14L14.5 4.6L16.2 5.3L18.5 3.8L21.3 6.6L19.9 8.9L20.6 10.5L23 11V14.5L20.5 15L19.7 16.7L21.1 18.9L18.5 21.5L16.1 20.2L14.5 20.9L14 23H10L9.5 20.9L7.9 20.2L5.5 21.5L2.9 18.9L4.3 16.7L3.5 15L1 14.5V11L3.4 10.5L4.1 8.9L2.7 6.6L5.5 3.8L7.8 5.3L9.5 4.6Z M8.2 12.5A3.8 3.8 0 1 0 15.8 12.5A3.8 3.8 0 1 0 8.2 12.5Z"},
        {"server","M5 3H19Q21 3 21 5V9Q21 11 19 11H5Q3 11 3 9V5Q3 3 5 3Z M5 13H19Q21 13 21 15V19Q21 21 19 21H5Q3 21 3 19V15Q3 13 5 13Z M7 7H8 M7 17H8"},
        {"phone","M8 2H16Q18.5 2 18.5 4.5V19.5Q18.5 22 16 22H8Q5.5 22 5.5 19.5V4.5Q5.5 2 8 2Z M10.5 18.5H13.5"},
        {"shield","M12 2Q16 5 20 5.5V11C20 16 18 19 12 22C6 19 4 16 4 11V5.5Q8 5 12 2Z M8.5 12L11 14.5L16 9.5"},
        {"refresh","M20 10A8.3 8.3 0 0 0 5 7L3 10 M3 5V10H8 M4 14A8.3 8.3 0 0 0 19 17L21 14 M21 19V14H16"},
        {"copy","M10 9H19Q21 9 21 11V19Q21 21 19 21H10Q8 21 8 19V11Q8 9 10 9Z M4 15Q2.5 15 2.5 13.5V5Q2.5 3 5 3H13Q15 3 15 5"},
        {"min","M5 12H19"},{"max","M5 5H19V19H5Z"},{"x","M5 5L19 19M5 19L19 5"},
        {"restore","M5 9H15V19H5Z M9 6V5H19V15H18"},
        {"ok","M3 12A9 9 0 1 1 21 12A9 9 0 1 1 3 12Z M8 12L11 15L16.5 9.5"},
        {"warning","M3 12A9 9 0 1 1 21 12A9 9 0 1 1 3 12Z M12 7V13M12 16.5V17"},
        {"off","M12 2V11 M6 5.5A9 9 0 1 0 18 5.5"},
        {"stop","M6 5H18Q19 5 19 6V18Q19 19 18 19H6Q5 19 5 18V6Q5 5 6 5Z"},
        {"arrow","M4 12H20M14 6L20 12L14 18"},
        {"qr","M3 3H10V10H3Z M14 3H21V10H14Z M3 14H10V21H3Z M14 14H16V16H14Z M20 14V17 M14 20H17M20 20V21"},
        {"info","M3 12A9 9 0 1 1 21 12A9 9 0 1 1 3 12Z M12 11V17M12 7V7.4"},
        {"link","M9 15L15 9 M10 7L13 4A5 5 0 0 1 20 11L17 14 M14 17L11 20A5 5 0 0 1 4 13L7 10"},
        {"tick","M4 12L10 18L20 6"}
    };
    static Brush B(string color){return (Brush)new BrushConverter().ConvertFromString(color);}
    static Thickness M(double a,double b=0,double c=0,double d=0){return new Thickness(a,b,c,d);}
    T Get<T>(string name) where T:class {return (T)win.FindName(name);}
    Button Btn(string n){return Get<Button>(n);}
    TextBlock T(string n){return Get<TextBlock>(n);}
    static TextBlock Text(string val,double size,string color,bool strong=false) {
        return new TextBlock{Text=val,FontSize=size,Foreground=B(color),FontWeight=strong?FontWeights.SemiBold:FontWeights.Normal,VerticalAlignment=VerticalAlignment.Center,TextWrapping=TextWrapping.Wrap};
    }
    static FrameworkElement Icon(string name,double size,string color){
        var canvas=new Canvas{Width=24,Height=24};
        canvas.Children.Add(new Shape{Data=Geometry.Parse(paths[name]),Stroke=B(color),StrokeThickness=name=="ok"?1.8:1.85,StrokeStartLineCap=PenLineCap.Round,StrokeEndLineCap=PenLineCap.Round,StrokeLineJoin=PenLineJoin.Round});
        return new Viewbox{Width=size,Height=size,Child=canvas,VerticalAlignment=VerticalAlignment.Center};
    }
    static StackPanel Row(){return new StackPanel{Orientation=Orientation.Horizontal,VerticalAlignment=VerticalAlignment.Center};}
    static void Label(Button b,string title,string glyph,string color,bool after=false){
        StackPanel row=Row();
        if(glyph!=""){
            var i=Icon(glyph,17,color);
            if(title!="") i.Margin=after?M(9):M(0,0,8);
            row.Children.Add(i);
        }
        if(title!="")row.Children.Insert(after?0:row.Children.Count,Text(title,14,color,true));
        b.Content=row;
        AutomationProperties.SetName(b,title==""?b.ToolTip.ToString():title);
    }
    void Click(string name,Action run){Btn(name).Click+=(o,e)=>run();}
    static void Rule(Panel outer){
        outer.Children.Add(new Border{Height=1,Background=B("#2C3236")});
    }
    void CheckRow(int n,string name,string sub,string icon){
        var panel=Get<StackPanel>("Checks");
        if(n>0)Rule(panel);
        var row=new DockPanel{MinHeight=75,LastChildFill=true};
        var box=new Border{Width=39,Height=39,CornerRadius=new CornerRadius(11),Background=B("#232A2F"),Child=Icon(icon,22,"#CED8DC"),Margin=M(0,0,15)};
        row.Children.Add(box);
        var report=Row();
        DockPanel.SetDock(report,Dock.Right);
        dots[n]=new Border{Width=7,Height=7,CornerRadius=new CornerRadius(4),Margin=M(13,1,8)};
        report.Children.Add(dots[n]);
        states[n]=Text("",14,mint,true);
        report.Children.Add(states[n]);
        row.Children.Add(report);
        var stack=new StackPanel{VerticalAlignment=VerticalAlignment.Center};
        stack.Children.Add(Text(name,15,white,true));
        titles[n]=Text(sub,13,soft);titles[n].Margin=M(0,3);
        stack.Children.Add(titles[n]);
        row.Children.Add(stack);
        panel.Children.Add(row);
    }
    void Fact(string container,string title,string copy){
        var target=Get<StackPanel>(container);
        target.Children.Add(Text(title,15,white,true));
        var content=Text(copy,14,soft);content.LineHeight=20;content.Margin=M(0,3,0,15);
        target.Children.Add(content);
    }
    static Stream Resource(string name){return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);}
    public MonitorView(){
        using(var file=Resource("Window.xaml")) win=(Window)XamlReader.Load(file);
        using(var file=Resource("brand.ico"))win.Icon=BitmapFrame.Create(file,BitmapCreateOptions.None,BitmapCacheOption.OnLoad);
        win.Width=Math.Min(win.Width,SystemParameters.WorkArea.Width-16);
        win.Height=Math.Min(win.Height,SystemParameters.WorkArea.Height-16);
        Get<Grid>("Art").Children.Add(art);
        Get<Border>("Hero").SizeChanged+=(o,e)=> {
            T("Message").MaxWidth=Math.Max(300,Math.Min(420,e.NewSize.Width*.53));
            T("Headline").FontSize=e.NewSize.Width<650?32:38;
        };
        win.SizeChanged+=(o,e)=>{
            bool small=e.NewSize.Width<755;
            Get<Grid>("ContentArea").Margin=small?M(19,17,19,18):M(32,24,32,22);
            foreach(var n in new[]{"Overview","Agents","Activity"})Btn(n).Padding=small?M(7,6,7,6):M(10,7,10,7);
            NavLabels(); Power();
        };
        win.StateChanged+=(o,e)=>{
            Get<Grid>("Base").Margin=new Thickness(win.WindowState==WindowState.Maximized?8:0);
            Label(Btn("Maximize"),"",win.WindowState==WindowState.Maximized?"restore":"max",soft);
        };
        Label(Btn("Minimize"),"","min",soft);Label(Btn("Maximize"),"","max",soft);Label(Btn("Dismiss"),"","x",soft);
        Click("Minimize",()=>win.WindowState=WindowState.Minimized);
        Click("Maximize",()=>win.WindowState=win.WindowState==WindowState.Maximized?WindowState.Normal:WindowState.Maximized);
        Click("Dismiss",win.Close);
        Click("Overview",()=>Page("Home"));Click("Agents",()=>Page("Setup"));Click("Activity",()=>Page("Log"));
        Click("Settings",()=>Page("Preferences"));
        Click("StartupToggle",()=>{
            if(s.startup=="on"||s.startup=="off"){
                Send(s.startup=="on"?"startup_disable":"startup_enable");
                s.startup="loading"; Preferences();
            }else Send("startup_settings");
        });
        Click("DisconnectAccount",()=>{
            if(s.paused || (!s.owned && !s.retry)){Request("resume");return;}
            accountAction="disconnect"; Preferences(); Btn("AccountContinue").Focus();
        });
        Click("SwitchAccount",()=>{accountAction="switch_account"; Preferences(); Btn("AccountContinue").Focus();});
        Click("AccountCancel",()=>{accountAction="";Preferences();});
        Click("Uninstall",()=>{uninstalling=true;Preferences();Btn("UninstallContinue").Focus();});
        Click("UninstallCancel",()=>{uninstalling=false;Preferences();});
        Click("UninstallContinue",()=>{Btn("UninstallContinue").IsEnabled=Btn("UninstallCancel").IsEnabled=false;Send("uninstall");});
        Click("AccountContinue",()=>{
            string command=accountAction;
            accountAction="";
            if(command=="switch_account"){openingQR=true;Page("Link");}
            Request(command);Preferences();
        });
        Click("AboutButton",()=>Page(current=="About"?"Home":"About"));
        Click("Licenses",()=>Send("licenses"));
        Click("Refresh",()=>Request("check"));
        Click("CancelQR",()=>Page("Home"));
        Click("Primary",()=>{
            if(action=="agents"){Page("Setup");return;}
            if(action=="switch"){Page("Preferences");Btn("SwitchAccount").Focus();return;}
            if(action=="relink"){openingQR=true;Page("Link");}
            Request(action);
        });
        Click("Power",()=>{
            if(!s.owned && !s.retry){Request("resume");return;}
            if(!confirming){confirming=true;Power();return;}
            confirming=false;Page("Home");Request("disconnect");
        });
        Click("CancelStop",()=>{confirming=false;Power();});
        Click("Endpoint",()=>Copy(url,"Endpoint"));
        Click("CopyCode",()=>Copy(Get<TextBox>("Code").Text,"CopyCode"));
        feedback.Tick+=(o,e)=>{feedback.Stop();CopyLabels();};
        CopyLabels();
        CheckRow(0,"Local server","Listening on this PC","server");
        CheckRow(1,"WhatsApp","Linked device connection","phone");
        CheckRow(2,"MCP access","Authenticated tool connection","shield");
        Get<Border>("TrustIcon").Child=Icon("shield",19,mint);
        string[] tabs={"Codex","Claude Code","Other agents"};
        for(int k=0;k<3;k++){
            int index=k;
            clients[k]=new Button{Content=tabs[k],Padding=M(15,8,15,8),Margin=M(0,0,6)};
            clients[k].Click+=(o,e)=>SelectAgent(index);
            Get<StackPanel>("Clients").Children.Add(clients[k]);
        }
        Fact("Steps","1. Open WhatsApp","On Android, open the menu. On iPhone, open Settings.");
        Fact("Steps","2. Choose Linked devices","Tap Link a device and unlock your phone if prompted.");
        Fact("Steps","3. Scan the code","Point your phone at the QR code on the left.");
        Fact("Facts","Windows startup","Manage sign-in in Settings. Close the window to keep the server running. To quit, use the tray menu.");
        Fact("Facts","Local archive","Your linked session and chat history stay in a local database. The archive can retain disappearing messages. Unlinking your phone does not delete the archive.");
        Fact("Facts","Access and privacy","The MCP endpoint listens only on this PC. Connected agents can read and send messages. Their providers may receive information you ask the agent to process.");
        Fact("Facts","Open source","Powered by StephanMeijer’s WhatsApp MCP server, version 0.6.1.");
        win.PreviewKeyDown+=(o,e)=>{
            if(e.Key==Key.Escape){
                if(accountAction!=""){accountAction="";Preferences();}
                else if(confirming){confirming=false;Power();}
                else if(current!="Home")Page("Home");else win.Close();
                e.Handled=true;
            }else if(e.Key==Key.F5){Request("check");e.Handled=true;}
            else if(Keyboard.Modifiers==ModifierKeys.Control && e.Key>=Key.D1 && e.Key<=Key.D4){
                Page(new[]{"Home","Setup","Log","Preferences"}[e.Key-Key.D1]);e.Handled=true;
            }
        };
        win.Closed+=(o,e)=>{Get<Image>("QR").Source=null;};
        NavLabels();
    }
    void NavLabels(){
        var names=new[]{"Overview","Agents","Activity"};
        for(int i=0;i<names.Length;i++){
            bool on=current==new[]{"Home","Setup","Log"}[i];
            var button=Btn(names[i]);
            button.Background=B(on?"#21352F":"Transparent");
            Label(button,i==1?"Agent setup":names[i],win.ActualWidth>0&&win.ActualWidth<755?"":names[i],on?mint:soft);
        }
        var settings = Btn("Settings");
        bool settingsOpen = current=="Preferences";
        settings.Background = B(settingsOpen?"#21352F":"Transparent");
        Label(settings,"","Settings",settingsOpen?mint:soft);
        AutomationProperties.SetName(settings,"Settings");
        Label(Btn("AboutButton"),"AZ Digital","info",current=="About"?mint:soft,true);
    }
    void Page(string page){
        if(current=="Link"&&page!="Link"){
            openingQR=false;lastQr=null;Get<Image>("QR").Source=null;
            Send("hide_qr");
        }
        foreach(string n in new[]{"Home","Setup","Log","Preferences","About","Link"})
            Get<StackPanel>(n).Visibility=n==page?Visibility.Visible:Visibility.Collapsed;
        current=page;confirming=false;accountAction="";Power();NavLabels();
        Get<ScrollViewer>("Scroll").ScrollToHome();
        if(page=="Setup")SelectAgent(client);
        if(page=="Log")Events();
        if(page=="Preferences"){Preferences();
#if !PREVIEW
            Send("startup_check");
#endif
        }
        if(SystemParameters.ClientAreaAnimation && win.IsVisible)
            Get<StackPanel>(page).BeginAnimation(UIElement.OpacityProperty,new DoubleAnimation(.68,1,TimeSpan.FromMilliseconds(140)));
    }
    void CopyLabels(){
        Label(Btn("Endpoint"),"127.0.0.1:18457","copy",soft,true);
        Label(Btn("CopyCode"),"Copy","copy",mint);
    }
    void Copy(string value,string target){
        feedback.Stop();CopyLabels();
        try{Clipboard.SetText(value);Label(Btn(target),"Copied","tick",mint);}
        catch(System.Runtime.InteropServices.COMException){Label(Btn(target),"Retry copy","copy",amber);}
        feedback.Start();
    }
    void SelectAgent(int k){
        client=k;feedback.Stop();CopyLabels();
        for(int j=0;j<clients.Length;j++){
            clients[j].Background=B(j==k?"#203D33":"#1C2227");
            clients[j].Foreground=B(j==k?mint:soft);
            clients[j].BorderBrush=B(j==k?"#35614E":"#2E363C");
        }
        string helper=json.Serialize(s.helper);
        string config="{\"type\": \"http\", \"url\": \""+url+"\",\n \"headersHelper\": "+helper+"}";
        T("FileType").Text=new[]{"~/.codex/config.toml","PowerShell 7","Streamable HTTP"}[k];
        T("How").Text=new[]{
            "Add this block to your Codex configuration. Replace any existing whatsapp-mcp entry.",
            "Open PowerShell 7 in a project you trust. Run this command to connect Claude Code for that project.",
            "Use the local address and header helper below in a client that supports dynamic HTTP headers."
        }[k];
        Get<TextBox>("Code").Text=new[]{
            "[mcp_servers.whatsapp-mcp]\nurl = \""+url+"\"\nhttp_headers_helper = "+helper,
            "$mcp = @'\n"+config+"\n'@\nclaude mcp add-json --scope local whatsapp-mcp $mcp",
            config
        }[k];
        T("Verify").Text=new[]{
            "Open a new Codex session and ask it to run connection_status. This checks access without sending messages.",
            "In Claude Code, open /mcp to check the connection, then run connection_status.",
            "Configure your client to use the helper’s JSON output as headers on this PC. Test with connection_status."
        }[k];
    }
    void Events(){
        string data=string.Join("\n",s.events);
        if(data==history && Get<StackPanel>("Events").Children.Count!=0)return;
        history=data;
        var log=Get<StackPanel>("Events");
        log.Children.Clear();
        foreach(string line in s.events){
            if(log.Children.Count>0)Rule(log);
            var item=new DockPanel{MinHeight=53};
            var parts=line.Split('|');
            var stamp=Text(parts[0],13,soft);
            stamp.Margin=M(0,0,21);item.Children.Add(stamp);
            item.Children.Add(Text(parts[1],14,white));
            log.Children.Add(item);
        }
        if(log.Children.Count==0)log.Children.Add(Text("Waiting for the first check…",14,soft));
    }
    void Power(){
        if(s==null)return;
        if(!s.owned&&!s.retry)confirming=false;
        Btn("CancelStop").Visibility=confirming?Visibility.Visible:Visibility.Collapsed;
        T("ConfirmLabel").Text=confirming&&win.ActualWidth>=740?"Disconnect agents?":"";
        Btn("Power").Visibility=s.owned||s.retry?Visibility.Visible:Visibility.Collapsed;
        Btn("Power").IsEnabled=!waiting;
        Label(Btn("Power"),confirming?"Confirm disconnect":"Disconnect","stop",confirming?red:"#DFE4E6");
    }
    void Preferences(){
        if(s==null)return;
        string status=s.startup??"loading";
        string startupDetail="Reading the startup setting…";
        string startupLabel="Checking…";
        if(status=="on"){startupDetail="On. Open WA MCP in the tray when you sign in.";startupLabel="Turn off";}
        if(status=="off"){startupDetail="Off. Open WA MCP manually when you need it.";startupLabel="Turn on";}
        if(status=="windows"||status=="unavailable"){
            startupDetail="Find WA MCP or WhatsApp MCP Monitor in Windows Startup Apps.";
            startupLabel="Windows settings";
        }
        T("StartupDetail").Text=string.IsNullOrEmpty(s.startup_note)?startupDetail:s.startup_note;
        Label(Btn("StartupToggle"),startupLabel,"",white);
        Btn("StartupToggle").IsEnabled=status!="loading";
        bool offline=s.paused||(!s.owned&&!s.retry);
        T("DisconnectTitle").Text=s.paused?"Connection paused":"Disconnect";
        T("DisconnectDetail").Text=s.paused?"Your account stays paired. The server stays off until you reconnect.":
            "Close WhatsApp and agent access on this PC. Keep the saved link for later.";
        Label(Btn("DisconnectAccount"),offline?"Reconnect":"Disconnect","",white);
        Label(Btn("SwitchAccount"),"Switch account","",white);
        Btn("DisconnectAccount").IsEnabled=Btn("SwitchAccount").IsEnabled=!waiting;
        var removable=s.can_uninstall?Visibility.Visible:Visibility.Collapsed;
        T("RemoveHeading").Visibility=removable;Get<Border>("RemoveSection").Visibility=removable;
        Label(Btn("Uninstall"),"Uninstall","",white);
        Btn("Uninstall").IsEnabled=!uninstalling;
        Get<Border>("UninstallConfirm").Visibility=uninstalling?Visibility.Visible:Visibility.Collapsed;
        Get<Border>("AccountConfirm").Visibility=accountAction==""?Visibility.Collapsed:Visibility.Visible;
        if(accountAction=="")return;
        T("AccountConfirmText").Text=accountAction=="disconnect"?
            "Your agents will lose WhatsApp access until you reconnect.":
            "To remove the old link from WhatsApp, open Linked devices on the old phone and log out this PC. Then continue here to keep its archive separate and link the new phone.";
        Btn("AccountContinue").Content=accountAction=="disconnect"?"Confirm disconnect":"Continue to QR";
        Btn("AccountContinue").IsEnabled=!waiting;
    }
    static void Send(string message){
        try{Console.Out.WriteLine(message);Console.Out.Flush();}catch(IOException){}
    }
    void Request(string cmd){
        if(waiting)return;
        waiting=true;Btn("Primary").IsEnabled=Btn("Power").IsEnabled=Btn("Refresh").IsEnabled=false;
        T("Checked").Text="Checking…";Send(cmd);
    }
    void Update(Status state){
        bool first=s==null;s=state;
        waiting=!string.IsNullOrEmpty(s.busy);
        bool ok=s.service=="Running", online=ok&&s.wa=="Connected"&&s.mcp=="Verified";
        bool starting=s.service=="Starting", needs=s.wa=="Waiting for scan"||s.wa=="Link required";
        int mode=online?0:starting||needs||s.wa=="Reconnecting"||s.retry?1:s.service=="Stopped"?2:3;
        string color=new[]{mint,amber,"#B0C2CF",red}[mode];
        string title,copy,button,glyph;
        action="check";button="Check again";glyph="refresh";
        if(online){
            title="Connected";copy="WhatsApp is linked and MCP is ready.";
            button="Set up an agent";action="agents";glyph="arrow";
        }else if(starting){
            title="Connecting";copy="Starting the server and checking your WhatsApp link.";
            button="Checking…";
        }else if(needs){
            title=s.wa=="Link required"?"Link required":"Link WhatsApp";
            copy="Scan a QR code to link your phone.";
            if(s.wa=="Waiting for scan"||s.owned){
                action=s.wa=="Waiting for scan"?"relink":"switch";button=s.wa=="Waiting for scan"?"Show QR code":"Review account switch";glyph="qr";
            }else copy="Exit the other server and start it here to request a new link.";
        }else if(s.wa=="Reconnecting"){
            title="Reconnecting";copy="Your link is saved. Check your internet connection.";
        }else if(!ok&&!s.owned&&s.service!="Unexpected response"){
            title=s.retry?"Retrying":s.service=="Stopped"?"Server stopped":"Start failed";
            if(s.paused)title="Disconnected";
            copy=s.paused?"Your saved link is ready when you want to reconnect.":"Start the server to reconnect your agents.";
            action="resume";button=s.retry?"Retry now":s.paused?"Reconnect":"Start server";glyph="off";
        }else{
            title=ok?"Access failed":"Check failed";copy=ok?"The local server answered, but authentication failed.":"Check whether another app is using port 18457.";
        }
        if(!string.IsNullOrWhiteSpace(s.hint))copy=s.hint;
        if(s.retry)copy+=" Retrying automatically.";
        if(s.busy=="disconnect" || s.busy=="close"){title="Disconnecting";copy="Closing the local connection.";mode=2;color=soft;}
        var hero=Get<Border>("Hero");
        hero.BorderBrush=B(new[]{"#285043","#51432D","#35424C","#59393A"}[mode]);art.SetMode(mode);
        Get<Border>("Symbol").Child=Icon(online?"ok":needs?"qr":mode==2?"off":starting||s.retry||s.wa=="Reconnecting"?"refresh":"warning",39,color);
        T("Headline").Text=title;T("Message").Text=copy;T("Message").Foreground=B(new[]{"#BED5CC","#DBD0BA","#C1CDD5","#E5C7C4"}[mode]);
        Btn("Primary").Background=B(color);Label(Btn("Primary"),button,glyph,ink,online);
        Btn("Primary").IsEnabled=!waiting&&!starting;
        Btn("Refresh").IsEnabled=!waiting;
        T("Checked").Text=waiting?"Checking…":string.IsNullOrWhiteSpace(s.time)?"First check pending":"Checked "+s.time;
        Label(Btn("Refresh"),"Refresh","refresh",white);
        string[] checks={s.service,s.wa,s.mcp};
        for(int i=0;i<3;i++){
            string value=checks[i];
            string tone=new[]{"Connected","Verified","Running"}.Contains(value)?mint:
                value=="Unavailable"||value=="Stopped"?soft:value=="Check failed"||value=="Unexpected response"?red:amber;
            states[i].Text=value;states[i].Foreground=B(tone);dots[i].Background=B(tone);
        }
        titles[0].Text=ok?"Running on this PC":"Local health endpoint";
        titles[1].Text="Linked device session";
        titles[2].Text="Authenticated tool connection";
        Power();
        if(current=="Preferences")Preferences();
        if(current=="Log")Events();
        if(current=="Link"){
            if(s.qr!=lastQr){
                lastQr=s.qr;
                var image=Get<Image>("QR");image.Source=null;
                if(!string.IsNullOrEmpty(lastQr)){
                    using(var stream=new MemoryStream(Convert.FromBase64String(lastQr)))
                        image.Source=BitmapFrame.Create(stream,BitmapCreateOptions.None,BitmapCacheOption.OnLoad);
                }
            }
            if(!waiting && !openingQR && !needs&&!starting)Page("Home");
            if(!waiting)openingQR=false;
        }
        if(first||s.show){
            if(!win.IsVisible)win.Show();
            if(win.WindowState==WindowState.Minimized)win.WindowState=WindowState.Normal;
            win.Activate();
        }
    }
    void Listen(){
        try{
            string line;
            while((line=Console.ReadLine())!=null){
                var snap=json.Deserialize<Status>(line);
                win.Dispatcher.Invoke(new Action(()=>Update(snap)));
            }
        }catch(TaskCanceledException){}catch(IOException){}catch(InvalidOperationException){}
        finally {win.Dispatcher.BeginInvoke(new Action(()=>win.Close()));}
    }
    [STAThread] static int Main(string[] args){
        try {
            var app=new Application{ShutdownMode=ShutdownMode.OnMainWindowClose};
            var view=new MonitorView();
#if PREVIEW
            return view.Preview(args);
#else
            if(args.Length!=1||args[0]!="--monitor"||!Console.IsInputRedirected)return 1;
            app.MainWindow=view.win;
            Task.Run(new Action(view.Listen));return app.Run();
#endif
#if PREVIEW
        }catch(Exception ex){
            Console.Error.WriteLine(ex);
#else
        }catch(Exception){
            Send("window_error");
#endif
            return 2;
        }
    }
}
