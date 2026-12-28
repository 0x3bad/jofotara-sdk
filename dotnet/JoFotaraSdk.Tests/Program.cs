using JoFotaraSdk;
using System.Xml.Linq;
static void Assert(bool result){if(!result)throw new Exception("Assertion failed");}
var i=new Invoice("D","11111111-1111-4111-8111-111111111111","2026-12-28",1,"012",new("Demo","00000000","0000000"),new[]{new Line("قهوة","2","10","16","S","1")});
XNamespace c="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2";
string Payable(Invoice x)=>XDocument.Parse(InvoiceBuilder.Build(x)).Descendants(c+"PayableAmount").Single().Value;
Assert(Payable(i)=="22.040000000");
Assert(Payable(i with{Lines=new[]{i.Lines[0] with{ConsumerPrice="12"}}})=="22.840000000");
int count=0;
foreach(var currency in "JOD USD EUR SAR AED OMR GBP QAR KWD BHD AUD CAD JPY CHF TRY SYP EGP SEK".Split(' '))
for(int s=0;s<6;s++)for(int p=1;p<=2;p++)for(int t=1;t<=3;t++){
 var expanded=i with{Profile=$"{s}{p}{t}",Currency=currency,Buyer=new("Buyer","00000000","TN"),Lines=new[]{i.Lines[0] with{Rate="0",Category="O"}}};
 Assert(Payable(expanded)=="19.000000000");count++;
}
Assert(count==648);
Assert(!Result.Parse(200,"{\"EINV_STATUS\":\"SUBMITTED\",\"EINV_QR\":\"fake\",\"simulated\":true}").Accepted);
Console.WriteLine($"Offline assertions passed: {count} profile/currency combinations and additional cases.");
foreach(var json in new [] {"{\"EINV_STATUS\":\"SUBMITTED\",\"EINV_QR\":\"fake\",\"official\":false}","{\"EINV_STATUS\":\"SUBMITTED\",\"EINV_QR\":\"SIMULATED-NOT-OFFICIAL\"}"})
    Assert(!Result.Parse(200,json).Accepted);
try { using var bad=new ProductionClient("id","x\r\nInjected:yes",true); throw new Exception("Accepted bad credentials"); } catch(ArgumentException) {}

var rng=new Random(2630);
for(int n=0;n<500;n++) {
 var q=rng.Next(1,101);var price=rng.Next(1,101);var discount=rng.Next(0,q*price+1);
 var x=i with{Buyer=new("Synthetic"),Lines=new[]{new Line("Synthetic",q.ToString(),price.ToString(),"16","S",discount.ToString())}};
 var expected=((q*price-discount)*1.16m).ToString("F9",System.Globalization.CultureInfo.InvariantCulture);
 Assert(Payable(x)==expected);
}
Console.WriteLine("500 deterministic arithmetic property cases passed.");
