// Protocol/port discovery adapted with permission from Tiny DLTNG tools/windows_time/Program.cs.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Ports;
using System.Globalization;
using System.Management;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Drawing;
using System.Reflection;
[assembly: AssemblyTitle("Aufzug-RTCSync")]
[assembly: AssemblyProduct("Aufzug-RTCSync")]
[assembly: AssemblyCompany("eh-systemhaus e.K.")]
[assembly: AssemblyVersion("1.4.0.0")]
[assembly: AssemblyFileVersion("1.4.0.0")]
namespace LiftTime {
static class L { public static string T(string s) { return s; } }
    public sealed class Device {
        public string Port, Serial;
        public override string ToString() { return Port + "  /  " + Serial; }
    }
    public static class Protocol {
        // Bounded input, no REPL commands, Ctrl+C or reset signals.
        public static string Reply(Func<int> read, string prefix, int timeout) {
            var timer = Stopwatch.StartNew(); var line = new StringBuilder(); bool discard = false;
            while (timer.ElapsedMilliseconds < timeout) {
                int c;
                try { c = read(); } catch (TimeoutException) { continue; }
                if (c < 0) continue;
                if (c == 10) {
                    string value = line.ToString().Trim(); line.Length = 0;
                    bool valid = !discard; discard = false;
                    if (valid && value.StartsWith(prefix, StringComparison.Ordinal)) return value;
                } else if (!discard) {
                    if (line.Length >= 256) { line.Length = 0; discard = true; }
                    else line.Append((char)c);
                }
            }
            throw new TimeoutException(L.T("Keine passende Antwort vom Pico. Firmware starten / Konsole schließen."));
        }
        public static string Exchange(Action<string> write, Func<string,string> reply, string nonce, Func<string> timestamp) {
            write("LIFT-TIME? " + nonce + "\n");
            if (reply("LIFT-TIME READY " + nonce + " ") != "LIFT-TIME READY " + nonce + " V1")
                throw new InvalidDataException(L.T("Nicht unterstütztes Zeitprotokoll."));
            string utc=timestamp();
            write("LIFT-TIME " + nonce + " " + utc + "\n");
            if (reply("LIFT-TIME ") != "LIFT-TIME OK " + nonce + " " + utc)
                throw new InvalidDataException(L.T("Pico hat die Uhrzeit nicht bestätigt."));
            return utc;
        }
        public static List<Device> Devices() {
            var result = new List<Device>();
            using (var search = new ManagementObjectSearcher("SELECT Name, PNPDeviceID FROM Win32_PnPEntity WHERE Name LIKE '%(COM%'") )
            using (var items = search.Get()) {
                foreach (ManagementObject item in items) {
                    using (item) {
                        string id = Convert.ToString(item["PNPDeviceID"]);
                        if (id.IndexOf("VID_CAFE&PID_4003", StringComparison.OrdinalIgnoreCase) < 0) continue;
                        var port = Regex.Match(Convert.ToString(item["Name"]), @"\((COM[0-9]+)\)");
                        if (port.Success) result.Add(new Device { Port=port.Groups[1].Value, Serial=id.Substring(id.LastIndexOf('\\')+1) });
                    }
                }
            }
            return result;
        }
        public static string Sync(Device device) {
            using (var port = new SerialPort(device.Port,115200,Parity.None,8,StopBits.One)) {
                port.ReadTimeout=100; port.WriteTimeout=1000; port.DtrEnable=true; port.RtsEnable=false;
                port.Encoding=Encoding.ASCII; port.Open(); port.DiscardInBuffer();
                // Capture UTC immediately before sending the time frame, after identification.
                string nonce=Guid.NewGuid().ToString("N").Substring(0,8);
                return Exchange(port.Write, prefix=>Reply(port.ReadByte,prefix,2000),nonce,
                    ()=>DateTime.UtcNow.ToString("yyyy-MM-dd'T'HH:mm:ss'Z'",CultureInfo.InvariantCulture));
            }
        }
        public static void SelfTest() {
            string stamp="2026-10-16T12:00:00Z", token="1234abcd";
            var writes=new List<string>(); var answers=new Queue<string>();
            answers.Enqueue("LIFT-TIME READY " + token + " V1"); answers.Enqueue("LIFT-TIME OK " + token + " " + stamp);
            if (Exchange(writes.Add, p=>answers.Dequeue(),token,()=>stamp)!=stamp || writes.Count!=2) throw new Exception("Handshake");
            bool rejected=false;
            try { Exchange(writes.Add,p=>"LIFT-TIME READY " + token + " V2",token,()=>stamp); }
            catch (InvalidDataException) { rejected=true; }
            if (!rejected) throw new Exception("Version validation");
            rejected=false; answers.Enqueue("LIFT-TIME READY " + token + " V1"); answers.Enqueue("LIFT-TIME OK wrong " + stamp);
            try { Exchange(writes.Add,p=>answers.Dequeue(),token,()=>stamp); } catch (InvalidDataException) { rejected=true; }
            if (!rejected) throw new Exception("Nonce validation");
            string text=new string('x',300)+"\nLIFT-TIME READY bad V1\nLIFT-TIME READY " + token + " V1\r\n"; int pos=0;
            if (Reply(()=>pos<text.Length?text[pos++]:-1,"LIFT-TIME READY " + token + " ",2000)!= "LIFT-TIME READY " + token + " V1") throw new Exception("Bounded lines");
            rejected=false; try { Reply(()=>-1,"missing",10); } catch (TimeoutException) { rejected=true; }
            if (!rejected) throw new Exception("Deadline");
        }
    }

}
