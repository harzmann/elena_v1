using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Reflection;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Collections.Generic;
using System.Windows.Forms;
[assembly:AssemblyTitle("Aufzug-Konfiguration")]
[assembly:AssemblyCompany("eh-systemhaus e.K.")]
[assembly:AssemblyVersion("1.6.0.0")]
[assembly:AssemblyFileVersion("1.6.0.0")]
namespace LiftConfig {
 public sealed class Window:Form {
  readonly ComboBox drives=new ComboBox(),mode=new ComboBox(),trafficProfile=new ComboBox(),trafficClock=new ComboBox(),trafficIntensity=new ComboBox();
  readonly CheckBox wifi=new CheckBox(),autostart=new CheckBox(),show=new CheckBox();
  readonly TextBox ssid=new TextBox(),password=new TextBox(),device=new TextBox(),token=new TextBox(),diagnostics=new TextBox();
  readonly NumericUpDown seed=new NumericUpDown();
  readonly Label status=new Label();readonly TabControl tabs=new TabControl();
  readonly bool preview;
  Button Button(string text,EventHandler click){var b=new Button{Text=text,AutoSize=true,Height=34,Margin=new Padding(5)};b.Click+=click;return b;}
  TableLayoutPanel Page(string title) {
   var page=new TabPage(title);var table=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=2,AutoScroll=true,Padding=new Padding(18)};
   table.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,190));table.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));page.Controls.Add(table);tabs.TabPages.Add(page);return table;
  }
  void Row(TableLayoutPanel page,string label,Control input) {
   int row=page.RowCount++;page.RowStyles.Add(new RowStyle(SizeType.AutoSize));
   page.Controls.Add(new Label{Text=label,AutoSize=true,MaximumSize=new Size(180,0),Margin=new Padding(3,8,3,5)},0,row);
   input.Dock=DockStyle.Top;input.Margin=new Padding(3,4,3,6);page.Controls.Add(input,1,row);
  }
  public Window(bool demo=false,int tab=0) {
   AutoScaleDimensions=new SizeF(96,96);AutoScaleMode=AutoScaleMode.Dpi;
   preview=demo;Text="ELENA · Pico-Simulator konfigurieren";Icon=Elena.Branding.AppIcon();ClientSize=new Size(840,760);MinimumSize=new Size(780,720);StartPosition=FormStartPosition.CenterScreen;
   Font=new Font("Segoe UI",10);BackColor=Color.FromArgb(245,248,249);
   var root=new TableLayoutPanel{Dock=DockStyle.Fill,RowCount=5,ColumnCount=1,Padding=new Padding(18)};
   root.RowStyles.Add(new RowStyle(SizeType.Absolute,144));root.RowStyles.Add(new RowStyle(SizeType.Absolute,48));root.RowStyles.Add(new RowStyle(SizeType.Percent,100));root.RowStyles.Add(new RowStyle(SizeType.Absolute,56));root.RowStyles.Add(new RowStyle(SizeType.Absolute,54));Controls.Add(root);
   root.Controls.Add(Elena.Branding.Header("PICO-SIMULATOR  |  KONFIGURATION 1.6","Simulator, WLAN und Gerätezugang lokal einrichten"),0,0);
   var driveRow=new FlowLayoutPanel{Dock=DockStyle.Fill};driveRow.Controls.Add(new Label{Text="Pico-Datenträger",AutoSize=true,Margin=new Padding(3,10,10,3)});
   drives.Width=375;drives.DropDownStyle=ComboBoxStyle.DropDownList;drives.SelectedIndexChanged+=(s,e)=>LoadDrive();driveRow.Controls.Add(drives);driveRow.Controls.Add(Button("Neu suchen",(s,e)=>Discover()));root.Controls.Add(driveRow,0,1);
   tabs.Dock=DockStyle.Fill;root.Controls.Add(tabs,0,2);
   var simulation=Page("Simulator");mode.DropDownStyle=ComboBoxStyle.DropDownList;mode.Items.AddRange(new object[]{"Normalbetrieb","Demonstration mit Fehlerprofilen","Manueller Betrieb","Personenbetrieb (Richtungstasten)"});mode.SelectedIndex=0;
   Row(simulation,"Betriebsart beim Start",mode);autostart.Text="Simulation nach Einschalten starten";Row(simulation,"Startverhalten",autostart);
   seed.Minimum=1;seed.Maximum=UInt32.MaxValue;seed.Value=0x20405;Row(simulation,"Zufallsstartwert",seed);
   trafficProfile.DropDownStyle=trafficClock.DropDownStyle=trafficIntensity.DropDownStyle=ComboBoxStyle.DropDownList;
   trafficProfile.Items.AddRange(new object[]{"Gemischt","Wohnhaus","Büro"});trafficProfile.SelectedIndex=0;
   trafficClock.Items.AddRange(new object[]{"Tagesverlauf (Europe/Berlin)","Dauerbetrieb (ohne Uhrzeit)"});trafficClock.SelectedIndex=0;
   trafficIntensity.Items.AddRange(new object[]{"Ruhig (30 Personen/h)","Normal (120 Personen/h)","Stark (360 Personen/h)"});trafficIntensity.SelectedIndex=1;
   Row(simulation,"Personen: Gebäudeprofil",trafficProfile);Row(simulation,"Personen: Zeitbasis",trafficClock);Row(simulation,"Personen: Auslastung",trafficIntensity);
   Row(simulation,"Anlagenmodell",new Label{Text="5 Haltestellen · Echtzeitmodell · bestehende LCD-/I²C-/CSV-Funktionen",AutoSize=true,MaximumSize=new Size(470,0)});
   Row(simulation,"Übernahme",new Label{Text="Änderungen gelten nach Auswerfen und erneutem Einschalten. Im USB-PC-Modus bleibt die Simulation gestoppt.",AutoSize=true,MaximumSize=new Size(470,0)});
   var network=Page("WLAN & ELENA");wifi.Text="Direkte WLAN-Übertragung aktivieren";Row(network,"Übertragung",wifi);
   Row(network,"WLAN-Name (SSID)",ssid);password.UseSystemPasswordChar=true;Row(network,"WPA2-Passwort",password);
   Row(network,"ELENA-Adresse",new TextBox{ReadOnly=true,Text="https://"+Settings.Host});Row(network,"Geräte-ID",device);
   token.UseSystemPasswordChar=true;Row(network,"Individueller Gerätetoken",token);
   show.Text="Passwort und Token anzeigen";show.CheckedChanged+=(s,e)=>{password.UseSystemPasswordChar=token.UseSystemPasswordChar=!show.Checked;};Row(network,"",show);
   var accessButtons=new FlowLayoutPanel{AutoSize=true};accessButtons.Controls.Add(Button("Gerätezugang importieren",ImportAccess));accessButtons.Controls.Add(Button("Zugang vom PC prüfen",CheckAccess));Row(network,"Gerätezuordnung",accessButtons);
   Row(network,"Voraussetzung",new Label{Text="2,4-GHz-WLAN mit WPA2-Personal. Zugangsdaten werden auf dieser SD-Karte gespeichert. Nicht weitergeben.",AutoSize=true,MaximumSize=new Size(470,0)});
   var diagnostic=Page("Zeit & Diagnose");Row(diagnostic,"Uhrzeit",Button("RTCSync öffnen",(s,e)=>Guard(()=>Process.Start(Path.Combine(Drive(),"Aufzug-RTCSync.exe")))));
   diagnostics.Multiline=true;diagnostics.ReadOnly=true;diagnostics.ScrollBars=ScrollBars.Vertical;diagnostics.Height=140;Row(diagnostic,"Letzter Gerätestatus",diagnostics);
   Row(diagnostic,"Übertragungspuffer",Button("Nicht übertragene Messungen löschen…",ClearQueue));
   Row(diagnostic,"Hinweis",new Label{Text="Der Status stammt vom letzten autonomen Betrieb vor dem USB-Anschluss. Gelöschte Puffermessungen lassen sich nicht erneut übertragen.",AutoSize=true,MaximumSize=new Size(470,0)});
   tabs.SelectedIndex=Math.Max(0,Math.Min(2,tab));
   var footer=new FlowLayoutPanel{Dock=DockStyle.Fill,FlowDirection=FlowDirection.RightToLeft};footer.Controls.Add(Button("Auf Pico speichern",Save));footer.Controls.Add(Button("Erneut laden",(s,e)=>LoadDrive()));footer.Controls.Add(Button("Webzentrale öffnen",(s,e)=>Process.Start("https://"+Settings.Host)));root.Controls.Add(footer,0,3);
   status.Dock=DockStyle.Fill;status.ForeColor=Color.FromArgb(36,78,87);status.Text="Pico über USB verbinden und den Simulator-Datenträger auswählen.";root.Controls.Add(status,0,4);
   if(preview){drives.Items.Add("PICO-SIMULATOR (USB)");drives.SelectedIndex=0;status.Text="Vorschau · Zugangsdaten werden ausschließlich lokal auf dem Pico gespeichert.";diagnostics.Text="Firmware 1.6.0\r\nWLAN: verbunden\r\nHTTPS: bestätigt\r\nPuffer: 0 Messungen";}
   else Shown+=(s,e)=>Discover();
  }
  void Guard(Action action){try{action();}catch(Exception ex){status.Text=ex.Message;MessageBox.Show(this,ex.Message,"Pico-Konfiguration",MessageBoxButtons.OK,MessageBoxIcon.Warning);}}
  string Drive(){if(drives.SelectedItem==null)throw new InvalidOperationException("Bitte einen Pico-Datenträger wählen.");string root=Convert.ToString(drives.SelectedItem);Settings.CheckDrive(root);return root;}
  Settings Values(){Guid parsed;string identity=device.Text.Trim();if(Guid.TryParse(identity,out parsed))identity=parsed.ToString("D");return new Settings{Wifi=wifi.Checked,AutoStart=autostart.Checked,Mode=mode.SelectedIndex,TrafficProfile=trafficProfile.SelectedIndex,TrafficClock=trafficClock.SelectedIndex,TrafficIntensity=trafficIntensity.SelectedIndex,Seed=(uint)seed.Value,Ssid=ssid.Text,Password=password.Text,Token=token.Text.Trim(),Device=identity};}
  void Apply(Settings c){wifi.Checked=c.Wifi;autostart.Checked=c.AutoStart;mode.SelectedIndex=c.Mode;trafficProfile.SelectedIndex=c.TrafficProfile;trafficClock.SelectedIndex=c.TrafficClock;trafficIntensity.SelectedIndex=c.TrafficIntensity;seed.Value=c.Seed;ssid.Text=c.Ssid;password.Text=c.Password;token.Text=c.Token;device.Text=c.Device;show.Checked=false;}
  void Discover(){Guard(()=>{
   drives.Items.Clear();
   foreach(var drive in DriveInfo.GetDrives())try{if(drive.DriveType!=DriveType.Network&&drive.IsReady){Settings.CheckDrive(drive.RootDirectory.FullName);drives.Items.Add(drive.RootDirectory.FullName);}}catch{}
   if(drives.Items.Count==1)drives.SelectedIndex=0;else status.Text=drives.Items.Count==0?"Kein Pico-Simulator gefunden. Neue Firmware und SD-Karte prüfen.":"Mehrere Simulatoren gefunden; den gewünschten Datenträger wählen.";
  });}
  void LoadDrive(){if(preview)return;Guard(()=>{string root=Drive();Apply(Settings.Load(root));string path=Path.Combine(root,"ELENAST.TXT");diagnostics.Text=File.Exists(path)&&new FileInfo(path).Length<2048?File.ReadAllText(path):"Noch kein gespeicherter Netzwerkstatus.";status.Text="Einstellungen geladen. Speichern übernimmt sie für den nächsten Neustart.";});}
  void ImportAccess(object sender,EventArgs e){using(var dialog=new OpenFileDialog{Filter="ELENA-Gerätezugang (*.json)|*.json",Title="Lokale Gerätezugangsdatei auswählen"})if(dialog.ShowDialog(this)==DialogResult.OK)Guard(()=>{var c=Values();c.ImportAccess(dialog.FileName);device.Text=c.Device;token.Text=c.Token;status.Text="Gerätezugang lokal übernommen. WLAN einrichten und auf Pico speichern.";});}
  async void CheckAccess(object sender,EventArgs e){
   try{var c=Values();c.ValidateIdentity();status.Text="Gerätezugang wird vom Windows-PC über HTTPS geprüft…";
    string name=await Task.Run(()=>AccessCheck.Verify(c));status.Text="Zugang bestätigt: "+name+". Die WLAN-Verbindung des Pico wird nach dem Neustart geprüft.";
   }catch(WebException ex){var response=ex.Response as HttpWebResponse;status.Text=response==null?"ELENA ist vom PC nicht erreichbar. Internet und Serveradresse prüfen.":"ELENA lehnt den Gerätezugang ab (HTTP "+(int)response.StatusCode+").";if(response!=null)response.Close();}
   catch(Exception ex){status.Text=ex.Message;}
  }
  void Save(object sender,EventArgs e){Guard(()=>{
   string root=Drive();var c=Values();c.Validate();var previous=Settings.Load(root);string queue=Path.Combine(root,"NETQUEUE.BIN");
   if(c.Device!=previous.Device&&File.Exists(queue)){
    if(MessageBox.Show(this,"Die Geräte-ID wurde geändert. Der vorhandene Puffer gehört zum bisherigen Gerät. Puffer unwiderruflich löschen und die neuen Einstellungen speichern?","Gerätezuordnung ändern",MessageBoxButtons.YesNo,MessageBoxIcon.Warning)!=DialogResult.Yes)return;
    File.Delete(queue);
   }
   c.Save(root);status.Text="Gespeichert. Dieses Fenster schließen, Datenträger sicher auswerfen und Pico ohne PC-Verbindung neu einschalten.";
  });}
  void ClearQueue(object sender,EventArgs e){Guard(()=>{string root=Drive();if(MessageBox.Show(this,"Alle noch nicht übertragenen Puffermessungen dieses Pico unwiderruflich löschen?","Übertragungspuffer löschen",MessageBoxButtons.YesNo,MessageBoxIcon.Warning)==DialogResult.Yes){string path=Path.Combine(root,"NETQUEUE.BIN");if(File.Exists(path))File.Delete(path);status.Text="Übertragungspuffer gelöscht. Pico nach sicherem Auswerfen neu starten.";}});}
 }
 static class Program {
  [STAThread] static int Main(string[] args){
   Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
   if(args.Length>0){try{
    if(args[0]=="--self-test"){Settings.SelfTest();File.WriteAllText(args[2],"SELFTEST OK");return 0;}
    if(args[0]=="--check-access"){try{var c=new Settings();c.ImportAccess(args[1]);AccessCheck.Verify(c);File.WriteAllText(args[2],"ACCESS OK");return 0;}catch{File.WriteAllText(args[2],"ACCESS FAILED");return 1;}}
    if(args[0]=="--render"){int tab=args.Length>2?Int32.Parse(args[2]):0;using(var w=new Window(true,tab)){w.ShowInTaskbar=false;w.Opacity=0;w.StartPosition=FormStartPosition.Manual;w.Location=new Point(-32000,-32000);w.Show();w.PerformLayout();Application.DoEvents();using(var b=new Bitmap(w.Width,w.Height)){w.DrawToBitmap(b,new Rectangle(0,0,w.Width,w.Height));b.Save(args[1],System.Drawing.Imaging.ImageFormat.Png);}w.Hide();}return 0;}
   }catch{return 1;}return 1;}
   Application.Run(new Window());return 0;
  }
 }
}
