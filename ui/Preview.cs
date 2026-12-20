using System;
using System.IO;
using System.Windows;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Controls;
using System.Windows.Threading;
partial class MonitorView{
    void Capture(string name){
        win.UpdateLayout();
        var root=Get<Grid>("Base");
        var image=new RenderTargetBitmap((int)root.ActualWidth,(int)root.ActualHeight,96,96,PixelFormats.Pbgra32);
        image.Render(root);
        var png=new PngBitmapEncoder();
        png.Frames.Add(BitmapFrame.Create(image));
        using(var f=File.Create(name+".png"))png.Save(f);
    }
    int Preview(string[] args){
        win.ShowActivated=false;win.ShowInTaskbar=false;win.WindowStartupLocation=WindowStartupLocation.Manual;
        win.Left=-4000;win.Top=-3000;
        var data=new Status{time="18:42:07",busy="",hint="",service="Running",wa="Connected",mcp="Verified",owned=true,startup="on",can_uninstall=true,
            helper="\"C:\\Users\\Example\\AppData\\Local\\Microsoft\\WindowsApps\\az-mcp-headers.exe\" --headers",
            events=new[]{"18:42:07|WhatsApp connected","18:42:06|MCP access verified","18:42:06|Local server running","18:42:05|Starting local server","18:42:05|Monitor started"}};
        Update(data);
        win.Dispatcher.Invoke(DispatcherPriority.ApplicationIdle,new Action(()=>{}));
        Capture("Overview");
        foreach(string name in new[]{"Setup","Log","About","Preferences","Link","Home"}){
            Page(name);Get<StackPanel>(name).BeginAnimation(UIElement.OpacityProperty,null);
            if(name=="Setup")SelectAgent(1);
            Capture(name);
        }
        win.Width=640;win.Height=660;
        data.wa="Waiting for scan";Update(data);Capture("Pairing");
        data.service="Stopped";data.wa=data.mcp="Unavailable";data.owned=false;
        Update(data);Capture("Stopped");
        data.service="Running";data.mcp="Check failed";data.owned=true;
        Update(data);Capture("Failed");
        win.Close();return 0;
    }
}
