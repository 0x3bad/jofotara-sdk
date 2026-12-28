<?php
declare(strict_types=1);
namespace JoFotara;

final class XmlBuilder
{
    public const NS = 'urn:oasis:names:specification:ubl:schema:xsd:Invoice-2';
    public const EXT = 'urn:oasis:names:specification:ubl:schema:xsd:CommonExtensionComponents-2';
    public const CBC = 'urn:oasis:names:specification:ubl:schema:xsd:CommonBasicComponents-2';
    public const CAC = 'urn:oasis:names:specification:ubl:schema:xsd:CommonAggregateComponents-2';

    public function build(Invoice $invoice): string
    {
        $doc = new \DOMDocument('1.0', 'UTF-8');
        $doc->formatOutput = true;
        $root = $doc->createElementNS(self::NS, 'Invoice');
        $doc->appendChild($root);
        $root->setAttributeNS('http://www.w3.org/2000/xmlns/', 'xmlns:cbc', self::CBC);
        $root->setAttributeNS('http://www.w3.org/2000/xmlns/', 'xmlns:cac', self::CAC);
        $root->setAttributeNS('http://www.w3.org/2000/xmlns/', 'xmlns:ext', self::EXT);
        $this->b($root, 'ID', $invoice->id);
        $this->b($root, 'UUID', $invoice->uuid);
        $this->b($root, 'IssueDate', $invoice->issueDate);
        $this->b($root, 'InvoiceTypeCode', $invoice->returnReference ? '381' : '388', ['name' => $invoice->typeCode()]);
        if ($invoice->note !== null) $this->b($root, 'Note', $invoice->note);
        $this->b($root, 'DocumentCurrencyCode', $invoice->currency);
        $this->b($root, 'TaxCurrencyCode', $invoice->currency);
        if ($invoice->returnReference) {
            $ref = $this->a($this->a($root, 'BillingReference'), 'InvoiceDocumentReference');
            $this->b($ref, 'ID', $invoice->returnReference->id);
            $this->b($ref, 'UUID', $invoice->returnReference->uuid);
            $this->b($ref, 'DocumentDescription', $invoice->returnReference->originalTotal);
        }
        $icv = $this->a($root, 'AdditionalDocumentReference');
        $this->b($icv, 'ID', 'ICV');
        $this->b($icv, 'UUID', (string)$invoice->counter);
        $seller = $this->a($this->a($root, 'AccountingSupplierParty'), 'Party');
        $this->address($seller);
        $this->vat($seller, $invoice->seller->taxId);
        $this->b($this->a($seller, 'PartyLegalEntity'), 'RegistrationName', $invoice->seller->name);
        $customer = $this->a($root, 'AccountingCustomerParty');
        $party = $this->a($customer, 'Party');
        $buyer = $invoice->buyer;
        if ($buyer?->id !== null) $this->b($this->a($party, 'PartyIdentification'), 'ID', $buyer->id, ['schemeID' => $buyer->idScheme]);
        $this->address($party, $buyer);
        $this->vat($party, $buyer?->idScheme === 'TN' ? $buyer->id : null);
        $legal = $this->a($party, 'PartyLegalEntity');
        if ($buyer !== null) $this->b($legal, 'RegistrationName', $buyer->name);
        if ($buyer?->phone !== null) $this->b($this->a($customer, 'AccountingContact'), 'Telephone', $buyer->phone);
        $source = $this->a($this->a($this->a($root, 'SellerSupplierParty'), 'Party'), 'PartyIdentification');
        $this->b($source, 'ID', $invoice->seller->incomeSource);
        if ($invoice->returnReference) {
            $means = $this->a($root, 'PaymentMeans');
            $this->b($means, 'PaymentMeansCode', '10', ['listID'=>'UN/ECE 4461']);
            $this->b($means, 'InstructionNote', $invoice->returnReference->reason);
        }
        $totals = $invoice->totals();
        $this->allowance($root, $totals['discount'], 'discount');
        if ($invoice->type !== InvoiceType::Income) $this->money($this->a($root, 'TaxTotal'), 'TaxAmount', $totals['tax']);
        $m = $this->a($root, 'LegalMonetaryTotal');
        foreach (['TaxExclusiveAmount'=>'gross','TaxInclusiveAmount'=>'total','AllowanceTotalAmount'=>'discount','PayableAmount'=>'total'] as $tag=>$key) $this->money($m, $tag, $totals[$key]);
        foreach ($invoice->lines as $i=>$line) {
            $el = $this->a($root, 'InvoiceLine');
            $this->b($el, 'ID', (string)($i+1));
            $this->b($el, 'InvoicedQuantity', $line->quantity, ['unitCode'=>'PCE']);
            $this->money($el, 'LineExtensionAmount', $line->net);
            if ($invoice->type !== InvoiceType::Income) {
                $tax = $this->a($el, 'TaxTotal');
                $this->money($tax, 'TaxAmount', $line->tax);
                $this->money($tax, 'RoundingAmount', $line->total);
                if ($invoice->type === InvoiceType::SpecialSales) $this->subtotal($tax, $line, true, true);
                $this->subtotal($tax, $line, false, $invoice->type === InvoiceType::SpecialSales);
            }
            $this->b($this->a($el, 'Item'), 'Name', $line->name);
            $price = $this->a($el, 'Price');
            $this->money($price, 'PriceAmount', $line->unitPrice);
            $this->allowance($price, $line->discount, 'DISCOUNT');
            if ($line->consumerPrice !== null) $this->money($this->a($el, 'ItemPriceExtension'), 'Amount', $line->consumerPrice);
        }
        $xml = $doc->saveXML();
        if ($xml !== false && strlen($xml)>2*1024*1024) throw new \InvalidArgumentException('Invoice exceeds local XML size limit.');
        if ($xml === false) throw new \RuntimeException('Unable to serialize invoice.');
        return $xml;
    }

