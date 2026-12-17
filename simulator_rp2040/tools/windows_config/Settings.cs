using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Web.Script.Serialization;

namespace LiftConfig {
 public sealed class Settings {
  public bool Wifi, AutoStart;
  public int Mode;
  public int TrafficProfile,TrafficClock,TrafficIntensity=1;
  public uint Seed=0x20405;
  public string Ssid="",Password="",Token="",Device="";
  public const string Header="ELENA-PICO/2", LegacyHeader="ELENA-PICO/1", Host="elena.fleeton.info";
  static readonly UTF8Encoding Utf8=new UTF8Encoding(false,true);
  static void Text(string value,int maximum,string label) {
   if(Utf8.GetByteCount(value)>maximum)throw new InvalidDataException(label+": zu lang.");
   foreach(char c in value)if(c<32||c==127)throw new InvalidDataException(label+": Steuerzeichen sind nicht erlaubt.");
  }
  public void ValidateIdentity() {
   if(!Regex.IsMatch(Device,"\\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\\z"))throw new InvalidDataException("Gültige Geräte-ID benötigt.");
   if(!Regex.IsMatch(Token,"\\A[A-Za-z0-9_.~-]{32,96}\\z"))throw new InvalidDataException("Gültiger individueller Gerätetoken benötigt.");
  }
  public void Validate() {
   if(Mode<0||Mode>3||Seed==0||TrafficProfile<0||TrafficProfile>2||TrafficClock<0||TrafficClock>1||TrafficIntensity<0||TrafficIntensity>2)throw new InvalidDataException("Ungültiger Simulationsmodus, Personenparameter oder Zufallsstartwert.");
   Text(Ssid,32,"WLAN-Name");Text(Password,63,"WLAN-Passwort");Text(Token,96,"Gerätetoken");Text(Device,36,"Geräte-ID");
   if(Wifi){if(Ssid.Length==0||Utf8.GetByteCount(Password)<8)throw new InvalidDataException("WLAN-Name und WPA2-Passwort (8–63 UTF-8-Bytes) benötigt.");ValidateIdentity();}
  }
  public string Serialize() {
   Validate();return Header+"\r\nwifi="+(Wifi?"1":"0")+"\r\nssid="+Ssid+"\r\npassword="+Password+"\r\ntoken="+Token+"\r\ndevice_id="+Device+"\r\nmode="+Mode+"\r\nautostart="+(AutoStart?"1":"0")+"\r\nseed="+Seed.ToString(CultureInfo.InvariantCulture)+"\r\ntraffic_profile="+TrafficProfile+"\r\ntraffic_clock="+TrafficClock+"\r\ntraffic_intensity="+TrafficIntensity+"\r\n";
  }
  public static Settings Parse(string text) {
   if(Utf8.GetByteCount(text)>768||text.IndexOf('\0')>=0)throw new InvalidDataException("Konfigurationsdatei beschädigt oder zu groß.");
   var lines=text.Replace("\r\n","\n").Split('\n');if(lines.Length==0||(lines[0]!=Header&&lines[0]!=LegacyHeader))throw new InvalidDataException("Nicht unterstütztes Konfigurationsformat.");bool legacy=lines[0]==LegacyHeader;
   var values=new Dictionary<string,string>(StringComparer.Ordinal);
   for(int i=1;i<lines.Length;i++){if(lines[i].Length==0)continue;int p=lines[i].IndexOf('=');if(p<=0)throw new InvalidDataException("Ungültige Konfigurationszeile.");string key=lines[i].Substring(0,p);if(values.ContainsKey(key))throw new InvalidDataException("Doppeltes Konfigurationsfeld.");values.Add(key,lines[i].Substring(p+1));}
   string[] keys=legacy?new[]{"wifi","ssid","password","token","device_id","mode","autostart","seed"}:new[]{"wifi","ssid","password","token","device_id","mode","autostart","seed","traffic_profile","traffic_clock","traffic_intensity"};if(values.Count!=keys.Length)throw new InvalidDataException("Unvollständige oder unbekannte Konfigurationsfelder.");
   foreach(string key in keys)if(!values.ContainsKey(key))throw new InvalidDataException("Konfigurationsfeld fehlt: "+key);
   if((values["wifi"]!="0"&&values["wifi"]!="1")||(values["autostart"]!="0"&&values["autostart"]!="1")||!Regex.IsMatch(values["mode"],legacy?"\\A[0-2]\\z":"\\A[0-3]\\z")||!Regex.IsMatch(values["seed"],"\\A[0-9]{1,10}\\z"))throw new InvalidDataException("Ungültiger Einstellungswert.");
   if(!legacy&&(!Regex.IsMatch(values["traffic_profile"],"\\A[0-2]\\z")||!Regex.IsMatch(values["traffic_clock"],"\\A[0-1]\\z")||!Regex.IsMatch(values["traffic_intensity"],"\\A[0-2]\\z")))throw new InvalidDataException("Ungültige Personenparameter.");
   uint seed;if(!UInt32.TryParse(values["seed"],NumberStyles.None,CultureInfo.InvariantCulture,out seed))throw new InvalidDataException("Ungültiger Zufallsstartwert.");
   var c=new Settings{Wifi=values["wifi"]=="1",AutoStart=values["autostart"]=="1",Mode=Int32.Parse(values["mode"],CultureInfo.InvariantCulture),Seed=seed,Ssid=values["ssid"],Password=values["password"],Token=values["token"],Device=values["device_id"]};if(!legacy){c.TrafficProfile=Int32.Parse(values["traffic_profile"],CultureInfo.InvariantCulture);c.TrafficClock=Int32.Parse(values["traffic_clock"],CultureInfo.InvariantCulture);c.TrafficIntensity=Int32.Parse(values["traffic_intensity"],CultureInfo.InvariantCulture);}c.Validate();return c;
  }
  public static void CheckDrive(string root) {
   string marker=Path.Combine(root,"ELENADEV.TXT");
   if(!File.Exists(marker))throw new InvalidDataException("Bitte den Datenträger des Pico-Simulators wählen.");
   string text=File.ReadAllText(marker,Utf8);
   if(text.Length>256||(!text.StartsWith(Header+"\r\nboard=pico2_w\r\n",StringComparison.Ordinal)&&!text.StartsWith(LegacyHeader+"\r\nboard=pico2_w\r\n",StringComparison.Ordinal)))throw new InvalidDataException("Der Datenträger gehört nicht zum unterstützten Pico-Simulator.");
  }
  public static Settings Load(string root) {
   CheckDrive(root);string path=Path.Combine(root,"ELENA.CFG");if(!File.Exists(path))path=Path.Combine(root,"ELENA.BAK");
   return File.Exists(path)?Parse(File.ReadAllText(path,Utf8)):new Settings();
  }
  public void Save(string root) {
   CheckDrive(root);string text=Serialize(),target=Path.Combine(root,"ELENA.CFG"),pending=Path.Combine(root,"ELENA.NEW"),backup=Path.Combine(root,"ELENA.BAK");
   byte[] data=Utf8.GetBytes(text);
   using(var file=new FileStream(pending,FileMode.Create,FileAccess.Write,FileShare.None,4096,FileOptions.WriteThrough)){file.Write(data,0,data.Length);file.Flush(true);}
   Parse(File.ReadAllText(pending,Utf8));
   if(File.Exists(target)){if(File.Exists(backup))File.Delete(backup);File.Move(target,backup);}
   try {File.Move(pending,target);if(File.ReadAllText(target,Utf8)!=text)throw new IOException("Kontrolllesen der Konfiguration fehlgeschlagen.");}
   catch {if(!File.Exists(target)&&File.Exists(backup))File.Move(backup,target);throw;}
   if(File.Exists(backup))File.Delete(backup);
  }
  public void ImportAccess(string path) {
   if(new FileInfo(path).Length>4096)throw new InvalidDataException("Zugangsdatei zu groß.");
   var json=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(File.ReadAllText(path,Utf8));
   if(json==null||!json.ContainsKey("device_id")||!json.ContainsKey("device_token"))throw new InvalidDataException("Die Datei benötigt device_id und device_token.");
   string oldDevice=Device,oldToken=Token;
   Device=Convert.ToString(json["device_id"],CultureInfo.InvariantCulture).ToLowerInvariant();Token=Convert.ToString(json["device_token"],CultureInfo.InvariantCulture);
   try {ValidateIdentity();}catch {Device=oldDevice;Token=oldToken;throw;}
  }
  public static void SelfTest() {
   string root=Path.Combine(Path.GetTempPath(),"elena-config-test-"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(root);
   try {
    File.WriteAllText(Path.Combine(root,"ELENADEV.TXT"),Header+"\r\nboard=pico2_w\r\nfirmware=1.6.0\r\n",Utf8);
    var a=new Settings{Wifi=true,Ssid="Labor ä",Password="local-test-only",Token=new string('x',48),Device="c2aa1012-4155-4fad-9050-e18c5a670017",Mode=2,AutoStart=true,Seed=123};a.Save(root);
    var b=Load(root);if(b.Ssid!=a.Ssid||b.Token!=a.Token||b.Mode!=2||b.Seed!=123||!b.AutoStart)throw new Exception("Round trip");
    a.Mode=3;a.TrafficProfile=2;a.TrafficClock=1;a.TrafficIntensity=2;a.Save(root);b=Load(root);if(b.Mode!=3||b.TrafficProfile!=2||b.TrafficClock!=1||b.TrafficIntensity!=2)throw new Exception("People settings round trip");
    string old=a.Serialize().Replace(Header,LegacyHeader).Replace("mode=3","mode=2");old=old.Substring(0,old.IndexOf("traffic_profile=",StringComparison.Ordinal));b=Parse(old);if(b.Mode!=2||b.TrafficProfile!=0||b.TrafficClock!=0||b.TrafficIntensity!=1)throw new Exception("Legacy settings defaults");
    a.Mode=1;a.Save(root);if(Load(root).Mode!=1||File.Exists(Path.Combine(root,"ELENA.BAK")))throw new Exception("Atomic replacement");
    bool rejected=false;try{Parse(a.Serialize()+"wifi=1\r\n");}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Duplicate key");
    rejected=false;try{Parse(a.Serialize().Replace("wifi=1","wifi=true"));}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Strict boolean");
    a.Ssid=new string('ä',17);rejected=false;try{a.Validate();}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("UTF-8 SSID limit");
    rejected=false;try{CheckDrive(Path.GetTempPath());}catch(InvalidDataException){rejected=true;}if(!rejected)throw new Exception("Drive identity");
    string access=Path.Combine(root,"access.json");File.WriteAllText(access,"{\"device_id\":\"c2aa1012-4155-4fad-9050-e18c5a670017\",\"device_token\":\""+new string('y',48)+"\"}");b.ImportAccess(access);if(b.Token!=new string('y',48))throw new Exception("Access import");
   }finally{string target=Path.GetFullPath(root),prefix=Path.GetFullPath(Path.Combine(Path.GetTempPath(),"elena-config-test-"));if(!target.StartsWith(prefix,StringComparison.OrdinalIgnoreCase))throw new IOException("Unexpected self-test directory.");Directory.Delete(target,true);}
  }
 }
}
