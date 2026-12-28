const scale=1000000000n;
export const CURRENCIES=Object.freeze("JOD USD EUR SAR AED OMR GBP QAR KWD BHD AUD CAD JPY CHF TRY SYP EGP SEK".split(" "));
export const PROFILES=Object.freeze(Array.from({length:6},(_,s)=>[1,2].flatMap(p=>[1,2,3].map(t=>String(s)+p+t))).flat());
const rates=["0","1","2","3","4","5","7","8","10","16"].map(d);
const validUuid=s=>typeof s==="string" && /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i.test(s);
function d(v){if(typeof v!=="string"||!/^[0-9]{1,15}(?:\.[0-9]{1,9})?$/.test(v))throw Error("Expected decimal string");const [a,b=""]=v.split(".");return BigInt(a)*scale+BigInt(b.padEnd(9,"0"))}
function f(v){if(v<0n||v>=10n**33n)throw Error("Amount outside local profile bounds");return (v/scale)+"."+(v%scale).toString().padStart(9,"0")}
function round(a,b){return (a+b/2n)/b}
function txt(s){if(typeof s!=="string"||Buffer.byteLength(s)>4096||!s.trim()||/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/u.test(s)||/[\ud800-\udfff]/u.test(s))throw Error("Invalid text");return s.replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&apos;")}
function digits(v){if(typeof v!=="string"||!/^\d+$/.test(v))throw Error("Expected digits");return v}
function tag(name,body,attrs=""){return "<"+name+attrs+">"+body+"</"+name+">"}
const b=(n,v,attrs="")=>tag("cbc:"+n,txt(v),attrs), a=(n,body)=>tag("cac:"+n,body), money=(n,v)=>b(n,f(v),' currencyID="JO"');
const allowance=(v,reason)=>a("AllowanceCharge",b("ChargeIndicator","false")+b("AllowanceChargeReason",reason)+money("Amount",v));
const address=()=>a("PostalAddress",a("Country",b("IdentificationCode","JO")));
const vat=id=>a("PartyTaxScheme",(id?b("CompanyID",digits(id)):"")+a("TaxScheme",b("ID","VAT")));
const legal=name=>a("PartyLegalEntity",name?b("RegistrationName",name):"");
const subtotal=(net,amount,category,scheme,rate,taxable)=>a("TaxSubtotal",(taxable?money("TaxableAmount",net):"")+money("TaxAmount",amount)+a("TaxCategory",b("ID",category,' schemeAgencyID="6" schemeID="UN/ECE 5305"')+(rate===null?"":b("Percent",f(rate)))+a("TaxScheme",b("ID",scheme,' schemeAgencyID="6" schemeID="UN/ECE 5153"'))));
export function buildInvoice(i){
 if(!i||typeof i!=="object"||!PROFILES.includes(i.profile)||!CURRENCIES.includes(i.currency??"JOD"))throw Error("Unsupported profile/currency");
 if(typeof i.issueDate!=="string"||!i.seller||typeof i.seller.name!=="string"||!i.seller.name.trim()||!validUuid(i.uuid)||!/^\d{4}-\d{2}-\d{2}$/.test(i.issueDate)||!Number.isFinite(Date.parse(i.issueDate))||new Date(i.issueDate).toISOString().slice(0,10)!==i.issueDate||!Number.isSafeInteger(i.counter)||i.counter<1||!Array.isArray(i.lines)||!i.lines.length||i.lines.length>1000)throw Error("Invalid invoice");
 const income=i.profile.endsWith("1"),special=i.profile.endsWith("3"),currency=i.currency??"JOD",ref=i.returnReference;
 let gross=0n,discount=0n,tax=0n,total=0n;
 const rows=i.lines.map((l,index)=>{
   const qty=d(l.quantity),price=d(l.unitPrice),disc=d(l.discount??"0"),st=d(l.specialTax??"0"),rate=d(l.rate??"0"),cat=l.category??"O",consumer=d(l.consumerPrice??l.unitPrice);
   if(qty<=0n||!rates.includes(rate)||(rate>0n?cat!=="S":!["O","Z"].includes(cat))||(income&&(rate!==0n||l.consumerPrice!==undefined))||(!special&&st!==0n)||(i.profile[0]!=="0"&&rate!==0n)||consumer<price)throw Error("Invalid line tax or quantity");
   const g=round(qty*price,scale);if(disc>g)throw Error("Discount exceeds gross");
   const n=g-disc,base=consumer>price?round(qty*consumer,scale):n,t=round((base+st)*rate,100n*scale),pay=n+st+t;gross+=g;discount+=disc;tax+=t;total+=pay;
   return a("InvoiceLine",b("ID",String(index+1))+b("InvoicedQuantity",f(qty),' unitCode="PCE"')+money("LineExtensionAmount",n)+(income?"":a("TaxTotal",money("TaxAmount",t)+money("RoundingAmount",pay)+(special?subtotal(n,st,"S","OTH",null,true):"")+subtotal(n,t,cat,"VAT",rate,special)))+a("Item",b("Name",l.name))+a("Price",money("PriceAmount",price)+allowance(disc,"DISCOUNT"))+(l.consumerPrice===undefined?"":a("ItemPriceExtension",money("Amount",consumer))));
 }).join("");
 const buyer=i.buyer;
 if(ref){
   if(!validUuid(ref.uuid)|| (ref.id===i.id&&ref.uuid.toLowerCase()===i.uuid.toLowerCase())||d(ref.originalTotal)<total||buyer)throw Error("Invalid return reference");
 }else if((i.profile[1]==="2"||currency!=="JOD"||total>10000n*scale||i.profile[0]==="2")&&!buyer?.name)throw Error("Buyer required");
 if(!ref&&i.profile[0]==="2"&&(buyer?.idScheme!=="TN"||!buyer.id))throw Error("Buyer tax ID required");
 if(buyer?.id&&!["TN","PN","NIN"].includes(buyer.idScheme))throw Error("Invalid buyer id scheme");
 const xml='<?xml version="1.0" encoding="UTF-8"?>\n<Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2" xmlns:ext="urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2">'+
 b("ID",i.id)+b("UUID",i.uuid)+b("IssueDate",i.issueDate)+b("InvoiceTypeCode",ref?"381":"388",' name="'+i.profile+'"')+(i.note?b("Note",i.note):"")+b("DocumentCurrencyCode",currency)+b("TaxCurrencyCode",currency)+
 (ref?a("BillingReference",a("InvoiceDocumentReference",b("ID",ref.id)+b("UUID",ref.uuid)+b("DocumentDescription",f(d(ref.originalTotal))))):"")+a("AdditionalDocumentReference",b("ID","ICV")+b("UUID",String(i.counter)))+
 a("AccountingSupplierParty",a("Party",address()+vat(digits(i.seller.taxId))+legal(i.seller.name)))+
 a("AccountingCustomerParty",a("Party",(buyer?.id?a("PartyIdentification",b("ID",digits(buyer.id),' schemeID="'+buyer.idScheme+'"')):"")+address()+vat(buyer?.idScheme==="TN"?buyer.id:null)+legal(buyer?.name)))+
 a("SellerSupplierParty",a("Party",a("PartyIdentification",b("ID",digits(i.seller.incomeSource)))))+
 (ref?a("PaymentMeans",b("PaymentMeansCode","10",' listID="UN/ECE 4461"')+b("InstructionNote",ref.reason)):"")+
 allowance(discount,"discount")+(income?"":a("TaxTotal",money("TaxAmount",tax)))+
 a("LegalMonetaryTotal",money("TaxExclusiveAmount",gross)+money("TaxInclusiveAmount",total)+money("AllowanceTotalAmount",discount)+money("PayableAmount",total))+rows+"</Invoice>";
 if(Buffer.byteLength(xml)>2*1024*1024)throw Error("Invoice exceeds local XML size limit");
 return xml;
}
