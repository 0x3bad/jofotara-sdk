// Package jofotara implements an independent JoFotara invoice builder.
package jofotara

import (
 "bytes"
 "encoding/xml"
 "errors"
 "fmt"
 "math/big"
 "regexp"
 "strconv"
 "strings"
 "time"
 "unicode/utf8"
)
var profiles=regexp.MustCompile("^[0-5][12][123]$")
var uuidRE=regexp.MustCompile("(?i)^[a-f0-9]{8}(-[a-f0-9]{4}){3}-[a-f0-9]{12}$")
var decimalRE=regexp.MustCompile("^[0-9]{1,15}([.][0-9]{1,9})?$")
var digitRE=regexp.MustCompile("^[0-9]+$")
var scale=big.NewInt(1000000000)
var maxAmount=new(big.Int).Exp(big.NewInt(10),big.NewInt(33),nil)
var currencies=" JOD USD EUR SAR AED OMR GBP QAR KWD BHD AUD CAD JPY CHF TRY SYP EGP SEK "
type Seller struct {Name string `json:"name"`; TaxID string `json:"taxId"`; IncomeSource string `json:"incomeSource"`}
type Buyer struct {Name string `json:"name"`; ID string `json:"id,omitempty"`; IDScheme string `json:"idScheme,omitempty"`}
type ReturnReference struct {ID string `json:"id"`; UUID string `json:"uuid"`; OriginalTotal string `json:"originalTotal"`; Reason string `json:"reason"`}
type Line struct {
 Name string `json:"name"`; Quantity string `json:"quantity"`; UnitPrice string `json:"unitPrice"`; Rate string `json:"rate,omitempty"`; Category string `json:"category,omitempty"`; Discount string `json:"discount,omitempty"`; SpecialTax string `json:"specialTax,omitempty"`; ConsumerPrice string `json:"consumerPrice,omitempty"`
}
type Invoice struct {
 ID string `json:"id"`; UUID string `json:"uuid"`; IssueDate string `json:"issueDate"`; Counter int64 `json:"counter"`; Profile string `json:"profile"`; Currency string `json:"currency,omitempty"`; Seller Seller `json:"seller"`; Buyer *Buyer `json:"buyer,omitempty"`; ReturnReference *ReturnReference `json:"returnReference,omitempty"`; Note string `json:"note,omitempty"`; Lines []Line `json:"lines"`
}
func dec(s string)(*big.Int,error){if !decimalRE.MatchString(s){return nil,errors.New("invalid decimal string")}; p:=strings.Split(s,"."); f:="";if len(p)>1{f=p[1]}; n,ok:=new(big.Int).SetString(p[0]+f+strings.Repeat("0",9-len(f)),10);if !ok{return nil,errors.New("invalid decimal")};return n,nil}
func defaultTo(s,d string)string{if s==""{return d};return s}
func add(a,b *big.Int)*big.Int{return new(big.Int).Add(a,b)}
func sub(a,b *big.Int)*big.Int{return new(big.Int).Sub(a,b)}
func mul(a,b *big.Int)*big.Int{return new(big.Int).Mul(a,b)}
func round(a,b *big.Int)*big.Int{return new(big.Int).Quo(add(a,new(big.Int).Quo(b,big.NewInt(2))),b)}
func num(n *big.Int)string{q,r:=new(big.Int),new(big.Int);q.QuoRem(n,scale,r);return fmt.Sprintf("%s.%09d",q.String(),r.Int64())}
func validText(s string)bool{if strings.TrimSpace(s)==""||len(s)>4096||!utf8.ValidString(s){return false};for _,r:=range s{if r<32&&r!=9&&r!=10&&r!=13||r==0xfffe||r==0xffff{return false}};return true}
func escape(s string)string{var b bytes.Buffer;_ = xml.EscapeText(&b,[]byte(s));return b.String()}
func tag(n,v,attrs string)string{return "<"+n+attrs+">"+v+"</"+n+">"}
func b(n,v string)string{return tag("cbc:"+n,escape(v),"")}
func a(n,v string)string{return tag("cac:"+n,v,"")}
func money(n string,v *big.Int)string{return tag("cbc:"+n,num(v),` currencyID="JO"`)}
func allowance(v *big.Int,reason string)string{return a("AllowanceCharge",b("ChargeIndicator","false")+b("AllowanceChargeReason",reason)+money("Amount",v))}
func address()string{return a("PostalAddress",a("Country",b("IdentificationCode","JO")))}
func vat(id string)string{p:="";if id!=""{p=b("CompanyID",id)};return a("PartyTaxScheme",p+a("TaxScheme",b("ID","VAT")))}
func legal(n string)string{p:="";if n!=""{p=b("RegistrationName",n)};return a("PartyLegalEntity",p)}
func subtotal(net,tax *big.Int,category,scheme string,rate *big.Int,taxable bool)string{p:="";if taxable{p=money("TaxableAmount",net)};pct:="";if rate!=nil{pct=b("Percent",num(rate))};return a("TaxSubtotal",p+money("TaxAmount",tax)+a("TaxCategory",tag("cbc:ID",escape(category),` schemeAgencyID="6" schemeID="UN/ECE 5305"`)+pct+a("TaxScheme",tag("cbc:ID",escape(scheme),` schemeAgencyID="6" schemeID="UN/ECE 5153"`))))}
func BuildInvoice(i Invoice)(string,error){
 currency:=defaultTo(i.Currency,"JOD")
 if !profiles.MatchString(i.Profile)||len(currency)!=3||!strings.Contains(currencies," "+currency+" ")||!validText(i.ID)||!uuidRE.MatchString(i.UUID)||i.Counter<1||len(i.Lines)==0||len(i.Lines)>1000||!validText(i.Seller.Name)||!digitRE.MatchString(i.Seller.TaxID)||!digitRE.MatchString(i.Seller.IncomeSource){return "",errors.New("invalid invoice")}
 if t,e:=time.Parse("2006-01-02",i.IssueDate);e!=nil||t.Format("2006-01-02")!=i.IssueDate{return "",errors.New("invalid date")}
 income,special:=i.Profile[2]=='1',i.Profile[2]=='3'
 gross,discount,tax,total:=new(big.Int),new(big.Int),new(big.Int),new(big.Int);var lines strings.Builder
 for idx,l:=range i.Lines{
  if !validText(l.Name){return "",errors.New("invalid line name")}
  vals:=[]string{l.Quantity,l.UnitPrice,defaultTo(l.Discount,"0"),defaultTo(l.SpecialTax,"0"),defaultTo(l.Rate,"0"),defaultTo(l.ConsumerPrice,l.UnitPrice)}
  n:=make([]*big.Int,6);for j,v:=range vals{var e error;n[j],e=dec(v);if e!=nil{return "",e}}
  q,p,d,s,r,c:=n[0],n[1],n[2],n[3],n[4],n[5];cat:=defaultTo(l.Category,"O")
  allowed:=false;for _,x:=range []int64{0,1,2,3,4,5,7,8,10,16}{if r.Cmp(mul(big.NewInt(x),scale))==0{allowed=true}}
  if q.Sign()<=0||!allowed||(r.Sign()>0&&cat!="S")||(r.Sign()==0&&cat!="O"&&cat!="Z")||(income&&(r.Sign()!=0||l.ConsumerPrice!=""))||(!special&&s.Sign()!=0)||(i.Profile[0]!='0'&&r.Sign()!=0)||c.Cmp(p)<0{return "",errors.New("invalid line tax")}
  g:=round(mul(q,p),scale);net:=sub(g,d);if net.Sign()<0{return "",errors.New("discount exceeds gross")}
  base:=net;if c.Cmp(p)>0{base=round(mul(q,c),scale)}
  t:=round(mul(add(base,s),r),mul(big.NewInt(100),scale));pay:=add(add(net,s),t)
  gross=add(gross,g);discount=add(discount,d);tax=add(tax,t);total=add(total,pay)
  if gross.Cmp(maxAmount)>=0||total.Cmp(maxAmount)>=0||tax.Cmp(maxAmount)>=0||discount.Cmp(maxAmount)>=0{return "",errors.New("Amount outside local profile bounds")}
  tc:="";if !income{specialSubtotal:="";if special{specialSubtotal=subtotal(net,s,"S","OTH",nil,true)};tc=a("TaxTotal",money("TaxAmount",t)+money("RoundingAmount",pay)+specialSubtotal+subtotal(net,t,cat,"VAT",r,special))}
  cp:="";if l.ConsumerPrice!=""{cp=a("ItemPriceExtension",money("Amount",c))}
  lines.WriteString(a("InvoiceLine",b("ID",strconv.Itoa(idx+1))+tag("cbc:InvoicedQuantity",num(q),` unitCode="PCE"`)+money("LineExtensionAmount",net)+tc+a("Item",b("Name",l.Name))+a("Price",money("PriceAmount",p)+allowance(d,"DISCOUNT"))+cp))
 }
 ref:=i.ReturnReference; buyer:=i.Buyer;kind:="388";billing,payment:="",""
 if ref!=nil{
  orig,e:=dec(ref.OriginalTotal);if e!=nil||!validText(ref.ID)||!uuidRE.MatchString(ref.UUID)||!validText(ref.Reason)||buyer!=nil||(ref.ID==i.ID&&strings.EqualFold(ref.UUID,i.UUID))||orig.Cmp(total)<0{return "",errors.New("invalid return")}
  kind="381";billing=a("BillingReference",a("InvoiceDocumentReference",b("ID",ref.ID)+b("UUID",ref.UUID)+b("DocumentDescription",num(orig))));payment=a("PaymentMeans",tag("cbc:PaymentMeansCode","10",` listID="UN/ECE 4461"`)+b("InstructionNote",ref.Reason))
 }else if (i.Profile[1]=='2'||currency!="JOD"||total.Cmp(mul(big.NewInt(10000),scale))>0||i.Profile[0]=='2')&&(buyer==nil||!validText(buyer.Name)){return "",errors.New("buyer required")}
 buyerID,buyerTax,buyerName:="","",""
 if buyer!=nil{if !validText(buyer.Name){return "",errors.New("invalid buyer")};buyerName=buyer.Name;if buyer.ID!=""{if !digitRE.MatchString(buyer.ID)||(buyer.IDScheme!="TN"&&buyer.IDScheme!="PN"&&buyer.IDScheme!="NIN"){return "",errors.New("invalid buyer ID")};buyerID=a("PartyIdentification",tag("cbc:ID",escape(buyer.ID),` schemeID="`+buyer.IDScheme+`"`));if buyer.IDScheme=="TN"{buyerTax=buyer.ID}}}
 if ref==nil&&i.Profile[0]=='2'&&buyerTax==""{return "",errors.New("development buyer tax ID required")}
 note:="";if i.Note!=""{if !validText(i.Note){return "",errors.New("invalid note")};note=b("Note",i.Note)}
 headerTax:="";if !income{headerTax=a("TaxTotal",money("TaxAmount",tax))}
 doc:=`<?xml version="1.0" encoding="UTF-8"?><Invoice xmlns="urn:oasis:names:specification:ubl:schema:xsd:Invoice-2" xmlns:cac="urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2" xmlns:cbc="urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2" xmlns:ext="urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2">`+
 b("ID",i.ID)+b("UUID",i.UUID)+b("IssueDate",i.IssueDate)+tag("cbc:InvoiceTypeCode",kind,` name="`+i.Profile+`"`)+note+b("DocumentCurrencyCode",currency)+b("TaxCurrencyCode",currency)+billing+a("AdditionalDocumentReference",b("ID","ICV")+b("UUID",strconv.FormatInt(i.Counter,10)))+
 a("AccountingSupplierParty",a("Party",address()+vat(i.Seller.TaxID)+legal(i.Seller.Name)))+a("AccountingCustomerParty",a("Party",buyerID+address()+vat(buyerTax)+legal(buyerName)))+a("SellerSupplierParty",a("Party",a("PartyIdentification",b("ID",i.Seller.IncomeSource))))+payment+allowance(discount,"discount")+headerTax+a("LegalMonetaryTotal",money("TaxExclusiveAmount",gross)+money("TaxInclusiveAmount",total)+money("AllowanceTotalAmount",discount)+money("PayableAmount",total))+lines.String()+"</Invoice>"
 if len(doc)>2*1024*1024{return "",errors.New("Invoice exceeds local XML size limit")};return doc,nil
}
