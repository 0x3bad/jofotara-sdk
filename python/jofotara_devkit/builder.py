"""Build an XML invoice from an explicit, JSON-compatible local profile."""
import xml.etree.ElementTree as ET  # nosemgrep: python.lang.security.use-defused-xml.use-defused-xml
# Serialization only: Element, SubElement, register_namespace and tostring.
# All untrusted XML parsing is performed by the defusedxml validator.
import re
from decimal import Decimal, localcontext
from .validator import NS, NUMBER, MAX_LINES, PROFILES, CURRENCIES, quant, validate

ET.register_namespace("",NS["i"])
for prefix in ("cbc","cac"): ET.register_namespace(prefix,NS[prefix])

def build_invoice(data: dict) -> str:
    if not isinstance(data,dict): raise ValueError("Expected invoice object.")
    lines=data.get("lines")
    if not isinstance(lines,list) or not 1<=len(lines)<=MAX_LINES: raise ValueError("Expected one or more lines.")
    profile=data.get("profile")
    if not isinstance(profile,str) or profile not in PROFILES: raise ValueError("Unsupported invoice profile.")
    currency=data.get("currency","JOD")
    if not isinstance(currency,str) or currency not in CURRENCIES: raise ValueError("Unsupported currency.")
    reference=data.get("returnReference")
    if reference is not None and not isinstance(reference,dict): raise ValueError("Invalid return reference.")
    root=ET.Element("{"+NS["i"]+"}Invoice",{"xmlns:ext":"urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2"})
    def add(parent,prefix,tag,value=None,attrs=None):
        el=ET.SubElement(parent,"{"+NS[prefix]+"}"+tag,attrs or {})
        if value is not None:
            if not isinstance(value,str) or len(value.encode('utf-8'))>4096: raise ValueError("Expected bounded string: "+tag)
            el.text=value
        return el
    def a(p,t): return add(p,"cac",t)
    def b(p,t,v,attrs=None): return add(p,"cbc",t,v,attrs)
    def money(p,t,v): return b(p,t,format(v,".9f"),{"currencyID":"JO"})
    def dec(v):
        if not isinstance(v,str) or not re.fullmatch(r"[0-9]{1,15}(?:\.[0-9]{1,9})?",v): raise ValueError("Use non-negative decimal strings, max 9 fractional places.")
        return Decimal(v)
    def address(p):
        b(a(a(p,"PostalAddress"),"Country"),"IdentificationCode","JO")
    def vat(p,id=None):
        scheme=a(p,"PartyTaxScheme")
        if id is not None: b(scheme,"CompanyID",id)
        b(a(scheme,"TaxScheme"),"ID","VAT")
    def allowance(p,value,reason):
        e=a(p,"AllowanceCharge"); b(e,"ChargeIndicator","false"); b(e,"AllowanceChargeReason",reason); money(e,"Amount",value)
    def subtotal(p,net,amount,cat,scheme,rate=None,taxable=False):
        sub=a(p,"TaxSubtotal")
        if taxable: money(sub,"TaxableAmount",net)
        money(sub,"TaxAmount",amount)
        category=a(sub,"TaxCategory")
        b(category,"ID",cat,{"schemeAgencyID":"6","schemeID":"UN/ECE 5305"})
        if rate is not None: b(category,"Percent",format(rate,"f"))
        b(a(category,"TaxScheme"),"ID",scheme,{"schemeAgencyID":"6","schemeID":"UN/ECE 5153"})
    with localcontext() as ctx:
        ctx.prec=90
        b(root,"ID",data.get("id")); b(root,"UUID",data.get("uuid")); b(root,"IssueDate",data.get("issueDate"))
        b(root,"InvoiceTypeCode","381" if reference is not None else "388",{"name":profile})
        if data.get("note") is not None: b(root,"Note",data["note"])
        b(root,"DocumentCurrencyCode",currency); b(root,"TaxCurrencyCode",currency)
        if reference is not None:
            ref=a(a(root,"BillingReference"),"InvoiceDocumentReference")
            b(ref,"ID",reference.get("id")); b(ref,"UUID",reference.get("uuid")); b(ref,"DocumentDescription",format(dec(reference.get("originalTotal")),".9f"))
        icv=a(root,"AdditionalDocumentReference"); b(icv,"ID","ICV")
        counter=data.get("counter")
        if type(counter) is not int or not 1<=counter<10**18: raise ValueError("Invalid counter.")
        b(icv,"UUID",str(counter))
        seller=data.get("seller")
        if not isinstance(seller,dict): raise ValueError("Expected seller.")
        s=a(a(root,"AccountingSupplierParty"),"Party"); address(s); vat(s,seller.get("taxId"))
        b(a(s,"PartyLegalEntity"),"RegistrationName",seller.get("name"))
        c=a(root,"AccountingCustomerParty"); party=a(c,"Party"); buyer=data.get("buyer")
        if buyer is not None and (reference is not None or not isinstance(buyer,dict)): raise ValueError("Invalid buyer in local profile.")
        if buyer and buyer.get("id") is not None:
            scheme=buyer.get("idScheme")
            if scheme not in ("TN","NIN","PN"): raise ValueError("Invalid buyer ID scheme.")
            b(a(party,"PartyIdentification"),"ID",buyer["id"],{"schemeID":scheme})
        address(party); vat(party,buyer.get("id") if buyer and buyer.get("idScheme")=="TN" else None)
        legal=a(party,"PartyLegalEntity")
        if buyer: b(legal,"RegistrationName",buyer.get("name"))
        b(a(a(a(root,"SellerSupplierParty"),"Party"),"PartyIdentification"),"ID",seller.get("incomeSource"))
        if reference is not None:
            means=a(root,"PaymentMeans"); b(means,"PaymentMeansCode","10",{"listID":"UN/ECE 4461"}); b(means,"InstructionNote",reference.get("reason"))
        income=profile.endswith("1"); special=profile.endswith("3")
        rows=[]
        for line in lines:
            if not isinstance(line,dict): raise ValueError("Invalid line.")
            qty,price,discount,st,rate=(dec(line.get(k,default)) for k,default in (("quantity",None),("unitPrice",None),("discount","0"),("specialTax","0"),("rate","0")))
            if rate>100 or (income and rate) or (not special and st) or (profile[0]!="0" and rate): raise ValueError("Invalid tax for profile.")
            cat=line.get("category","O")
            gross=quant(qty*price); net=gross-discount
            if qty<=0 or net<0: raise ValueError("Invalid quantity or discount.")
            consumer=dec(line["consumerPrice"]) if "consumerPrice" in line else price
            if consumer<price or (income and "consumerPrice" in line): raise ValueError("Invalid consumer price.")
            base=quant(qty*consumer) if consumer>price else net
            tax=quant((base+st)*rate/100); total=net+st+tax
            rows.append((line,qty,price,discount,st,rate,cat,gross,net,tax,total))
        sums=[sum((row[i] for row in rows),Decimal(0)) for i in (7,3,8,4,9,10)]
        gross,discount,net,st,tax,total=sums
        allowance(root,discount,"discount")
        if not income: money(a(root,"TaxTotal"),"TaxAmount",tax)
        m=a(root,"LegalMonetaryTotal")
        for tag,value in (("TaxExclusiveAmount",gross),("TaxInclusiveAmount",total),("AllowanceTotalAmount",discount),("PayableAmount",total)): money(m,tag,value)
        for i,(line,qty,price,discount,st,rate,cat,gross,net,tax,total) in enumerate(rows,1):
            l=a(root,"InvoiceLine"); b(l,"ID",str(i)); b(l,"InvoicedQuantity",format(qty,".9f"),{"unitCode":"PCE"}); money(l,"LineExtensionAmount",net)
            if not income:
                t=a(l,"TaxTotal"); money(t,"TaxAmount",tax); money(t,"RoundingAmount",total)
                if special: subtotal(t,net,st,"S","OTH",taxable=True)
                subtotal(t,net,tax,cat,"VAT",rate,taxable=special)
            b(a(l,"Item"),"Name",line.get("name")); p=a(l,"Price"); money(p,"PriceAmount",price); allowance(p,discount,"DISCOUNT")
            if "consumerPrice" in line: money(a(l,"ItemPriceExtension"),"Amount",dec(line["consumerPrice"]))
        xml=ET.tostring(root,encoding="utf-8",xml_declaration=True).decode("utf-8")
        result=validate(xml)
        if not result.valid: raise ValueError("Invoice fails local profile: "+", ".join(x.code+":"+x.path for x in result.issues[:10]))
        return xml
