using System;
using System.Windows;
using System.Windows.Media;

// The strands are a connection illustration, never a synthetic history chart.
sealed class Signal : FrameworkElement {
    public int mode;
    static Brush Ink(string s) {return (Brush)new BrushConverter().ConvertFromString(s);}
    public void SetMode(int value) { if(mode!=value){mode=value;InvalidateVisual();} }
    protected override void OnRender(DrawingContext dc) {
        double width=ActualWidth,height=ActualHeight;
        if(width<1 || height<1)return;
        dc.PushClip(new RectangleGeometry(new Rect(0,0,width,height),15,15));
        string[] hi={"#66FFD0","#FFD28B","#9CB4C3","#FF9989"};
        string[] mid={"#0EC8A0","#FF942E","#547487","#F76863"};
        string[] low={"#12584D","#75432C","#263944","#64353B"};
        string[] back={"#112C26","#30271E","#1A2228","#352124"};
        Func<string,Color> col=x=>(Color)ColorConverter.ConvertFromString(x);
        var bg=new LinearGradientBrush(col(back[mode]),col("#101A20"),16);
        dc.DrawRectangle(bg,null,new Rect(0,0,width,height));
        double start=width*.34, scale=(width-start)/500;
        dc.PushTransform(new TranslateTransform(start,0));
        dc.PushTransform(new ScaleTransform(scale,height/196));
        var mist=new RadialGradientBrush(col(low[mode]),Colors.Transparent);
        mist.GradientStops[1].Color=Color.FromArgb(0,mist.GradientStops[0].Color.R,mist.GradientStops[0].Color.G,mist.GradientStops[0].Color.B);
        dc.DrawEllipse(mist,null,new Point(335,104),296,164);
        var pattern=Ink("#22B8E7D6");
        for(int i=0;i<32;i++)for(int j=0;j<13;j++)dc.DrawEllipse(pattern,null,new Point(12+i*16,3+j*16),.85,.85);
        double pi=Math.PI;
        for(int pass=0;pass<2;pass++){
            for(int k=0;k<42;k++){
                double t=k/41.0;
                Func<double,double> y=x=>{
                    double u=x/500;
                    double edge=Math.Min(1,u*3);
                    double gain=mode==2?.14:1;
                    double a=Math.Sin(u*2*pi-.6);
                    double b=Math.Sin(u*4*pi-1.9);
                    double h=pass==0 ? 108+gain*(32*a+17*b+29*Math.Cos(u*3*pi+1.4+t*2.6))
                        : 105+gain*(30*a-45*Math.Sin(3.4*pi*u+t*2.1+.05)+17*Math.Sin(u*6*pi+.65+t*1.6));
                    return h+edge*(t-.5)*(pass==1?38:48);
                };
                var line=new StreamGeometry();
                using(var ctx=line.Open()){
                    ctx.BeginFigure(new Point(0,y(0)),false,false);
                    for(int i=2;i<=506;i+=2)ctx.LineTo(new Point(i,y(i)),true,true);
                }
                line.Freeze();
                var stroke=new LinearGradientBrush();
                stroke.StartPoint=new Point(0,0);stroke.EndPoint=new Point(1,0);
                stroke.GradientStops.Add(new GradientStop(col(low[mode]),0));
                stroke.GradientStops.Add(new GradientStop(col(mid[mode]),.37));
                stroke.GradientStops.Add(new GradientStop(col(hi[mode]),.63));
                stroke.GradientStops.Add(new GradientStop(col(mid[mode]),.93));
                stroke.Opacity=(pass==0?.26:.61)*(.36+.64*Math.Pow(Math.Abs(t-.54)*2,2));
                if(k==0||k==41)stroke.Opacity=pass==0?.55:.94;
                dc.DrawGeometry(null,new Pen(stroke,k==0||k==41?1.28:.86),line);
                if((pass==1 && (k==0||k==41)) || (pass==0 && k==0)){
                    double x=pass==0?195:(k==0?341:433);
                    var p=new Point(x,y(x));
                    var light=new RadialGradientBrush(col(hi[mode]),col("#00000000"));
                    light.Opacity=.65;
                    dc.DrawEllipse(light,null,p,14,14);
                    dc.DrawEllipse(Ink(hi[mode]),null,p,3.4,3.4);
                    dc.DrawEllipse(Brushes.White,null,p,1.9,1.9);
                }
            }
        }
        dc.Pop();dc.Pop();
        var mask=new LinearGradientBrush();
        mask.StartPoint=new Point(0,0);mask.EndPoint=new Point(1,0);
        Color baseColor=col(back[mode]);
        mask.GradientStops.Add(new GradientStop(baseColor,.37));
        baseColor.A=0;mask.GradientStops.Add(new GradientStop(baseColor,.64));
        dc.DrawRectangle(mask,null,new Rect(0,0,width,height));
        dc.Pop();
    }
}
