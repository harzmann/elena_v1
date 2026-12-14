using System;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Reflection;
using System.Windows.Forms;

namespace Elena {
 public sealed class Logo : Control {
  readonly Image image;
  public Logo() {
   SetStyle(ControlStyles.UserPaint|ControlStyles.AllPaintingInWmPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.ResizeRedraw|ControlStyles.SupportsTransparentBackColor,true);
   BackColor=Color.Transparent;
   using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("ElenaLogo"))
   using(var source=Image.FromStream(stream))image=new Bitmap(source);
  }
  protected override void OnPaint(PaintEventArgs e) {
   base.OnPaint(e);
   int availableWidth=ClientSize.Width-8,availableHeight=ClientSize.Height-8;
   if(availableWidth<=0||availableHeight<=0)return;
   float scale=Math.Min((float)availableWidth/image.Width,(float)availableHeight/image.Height);
   int width=Math.Max(1,(int)Math.Round(image.Width*scale)),height=Math.Max(1,(int)Math.Round(image.Height*scale));
   var destination=new Rectangle((ClientSize.Width-width)/2,(ClientSize.Height-height)/2,width,height);
   e.Graphics.InterpolationMode=InterpolationMode.HighQualityBicubic;
   e.Graphics.PixelOffsetMode=PixelOffsetMode.HighQuality;
   e.Graphics.CompositingQuality=CompositingQuality.HighQuality;
   using(var attributes=new ImageAttributes()) {
    attributes.SetWrapMode(WrapMode.TileFlipXY);
    e.Graphics.DrawImage(image,destination,0,0,image.Width,image.Height,GraphicsUnit.Pixel,attributes);
   }
  }
  protected override void Dispose(bool disposing) {if(disposing)image.Dispose();base.Dispose(disposing);}
 }
 public static class Branding {
  public static Icon AppIcon() {
   using(var stream=Assembly.GetExecutingAssembly().GetManifestResourceStream("ElenaIcon"))
   using(var source=new Icon(stream,SystemInformation.SmallIconSize))return (Icon)source.Clone();
  }
  public static Control Header(string title,string description) {
   var header=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=2,Margin=Padding.Empty};
   header.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,132));header.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
   header.Controls.Add(new Logo{Dock=DockStyle.Fill,Margin=new Padding(0,0,14,0)},0,0);
   header.Controls.Add(new Label{Text=title+"\n"+description,Dock=DockStyle.Fill,TextAlign=ContentAlignment.MiddleLeft,Font=new Font("Segoe UI",13,FontStyle.Bold),ForeColor=Color.FromArgb(0,35,59)},1,0);
   return header;
  }
 }
}