    private function a(\DOMElement $p, string $name): \DOMElement
    {
        $el = $p->ownerDocument->createElementNS(self::CAC, 'cac:'.$name);
        $p->appendChild($el);
        return $el;
    }
    private function b(\DOMElement $p, string $name, string $value, array $attrs = []): void
    {
        if (strlen($value)>4096 || !preg_match('//u', $value) || preg_match('/[\x00-\x08\x0B\x0C\x0E-\x1F]|\x{FFFE}|\x{FFFF}/u', $value)) throw new \InvalidArgumentException('Invalid XML text.');
        $el = $p->ownerDocument->createElementNS(self::CBC, 'cbc:'.$name);
        $el->appendChild($p->ownerDocument->createTextNode($value));
        foreach ($attrs as $k=>$v) $el->setAttribute($k, $v);
        $p->appendChild($el);
    }
    private function money(\DOMElement $p, string $name, string $value): void
    {
        if (!preg_match('/\A[0-9]{1,24}(?:\.[0-9]{1,9})?\z/D',$value)) throw new \InvalidArgumentException('Monetary amount exceeds local profile bounds.');
        $this->b($p, $name, $value, ['currencyID'=>'JO']);
    }
    private function address(\DOMElement $party, ?Buyer $buyer = null): void
    {
        $a = $this->a($party, 'PostalAddress');
        if ($buyer?->postalCode !== null) $this->b($a, 'PostalZone', $buyer->postalCode);
        if ($buyer?->governorate !== null) $this->b($a, 'CountrySubentityCode', $buyer->governorate);
        $this->b($this->a($a, 'Country'), 'IdentificationCode', 'JO');
    }
    private function vat(\DOMElement $party, ?string $id): void
    {
        $s = $this->a($party, 'PartyTaxScheme');
        if ($id !== null) $this->b($s, 'CompanyID', $id);
        $this->b($this->a($s, 'TaxScheme'), 'ID', 'VAT');
    }
    private function allowance(\DOMElement $p, string $amount, string $reason): void
    {
        $a = $this->a($p, 'AllowanceCharge');
        $this->b($a, 'ChargeIndicator', 'false');
        $this->b($a, 'AllowanceChargeReason', $reason);
        $this->money($a, 'Amount', $amount);
    }
    private function subtotal(\DOMElement $tax, Line $line, bool $special, bool $taxable): void
    {
        $sub = $this->a($tax, 'TaxSubtotal');
        if ($taxable) $this->money($sub, 'TaxableAmount', $line->net);
        $this->money($sub, 'TaxAmount', $special ? $line->specialTax : $line->tax);
        $category = $this->a($sub, 'TaxCategory');
        $this->b($category, 'ID', $special ? 'S' : $line->category->value, ['schemeAgencyID'=>'6','schemeID'=>'UN/ECE 5305']);
        if (!$special) $this->b($category, 'Percent', (string)$line->rate);
        $this->b($this->a($category, 'TaxScheme'), 'ID', $special ? 'OTH' : 'VAT', ['schemeAgencyID'=>'6','schemeID'=>'UN/ECE 5153']);
    }
}
