using System;
using System.Drawing;
using System.IO;
using System.Threading.Tasks;
using System.Windows.Forms;
namespace LiftTime {
 public sealed class Window : Form {
  readonly ComboBox devices=new ComboBox {DropDownStyle=ComboBoxStyle.DropDownList,Width=360};
  readonly Button search=new Button {Text="Suchen",AutoSize=true},sync=new Button {Text="Jetzt synchronisieren",AutoSize=true};
  readonly CheckBox automatic=new CheckBox {Text="Bei Anschluss und alle 60 Sekunden synchronisieren",Checked=true,AutoSize=true};
  readonly Label clock=new Label {AutoSize=true},status=new Label {Text="Aufzugssimulator wird gesucht ...",AutoSize=true};
  readonly TextBox log=new TextBox {Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Width=580,Height=130};
  readonly Timer timer=new Timer {Interval=1000};bool busy;int ticks;DateTime next=DateTime.MinValue;
  public Window(bool preview=false){
   AutoScaleDimensions=new SizeF(96,96);AutoScaleMode=AutoScaleMode.Dpi;
   Text="ELENA · Aufzug-RTCSync 1.5.0";Icon=Elena.Branding.AppIcon();ClientSize=new Size(660,525);Font=new Font("Segoe UI",9);FormBorderStyle=FormBorderStyle.FixedDialog;MaximizeBox=false;
   var panel=new FlowLayoutPanel {Dock=DockStyle.Fill,FlowDirection=FlowDirection.TopDown,WrapContents=false,Padding=new Padding(16)};
   var branding=Elena.Branding.Header("PICO-SIMULATOR  |  RTCSYNC 1.5","Datum und Uhrzeit synchronisieren");branding.Dock=DockStyle.None;branding.Width=620;branding.Height=144;panel.Controls.Add(branding);
   panel.Controls.Add(new Label {Text="PC-Datum und UTC-Zeit -> Pico 2 W / DS3231",AutoSize=true});panel.Controls.Add(clock);
   var row=new FlowLayoutPanel {Width=585,Height=35};row.Controls.Add(devices);row.Controls.Add(search);panel.Controls.Add(row);
   panel.Controls.Add(sync);panel.Controls.Add(automatic);panel.Controls.Add(status);panel.Controls.Add(log);
   panel.Controls.Add(new Label {Text="Kein Autostart / Dienst. Fenster schließen beendet die Synchronisierung.",AutoSize=true});Controls.Add(panel);
   Action update=()=>clock.Text="PC: "+DateTime.Now.ToString("dd.MM.yyyy HH:mm:ss")+"    UTC: "+DateTime.UtcNow.ToString("yyyy-MM-dd HH:mm:ss");update();
   search.Click+=(s,e)=>Work(false);sync.Click+=(s,e)=>Work(true);
   Shown+=(s,e)=>{if(!preview){timer.Start();Work(false);}};
   timer.Tick+=(s,e)=>{update();if(++ticks%5==0&&automatic.Checked)Work(false);};FormClosed+=(s,e)=>timer.Dispose();
  }
  void Work(bool force){
   if(busy)return;busy=true;search.Enabled=sync.Enabled=false;Device selected=devices.SelectedItem as Device;bool auto=automatic.Checked;
   Task.Factory.StartNew(()=>{
    var found=Protocol.Devices();Device target=selected==null?null:found.Find(p=>p.Port==selected.Port&&p.Serial==selected.Serial);
    if(target==null&&found.Count==1)target=found[0];string stamp=null,error=null;
    bool fresh=selected==null||target==null||target.Serial!=selected.Serial||target.Port!=selected.Port;
    if(target!=null&&(force||(auto&&(fresh||DateTime.UtcNow>=next))))try{stamp=Protocol.Sync(target);}catch(Exception ex){error=ex.Message;}
    return Tuple.Create(found,target,stamp,error);
   }).ContinueWith(task=>{
    if(IsDisposed)return;busy=false;search.Enabled=sync.Enabled=true;
    if(task.IsFaulted){status.Text="Suche fehlgeschlagen: "+task.Exception.GetBaseException().Message;return;}
    var r=task.Result;devices.Items.Clear();foreach(var dev in r.Item1)devices.Items.Add(dev);if(r.Item2!=null)devices.SelectedIndex=r.Item1.IndexOf(r.Item2);
    if(r.Item3!=null){status.Text="RTC bestätigt: "+r.Item3;next=DateTime.UtcNow.AddSeconds(60);log.AppendText(status.Text+Environment.NewLine);}
    else if(r.Item4!=null){status.Text="Noch nicht synchronisiert";next=DateTime.UtcNow.AddSeconds(5);log.AppendText(r.Item4+Environment.NewLine);}
    else if(r.Item2==null)status.Text=r.Item1.Count>1?"Mehrere Simulatoren: Gerät auswählen.":"Kein Simulator verbunden.";
    if(log.TextLength>8000)log.Text=log.Text.Substring(log.TextLength-4000);
   },TaskScheduler.FromCurrentSynchronizationContext());
  }
 }
 static class Program {
  [STAThread] static int Main(string[]args){
   string output=null;for(int i=0;i+1<args.Length;i++)if(args[i]=="--result")output=args[i+1];
   if(args.Length>0){try{
    string message;
    if(args[0]=="--self-test"){Protocol.SelfTest();message="SELFTEST OK";}
    else if(args[0]=="--once"){var d=Protocol.Devices();if(d.Count!=1)throw new Exception("Genau ein Simulator muss verbunden sein.");message=Protocol.Sync(d[0]);}
    else if(args[0]=="--render"){
     Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
     using(var w=new Window(true)){w.ShowInTaskbar=false;w.Opacity=0;w.StartPosition=FormStartPosition.Manual;w.Location=new Point(-32000,-32000);w.Show();w.PerformLayout();Application.DoEvents();using(var b=new Bitmap(w.Width,w.Height)){w.DrawToBitmap(b,new Rectangle(0,0,w.Width,w.Height));b.Save(args[1],System.Drawing.Imaging.ImageFormat.Png);}w.Hide();}message="RENDER OK";
    }else throw new Exception("Unbekannter Parameter");
    if(output!=null)File.WriteAllText(output,message);return 0;
   }catch(Exception ex){if(output!=null)File.WriteAllText(output,"ERROR: "+ex.Message);return 1;}}
   Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);Application.Run(new Window());return 0;
  }
 }
}
