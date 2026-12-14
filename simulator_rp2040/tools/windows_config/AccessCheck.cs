using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Web.Script.Serialization;
namespace LiftConfig {
 public static class AccessCheck {
  public static string Verify(Settings c) {
   c.ValidateIdentity();ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
   var request=(HttpWebRequest)WebRequest.Create("https://"+Settings.Host+"/api/v1/ingest/identity");
   request.Timeout=8000;request.ReadWriteTimeout=8000;request.Headers["Authorization"]="Bearer "+c.Token;
   using(var response=(HttpWebResponse)request.GetResponse())using(var reader=new StreamReader(response.GetResponseStream())){
    var value=new JavaScriptSerializer().Deserialize<Dictionary<string,object>>(reader.ReadToEnd());
    if(Convert.ToString(value["device_id"])!=c.Device)throw new InvalidDataException("Token und Geräte-ID gehören nicht zusammen.");
    if(Convert.ToString(value["kind"])!="pico")throw new InvalidDataException("Dieser Zugang gehört nicht zu einem Pico-Simulator.");
    return Convert.ToString(value["name"]);
   }
  }
 }
}
