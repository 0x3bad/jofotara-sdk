"""Subset validator, not XSD or government acceptance.
Rules are mapped to ISTD technical guide v1.5 in docs/SPEC.md.
"""
from dataclasses import dataclass, asdict
from decimal import Decimal, localcontext, ROUND_HALF_UP
from datetime import date
import re
from defusedxml import ElementTree as ET
from defusedxml.common import DefusedXmlException

NS = {"i":"urn:oasis:names:specification:ubl:schema:xsd:Invoice-2",
      "cbc":"urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2",
      "cac":"urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2"}
ROOT = "{" + NS["i"] + "}Invoice"
MAX_BYTES = 2 * 1024 * 1024
MAX_LINES = 1000
CURRENCIES = frozenset("JOD USD EUR SAR AED OMR GBP QAR KWD BHD AUD CAD JPY CHF TRY SYP EGP SEK".split())
PROFILES = frozenset(f"{s}{p}{t}" for s in range(6) for p in (1,2) for t in (1,2,3))
Q = Decimal("0.000000001")
TOLERANCE = Decimal(0)  # strict local arithmetic, not asserted as government rounding policy
RATES = {Decimal(x) for x in ("0","1","2","3","4","5","7","8","10","16")}
UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)
NUMBER = re.compile(r"[0-9]{1,24}(?:\.[0-9]{1,9})?")
CAPTIONS = {
 "XML_UNSAFE": ("Unsafe or oversized XML.", "ملف XML غير آمن أو يتجاوز الحجم المسموح."),
 "XML_INVALID": ("Invalid XML syntax.", "بنية XML غير صحيحة."),
 "ROOT": ("Expected UBL Invoice root.", "يجب أن يكون العنصر الرئيسي Invoice وفق UBL."),
 "REQUIRED": ("Missing or repeated required field.", "حقل إلزامي مفقود أو مكرر."),
 "VALUE": ("Field value is invalid.", "قيمة الحقل غير صحيحة."),
 "PROFILE": ("Invoice type or currency is not supported.", "نوع الفاتورة أو العملة غير مدعوم."),
 "CURRENCY": ("Expected JO on monetary attributes.", "معرف العملة للمبلغ يجب أن يكون JO وفق أمثلة الدليل."),
 "BUYER": ("Buyer name required for receivables or cash above JOD 10,000.", "اسم المشتري مطلوب للذمم أو فاتورة نقدية تتجاوز عشرة آلاف دينار."),
 "LINES": ("Expected 1–1000 lines with unique IDs.", "يلزم من 1 إلى 1000 سطر بمعرفات غير مكررة."),
 "TAX": ("Tax category, scheme or rate does not match profile.", "تصنيف أو نظام أو نسبة الضريبة غير متوافق مع نوع الفاتورة."),
 "TOTAL": ("Amount differs from the exact calculated total.", "المبلغ لا يطابق الإجمالي المحسوب بدقة."),
 "RETURN": ("Invalid return reference or amount.", "مرجع الإرجاع أو مبلغ الإرجاع غير صحيح."),
}
@dataclass(frozen=True)
class Issue:
    code: str
    path: str
    message_en: str
    message_ar: str
    def to_dict(self): return asdict(self)

@dataclass(frozen=True)
class ValidationResult:
    issues: tuple[Issue, ...]
    totals: dict[str, str]
    identity: tuple[str, str] | None = None
    @property
    def valid(self): return not self.issues
    def to_dict(self):
        return {"valid": self.valid, "scope": "ISTD-1.5-profile-subset", "official": False,
                "issues": [x.to_dict() for x in self.issues], "totals": self.totals}

def quant(x):
    return x.quantize(Q, rounding=ROUND_HALF_UP)

