using System.Globalization;
using System.Text;
using System.Numerics;
using System.Text.RegularExpressions;
using System.Xml.Linq;
namespace JoFotaraSdk;

public sealed record Seller(string Name,string TaxId,string IncomeSource);
public sealed record Buyer(string Name,string? Id=null,string? IdScheme=null);
public sealed record ReturnReference(string Id,string Uuid,string OriginalTotal,string Reason);
public sealed record Line(string Name,string Quantity,string UnitPrice,string Rate="0",string Category="O",string Discount="0",string SpecialTax="0",string? ConsumerPrice=null);
public sealed record Invoice(string Id,string Uuid,string IssueDate,long Counter,string Profile,Seller Seller,IReadOnlyList<Line> Lines,string Currency="JOD",Buyer? Buyer=null,ReturnReference? ReturnReference=null,string? Note=null);

public static class InvoiceBuilder
{
    private static readonly XNamespace I="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2";
    private static readonly XNamespace C="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2";
    private static readonly XNamespace A="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2";
    private static readonly BigInteger Scale=1000000000;
    private static readonly HashSet<string> Currencies=new("JOD USD EUR SAR AED OMR GBP QAR KWD BHD AUD CAD JPY CHF TRY SYP EGP SEK".Split(' '));
    private static BigInteger D(string s)
    {
        if(s is null||!Regex.IsMatch(s,@"\A[0-9]{1,15}(\.[0-9]{1,9})?\z"))throw new ArgumentException("Invalid decimal string");
        var p=s.Split('.');return BigInteger.Parse(p[0]+(p.Length==2?p[1]:"").PadRight(9,'0'),CultureInfo.InvariantCulture);
    }
    private static string F(BigInteger x) {if(x<0||x>=BigInteger.Pow(10,33))throw new ArgumentException("Amount outside local profile bounds");return (x/Scale).ToString(CultureInfo.InvariantCulture)+"."+(x%Scale).ToString("D9",CultureInfo.InvariantCulture);}
    private static BigInteger Round(BigInteger x,BigInteger y)=>(x+y/2)/y;
    private static bool Valid(string? x)=>!string.IsNullOrWhiteSpace(x)&&Encoding.UTF8.GetByteCount(x)<=4096;
    private static bool Digits(string? x)=>x is not null&&Regex.IsMatch(x,@"\A[0-9]+\z");
    private static XElement B(string n,string v,params XAttribute[] attrs)=>new(C+n,attrs,v);
    private static XElement Agg(string n,params object?[] children)=>new(A+n,children);
    private static XElement Money(string n,BigInteger x)=>B(n,F(x),new XAttribute("currencyID","JO"));
    private static XElement Address()=>Agg("PostalAddress",Agg("Country",B("IdentificationCode","JO")));
    private static XElement Vat(string? id=null)=>Agg("PartyTaxScheme",id is null?null:B("CompanyID",id),Agg("TaxScheme",B("ID","VAT")));
    private static XElement Legal(string? name=null)=>Agg("PartyLegalEntity",name is null?null:B("RegistrationName",name));
    private static XElement Allowance(BigInteger x,string reason)=>Agg("AllowanceCharge",B("ChargeIndicator","false"),B("AllowanceChargeReason",reason),Money("Amount",x));
    private static XElement Subtotal(BigInteger net,BigInteger amount,string cat,string scheme,BigInteger? rate,bool taxable)=>Agg("TaxSubtotal",taxable?Money("TaxableAmount",net):null,Money("TaxAmount",amount),Agg("TaxCategory",B("ID",cat,new XAttribute("schemeAgencyID","6"),new XAttribute("schemeID","UN/ECE 5305")),rate is null?null:B("Percent",F(rate.Value)),Agg("TaxScheme",B("ID",scheme,new XAttribute("schemeAgencyID","6"),new XAttribute("schemeID","UN/ECE 5153")))));
    public static string Build(Invoice i)
    {
        if(!Valid(i.Id)||!Guid.TryParseExact(i.Uuid,"D",out _)||!DateOnly.TryParseExact(i.IssueDate,"yyyy-MM-dd",CultureInfo.InvariantCulture,DateTimeStyles.None,out _)||!Regex.IsMatch(i.Profile,@"\A[0-5][12][123]\z")||!Currencies.Contains(i.Currency)||i.Counter<1||i.Lines.Count is <1 or >1000||!Valid(i.Seller.Name)||!Digits(i.Seller.TaxId)||!Digits(i.Seller.IncomeSource))throw new ArgumentException("Invalid invoice");
        bool income=i.Profile[2]=='1',special=i.Profile[2]=='3';
        BigInteger gross=0,discount=0,tax=0,total=0;var lines=new List<XElement>();int lineId=0;
        foreach(var l in i.Lines)
        {
            var q=D(l.Quantity);var p=D(l.UnitPrice);var d=D(l.Discount);var s=D(l.SpecialTax);var r=D(l.Rate);var consumer=D(l.ConsumerPrice??l.UnitPrice);
            if(!Valid(l.Name)||q<=0||!new int[]{0,1,2,3,4,5,7,8,10,16}.Any(x=>r==x*Scale)||(r>0?l.Category!="S":l.Category!="O"&&l.Category!="Z")||(income&&(r!=0||l.ConsumerPrice is not null))||(!special&&s!=0)||(i.Profile[0]!='0'&&r!=0)||consumer<p)throw new ArgumentException("Invalid line");
            var g=Round(q*p,Scale);var net=g-d;if(net<0)throw new ArgumentException("Discount exceeds gross");
            var baseAmount=consumer>p?Round(q*consumer,Scale):net;var t=Round((baseAmount+s)*r,100*Scale);var payable=net+s+t;
            gross+=g;discount+=d;tax+=t;total+=payable;
            lines.Add(Agg("InvoiceLine",B("ID",(++lineId).ToString(CultureInfo.InvariantCulture)),B("InvoicedQuantity",F(q),new XAttribute("unitCode","PCE")),Money("LineExtensionAmount",net),
                income?null:Agg("TaxTotal",Money("TaxAmount",t),Money("RoundingAmount",payable),special?Subtotal(net,s,"S","OTH",null,true):null,Subtotal(net,t,l.Category,"VAT",r,special)),
                Agg("Item",B("Name",l.Name)),Agg("Price",Money("PriceAmount",p),Allowance(d,"DISCOUNT")),l.ConsumerPrice is null?null:Agg("ItemPriceExtension",Money("Amount",consumer))));
        }
        var reference=i.ReturnReference;var buyer=i.Buyer;string kind="388";XElement? billing=null,payment=null;
        if(reference is not null)
        {
            if(buyer is not null||!Valid(reference.Id)||!Valid(reference.Reason)||!Guid.TryParseExact(reference.Uuid,"D",out _)||(reference.Id==i.Id&&string.Equals(reference.Uuid,i.Uuid,StringComparison.OrdinalIgnoreCase))||D(reference.OriginalTotal)<total)throw new ArgumentException("Invalid return");
            kind="381";billing=Agg("BillingReference",Agg("InvoiceDocumentReference",B("ID",reference.Id),B("UUID",reference.Uuid),B("DocumentDescription",F(D(reference.OriginalTotal)))));
            payment=Agg("PaymentMeans",B("PaymentMeansCode","10",new XAttribute("listID","UN/ECE 4461")),B("InstructionNote",reference.Reason));
        }
        else if((i.Profile[1]=='2'||i.Currency!="JOD"||total>10000*Scale||i.Profile[0]=='2')&&!Valid(buyer?.Name))throw new ArgumentException("Buyer required");
        if(buyer is not null&&(!Valid(buyer.Name)||(buyer.Id is not null&&(!Digits(buyer.Id)||buyer.IdScheme is not ("TN" or "NIN" or "PN")))))throw new ArgumentException("Invalid buyer");
        if(reference is null&&i.Profile[0]=='2'&&(buyer?.IdScheme!="TN"||!Digits(buyer.Id)))throw new ArgumentException("Development buyer tax ID required");
        var root=new XElement(I+"Invoice",new XAttribute(XNamespace.Xmlns+"cac",A.NamespaceName),new XAttribute(XNamespace.Xmlns+"cbc",C.NamespaceName),new XAttribute(XNamespace.Xmlns+"ext","urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2"),
            B("ID",i.Id),B("UUID",i.Uuid),B("IssueDate",i.IssueDate),B("InvoiceTypeCode",kind,new XAttribute("name",i.Profile)),i.Note is null?null:B("Note",i.Note),B("DocumentCurrencyCode",i.Currency),B("TaxCurrencyCode",i.Currency),billing,
            Agg("AdditionalDocumentReference",B("ID","ICV"),B("UUID",i.Counter.ToString(CultureInfo.InvariantCulture))),
            Agg("AccountingSupplierParty",Agg("Party",Address(),Vat(i.Seller.TaxId),Legal(i.Seller.Name))),
            Agg("AccountingCustomerParty",Agg("Party",buyer?.Id is null?null:Agg("PartyIdentification",B("ID",buyer.Id,new XAttribute("schemeID",buyer.IdScheme!))),Address(),Vat(buyer?.IdScheme=="TN"?buyer.Id:null),Legal(buyer?.Name))),
            Agg("SellerSupplierParty",Agg("Party",Agg("PartyIdentification",B("ID",i.Seller.IncomeSource)))),payment,Allowance(discount,"discount"),income?null:Agg("TaxTotal",Money("TaxAmount",tax)),
            Agg("LegalMonetaryTotal",Money("TaxExclusiveAmount",gross),Money("TaxInclusiveAmount",total),Money("AllowanceTotalAmount",discount),Money("PayableAmount",total)),lines);
        var xml="<?xml version=\"1.0\" encoding=\"UTF-8\"?>"+root.ToString(SaveOptions.DisableFormatting);
        if(Encoding.UTF8.GetByteCount(xml)>2*1024*1024)throw new ArgumentException("Invoice exceeds local XML size limit");
        return xml;
    }
}
