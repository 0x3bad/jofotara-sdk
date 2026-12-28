using System.Text;
using System.Text.Json;
using System.Xml;
namespace JoFotaraSdk;
public sealed record Result(int HttpStatus,string Status,string? QR,bool Accepted,JsonElement Raw)
{
    public static Result Parse(int status,string json)
    {
        using var doc=JsonDocument.Parse(json);var r=doc.RootElement;
        if(!r.TryGetProperty("EINV_STATUS",out var s)||s.ValueKind!=JsonValueKind.String)throw new InvalidDataException("Unknown submission outcome");
        string? qr=r.TryGetProperty("EINV_QR",out var q)&&q.ValueKind==JsonValueKind.String?q.GetString():null;
        bool simulated=r.TryGetProperty("simulated",out var m)&&m.ValueKind!=JsonValueKind.False;
        bool notOfficial=r.TryGetProperty("official",out var o)&&o.ValueKind!=JsonValueKind.True;
        string state=s.GetString()!;
        return new(status,state,qr,status==200&&(state=="SUBMITTED"||state=="ALREADY_SUBMITTED")&&!string.IsNullOrWhiteSpace(qr)&&!simulated&&!notOfficial&&qr!.Trim()!="SIMULATED-NOT-OFFICIAL",r.Clone());
    }
}
public sealed class ProductionClient:IDisposable
{
    public const string Endpoint="https://backend.jofotara.gov.jo/core/invoices/";
    private readonly HttpClient http;
    private readonly string clientId,secret;
    public ProductionClient(string clientId,string secretKey,bool live=false)
    {
        if(!live||string.IsNullOrWhiteSpace(clientId)||string.IsNullOrWhiteSpace(secretKey)||(clientId+secretKey).Any(c=>char.IsWhiteSpace(c)||char.IsControl(c)))throw new ArgumentException("Explicit live authorization and credentials required");
        this.clientId=clientId;secret=secretKey;http=new HttpClient(new HttpClientHandler{AllowAutoRedirect=false,UseProxy=false}){Timeout=TimeSpan.FromSeconds(30)};
    }
    public async Task<Result> SubmitXmlAsync(string xml,CancellationToken cancellationToken=default)
    {
        if(Encoding.UTF8.GetByteCount(xml)>2*1024*1024||xml.Contains("<!DOCTYPE",StringComparison.OrdinalIgnoreCase)||xml.Contains("<!ENTITY",StringComparison.OrdinalIgnoreCase)||xml.Contains('\0'))throw new ArgumentException("Unsafe XML");
        using(var reader=XmlReader.Create(new StringReader(xml),new XmlReaderSettings{DtdProcessing=DtdProcessing.Prohibit,XmlResolver=null,MaxCharactersInDocument=2*1024*1024})) { reader.MoveToContent(); if(reader.LocalName!="Invoice"||reader.NamespaceURI!="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2")throw new ArgumentException("Expected UBL Invoice XML"); while(reader.Read()){} }
        using var timeout=CancellationTokenSource.CreateLinkedTokenSource(cancellationToken);timeout.CancelAfter(TimeSpan.FromSeconds(30));cancellationToken=timeout.Token;
        using var request=new HttpRequestMessage(HttpMethod.Post,Endpoint);
        request.Headers.Add("Client-Id",clientId);request.Headers.Add("Secret-Key",secret);
        request.Content=new StringContent(JsonSerializer.Serialize(new{invoice=Convert.ToBase64String(Encoding.UTF8.GetBytes(xml))}),Encoding.UTF8,"application/json");
        using var response=await http.SendAsync(request,HttpCompletionOption.ResponseHeadersRead,cancellationToken);
        using var stream=await response.Content.ReadAsStreamAsync(cancellationToken);using var buffer=new MemoryStream();byte[] chunk=new byte[8192];int n;
        while((n=await stream.ReadAsync(chunk.AsMemory(),cancellationToken))>0){if(buffer.Length+n>16*1024*1024)throw new InvalidDataException("Response too large; outcome unknown");buffer.Write(chunk,0,n);}
        return Result.Parse((int)response.StatusCode,Encoding.UTF8.GetString(buffer.ToArray()));
    }
    public void Dispose()=>http.Dispose();
}