def validate(xml: str | bytes) -> ValidationResult:
    issues: list[Issue] = []
    def err(code, path):
        en, ar = CAPTIONS[code]
        issues.append(Issue(code, path, en, ar))
    def fail(code, path="/"):
        err(code, path)
        return ValidationResult(tuple(issues), {})
    try:
        data = xml.encode("utf-8") if isinstance(xml, str) else xml
        data.decode("utf-8")
    except (UnicodeError, AttributeError, TypeError):
        return fail("XML_UNSAFE")
    if len(data) > MAX_BYTES or b"\0" in data or re.search(br"<!\s*(DOCTYPE|ENTITY)", data, re.I):
        return fail("XML_UNSAFE")
    if re.search(br"<\?xml[^>]*encoding\s*=\s*['\"](?!utf-8['\"])", data, re.I):
        return fail("XML_UNSAFE")
    try: root = ET.fromstring(data,forbid_dtd=True,forbid_entities=True,forbid_external=True)
    except DefusedXmlException: return fail("XML_UNSAFE")
    except (ET.ParseError, ValueError): return fail("XML_INVALID")
    if root.tag != ROOT: return fail("ROOT")
    # Bound tree complexity even when byte length is within the limit.
    stack=[(root,1)]; count=0
    while stack:
        node,depth=stack.pop(); count+=1
        if depth>64 or count>100000: return fail("XML_UNSAFE")
        stack.extend((child,depth+1) for child in node)

    def find(node, path, label, required=True):
        # Reject ambiguous parent containers, not merely duplicate leaf fields.
        for part in path.split("/"):
            nodes = [] if node is None else node.findall(part, NS)
            if len(nodes) != 1:
                if required or len(nodes)>1: err("REQUIRED", label)
                return None
            node=nodes[0]
        return node
    def text(node, path, label, required=True):
        e = find(node, path, label, required)
        value = (e.text or "").strip() if e is not None else ""
        if e is not None and (len(e) or (not value and required)): err("VALUE", label)
        return value
    def number(node, path, label, monetary=True, required=True):
        e = find(node, path, label, required)
        if e is None: return Decimal(0)
        s = (e.text or "").strip()
        if monetary and e.get("currencyID") != "JO": err("CURRENCY", label)
        if len(e) or not NUMBER.fullmatch(s): err("VALUE", label); return Decimal(0)
        return Decimal(s)
    def exact(actual, expected, path):
        if abs(actual - expected) > TOLERANCE: err("TOTAL", path)
    def digits(value, label):
        if not re.fullmatch(r"[0-9]+", value): err("VALUE", label)

    with localcontext() as ctx:
        ctx.prec = 90
        id_ = text(root,"cbc:ID","ID")
        uuid = text(root,"cbc:UUID","UUID")
        if not UUID.fullmatch(uuid): err("VALUE","UUID")
        issued = text(root,"cbc:IssueDate","IssueDate")
        try:
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", issued): raise ValueError()
            date.fromisoformat(issued)
        except ValueError: err("VALUE","IssueDate")
        code = find(root,"cbc:InvoiceTypeCode","InvoiceTypeCode")
        profile = code.get("name","") if code is not None else ""
        kind = (code.text or "").strip() if code is not None else ""
        if profile not in PROFILES or kind not in {"388","381"}: err("PROFILE","InvoiceTypeCode")
        currency=text(root,"cbc:DocumentCurrencyCode","DocumentCurrencyCode")
        if currency not in CURRENCIES: err("PROFILE","DocumentCurrencyCode")
        if text(root,"cbc:TaxCurrencyCode","TaxCurrencyCode") != currency: err("PROFILE","TaxCurrencyCode")
        nonlocal_scope=bool(profile) and profile[0]!="0"
        development=bool(profile) and profile[0]=="2"
        income = profile.endswith("1")
        special = profile.endswith("3")
        receivable = len(profile)==3 and profile[1]=="2"
        icv = [r for r in root.findall("cac:AdditionalDocumentReference",NS) if r.findtext("cbc:ID", namespaces=NS)=="ICV"]
        if len(icv)!=1: err("REQUIRED","ICV")
        else:
            counter = text(icv[0],"cbc:UUID","ICV/UUID")
            if not re.fullmatch(r"[0-9]{1,18}",counter) or int(counter)<1: err("VALUE","ICV/UUID")
        seller = find(root,"cac:AccountingSupplierParty/cac:Party","Seller")
        text(seller,"cac:PartyLegalEntity/cbc:RegistrationName","Seller/Name")
        digits(text(seller,"cac:PartyTaxScheme/cbc:CompanyID","Seller/TaxID"),"Seller/TaxID")
        digits(text(root,"cac:SellerSupplierParty/cac:Party/cac:PartyIdentification/cbc:ID","Seller/IncomeSource"),"Seller/IncomeSource")
        buyer = find(root,"cac:AccountingCustomerParty/cac:Party","Buyer")
        buyer_name = text(buyer,"cac:PartyLegalEntity/cbc:RegistrationName","Buyer/Name",False)
        buyer_id = find(buyer,"cac:PartyIdentification/cbc:ID","Buyer/ID",False)
        if buyer_id is not None:
            digits((buyer_id.text or "").strip(),"Buyer/ID")
            if buyer_id.get("schemeID") not in {"TN","NIN","PN"}: err("VALUE","Buyer/ID")
        lines = root.findall("cac:InvoiceLine",NS)
        if not 1<=len(lines)<=MAX_LINES: err("LINES","InvoiceLine")
        if len(lines)>MAX_LINES: return ValidationResult(tuple(issues), {})
        ids = set()
        totals = {x:Decimal(0) for x in ("gross","discount","net","specialTax","tax","total")}
        for index,line in enumerate(lines,1):
            path=f"InvoiceLine[{index}]"
            line_id=text(line,"cbc:ID",path+"/ID")
            if line_id in ids: err("LINES",path+"/ID")
            ids.add(line_id)
            qty=number(line,"cbc:InvoicedQuantity",path+"/Quantity",False)
            if qty<=0: err("VALUE",path+"/Quantity")
            price=number(line,"cac:Price/cbc:PriceAmount",path+"/Price")
            discount=number(line,"cac:Price/cac:AllowanceCharge/cbc:Amount",path+"/Discount")
            if text(line,"cac:Price/cac:AllowanceCharge/cbc:ChargeIndicator",path+"/DiscountIndicator")!="false": err("VALUE",path+"/DiscountIndicator")
            gross=quant(qty*price)
            net=gross-discount
            if net<0: err("VALUE",path+"/Discount")
            net=max(net,Decimal(0))
            exact(number(line,"cbc:LineExtensionAmount",path+"/Net"),net,path+"/Net")
            text(line,"cac:Item/cbc:Name",path+"/Name")
            consumer_el=find(line,"cac:ItemPriceExtension/cbc:Amount",path+"/ConsumerPrice",False)
            consumer=number(line,"cac:ItemPriceExtension/cbc:Amount",path+"/ConsumerPrice") if consumer_el is not None else price
            if consumer<price or (income and consumer_el is not None): err("VALUE",path+"/ConsumerPrice")
            base=quant(qty*consumer) if consumer>price else net
            tax=Decimal(0); st=Decimal(0)
            tax_el=find(line,"cac:TaxTotal",path+"/TaxTotal",not income)
            if income:
                if tax_el is not None: err("TAX",path+"/TaxTotal")
            else:
                subs=[] if tax_el is None else tax_el.findall("cac:TaxSubtotal",NS)
                by_scheme={}
                for sub in subs:
                    scheme=text(sub,"cac:TaxCategory/cac:TaxScheme/cbc:ID",path+"/Scheme")
                    if scheme in by_scheme: err("TAX",path+"/Scheme")
                    by_scheme[scheme]=sub
                if set(by_scheme)!=({"VAT","OTH"} if special else {"VAT"}): err("TAX",path+"/Scheme")
                if special:
                    st_sub=by_scheme.get("OTH")
                    st=number(st_sub,"cbc:TaxAmount",path+"/SpecialTax")
                    if text(st_sub,"cac:TaxCategory/cbc:ID",path+"/SpecialCategory")!="S": err("TAX",path+"/SpecialCategory")
                    exact(number(st_sub,"cbc:TaxableAmount",path+"/SpecialBase"),net,path+"/SpecialBase")
                vat=by_scheme.get("VAT")
                rate=number(vat,"cac:TaxCategory/cbc:Percent",path+"/Rate",False)
                cat=text(vat,"cac:TaxCategory/cbc:ID",path+"/Category")
                if (nonlocal_scope and rate!=0) or rate not in RATES or (rate>0 and cat!="S") or (rate==0 and cat not in {"Z","O"}): err("TAX",path+"/Category")
                tax=quant((base+st)*rate/100)
                if special: exact(number(vat,"cbc:TaxableAmount",path+"/VATBase"),net,path+"/VATBase")
                exact(number(vat,"cbc:TaxAmount",path+"/VAT"),tax,path+"/VAT")
                exact(number(tax_el,"cbc:TaxAmount",path+"/TaxAmount"),tax,path+"/TaxAmount")
                exact(number(tax_el,"cbc:RoundingAmount",path+"/Total"),net+st+tax,path+"/Total")
            for k,v in zip(totals,(gross,discount,net,st,tax,net+st+tax)): totals[k]+=v
        mt=find(root,"cac:LegalMonetaryTotal","LegalMonetaryTotal")
        for tag,key in (("TaxExclusiveAmount","gross"),("AllowanceTotalAmount","discount"),("TaxInclusiveAmount","total"),("PayableAmount","total")):
            exact(number(mt,"cbc:"+tag,tag),totals[key],tag)
        exact(number(root,"cac:AllowanceCharge/cbc:Amount","AllowanceCharge"),totals["discount"],"AllowanceCharge")
        if text(root,"cac:AllowanceCharge/cbc:ChargeIndicator","AllowanceIndicator")!="false": err("VALUE","AllowanceIndicator")
        tax_header=find(root,"cac:TaxTotal","TaxTotal",not income)
        if income:
            if tax_header is not None: err("TAX","TaxTotal")
        else: exact(number(tax_header,"cbc:TaxAmount","TaxTotal/TaxAmount"),totals["tax"],"TaxTotal/TaxAmount")
        if kind=="381":
            if buyer_name or buyer_id is not None: err("RETURN","Buyer")
            ref=find(root,"cac:BillingReference/cac:InvoiceDocumentReference","BillingReference")
            old=text(ref,"cbc:ID","BillingReference/ID")
            old_uuid=text(ref,"cbc:UUID","BillingReference/UUID")
            orig=number(ref,"cbc:DocumentDescription","BillingReference/OriginalTotal",False)
            if not UUID.fullmatch(old_uuid) or (old==id_ and old_uuid.lower()==uuid.lower()) or totals["total"]>orig: err("RETURN","BillingReference")
            text(root,"cac:PaymentMeans/cbc:InstructionNote","ReturnReason")
            if text(root,"cac:PaymentMeans/cbc:PaymentMeansCode","PaymentMeansCode")!="10": err("RETURN","PaymentMeansCode")
        elif kind=="388":
            if root.find("cac:BillingReference",NS) is not None: err("RETURN","BillingReference")
            if (receivable or currency!="JOD" or totals["total"]>Decimal(10000) or development) and not buyer_name: err("BUYER","Buyer/Name")
            if development and (buyer_id is None or buyer_id.get("schemeID")!="TN"): err("VALUE","Buyer/DevelopmentTaxID")
        return ValidationResult(tuple(issues),{k:format(v,".9f") for k,v in totals.items()},(id_,uuid.lower()) if id_ and UUID.fullmatch(uuid) else None)
