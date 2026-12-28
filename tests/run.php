<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';
use JoFotara\{Buyer, Client, Credentials, Decimal, HttpResponse, Invoice, InvoiceType, Line, MockTransport, Payment, ReturnReference, Seller, TaxCategory, TransportException, XmlBuilder};

function eq(mixed $expected, mixed $actual): void {
    if ($expected !== $actual) throw new RuntimeException('Expected '.var_export($expected,true).' got '.var_export($actual,true));
}
function throws(string $class, callable $fn): void {
    try { $fn(); } catch (Throwable $e) { if ($e instanceof $class) return; throw $e; }
    throw new RuntimeException("Expected $class");
}
function invoice(InvoiceType $type = InvoiceType::GeneralSales, ?Line $line = null, Payment $payment = Payment::Cash, ?Buyer $buyer = null, ?ReturnReference $returnReference = null): Invoice {
    $line ??= new Line('ماء & عصير', '2', '10', 16, TaxCategory::Standard, '1');
    return new Invoice('DEMO-001','11111111-1111-4111-8111-111111111111','2026-12-28',1,new Seller('متجر تجريبي','00000000','0000000'),$type,$payment,[$line],$buyer,$returnReference);
}
function xpath(string $xml): DOMXPath {
    $doc=new DOMDocument();
    eq(true,$doc->loadXML($xml,LIBXML_NONET));
    $xp=new DOMXPath($doc);
    $xp->registerNamespace('i',XmlBuilder::NS);
    $xp->registerNamespace('cbc',XmlBuilder::CBC);
    $xp->registerNamespace('cac',XmlBuilder::CAC);
    return $xp;
}
function response(string $status='SUBMITTED', int $http=200, ?string $qr='SIMULATED-NOT-OFFICIAL'): HttpResponse {
    return new HttpResponse($http,json_encode(['EINV_STATUS'=>$status,'EINV_QR'=>$qr,'EINV_NUM'=>'MOCK-1','EINV_INV_UUID'=>'mock-uuid','EINV_SINGED_INVOICE'=>'mock-signed','EINV_RESULTS'=>['ERRORS'=>[],'WARNINGS'=>[]]],JSON_THROW_ON_ERROR));
}
$tests=[
    'malformed explicit official flags fail closed'=>function(){ $r=\JoFotara\SubmissionResult::fromHttp(new HttpResponse(200,'{"EINV_STATUS":"SUBMITTED","EINV_QR":"mock","official":null}'),false); eq(false,$r->accepted()); },
    'generated arithmetic property tests'=>function(){ mt_srand(2630); for($i=0;$i<500;$i++){ $qty=mt_rand(1,100);$price=mt_rand(1,100);$discount=mt_rand(0,$qty*$price);$x=new Line('Synthetic',(string)$qty,(string)$price,16,TaxCategory::Standard,(string)$discount); $net=$qty*$price-$discount;eq(sprintf('%d.%09d',intdiv($net*116,100),($net*116%100)*10000000),$x->total); } },

    'security simulated marker blocks acceptance'=>function(){ $r=\JoFotara\SubmissionResult::fromHttp(new HttpResponse(200,'{"EINV_STATUS":"SUBMITTED","EINV_QR":"SIMULATED-NOT-OFFICIAL","official":false}'),false); eq(false,$r->accepted()); },
    'security credentials serialization prohibited'=>fn()=>throws(LogicException::class,fn()=>serialize(new Credentials('id','dummy'))),
    'security foreign endpoint prohibited'=>fn()=>throws(InvalidArgumentException::class,fn()=>(new \JoFotara\CurlTransport())->post('https://example.invalid/',[],'{}')),
    'security oversized XML blocked'=>function(){ $m=new MockTransport(response()); throws(InvalidArgumentException::class,fn()=>Client::simulation($m)->submitXml(str_repeat('x',2*1024*1024+1))); eq(0,count($m->requests)); },

    'consumer price'=>function(){ $l=new Line('X','2','10',16,TaxCategory::Standard,'1','0','12'); eq('22.840000000',$l->total); },
    'foreign currencies and export'=>function(){ $i=new Invoice('F','11111111-1111-4111-8111-111111111111','2026-12-28',1,new Seller('Demo','00000000','0000000'),InvoiceType::GeneralSales,Payment::Cash,[new Line('X','1','2')],new Buyer('B'),scope:1,currency:'USD'); $x=xpath((new XmlBuilder())->build($i)); eq('112',$x->evaluate('string(//cbc:InvoiceTypeCode/@name)')); eq('USD',$x->evaluate('string(//cbc:DocumentCurrencyCode)')); },
    'decimal precision'=>fn()=>eq('0.300000000',Decimal::add('0.1','0.2')),
    'decimal half up'=>fn()=>eq('0.000000001',Decimal::round('0.0000000005')),
    'reject exponent'=>fn()=>throws(InvalidArgumentException::class,fn()=>new Line('X','1e2','1')),
    'reject excessive scale'=>fn()=>throws(InvalidArgumentException::class,fn()=>new Line('X','1','0.0000000001')),
    'reject quantity zero'=>fn()=>throws(InvalidArgumentException::class,fn()=>new Line('X','0','1')),
    'reject discount above gross'=>fn()=>throws(InvalidArgumentException::class,fn()=>new Line('X','1','1',discount:'2')),
    'tax category validation'=>fn()=>throws(InvalidArgumentException::class,fn()=>new Line('X','1','1',16,TaxCategory::Exempt)),
    'general totals'=>function(){ $t=invoice()->totals(); eq('20.000000000',$t['gross']); eq('3.040000000',$t['tax']); eq('22.040000000',$t['total']); },
    'special tax included in VAT base'=>function(){ $l=new Line('X','2','10',16,TaxCategory::Standard,'1','3'); eq('3.520000000',$l->tax); eq('25.520000000',$l->total); },
    'reject special tax on general invoice'=>fn()=>throws(InvalidArgumentException::class,fn()=>invoice(line:new Line('X','1','1',specialTax:'1'))),
    'income cannot have VAT'=>fn()=>throws(InvalidArgumentException::class,fn()=>invoice(InvoiceType::Income)),
    'buyer required for receivable'=>fn()=>throws(InvalidArgumentException::class,fn()=>invoice(payment:Payment::Receivable)),
    'buyer required above threshold'=>fn()=>throws(InvalidArgumentException::class,fn()=>invoice(line:new Line('X','1','10000.001'))),
    'buyer fields validated'=>fn()=>throws(InvalidArgumentException::class,fn()=>new Buyer('X','abc','TN')),
    'uuid factory'=>fn()=>eq(true,Invoice::validUuid(Invoice::newUuid())),
    'income XML'=>function(){ $x=xpath((new XmlBuilder())->build(invoice(InvoiceType::Income,new Line('X','1','2')))); eq('011',$x->evaluate('string(/i:Invoice/cbc:InvoiceTypeCode/@name)')); eq(0.0,$x->evaluate('count(//cac:TaxTotal)')); },
    'general XML totals and escaped Arabic'=>function(){ $xml=(new XmlBuilder())->build(invoice()); $x=xpath($xml); eq('ماء & عصير',$x->evaluate('string(//cac:Item/cbc:Name)')); eq('22.040000000',$x->evaluate('string(//cbc:PayableAmount)')); eq('19.000000000',$x->evaluate('string(//cbc:LineExtensionAmount)')); eq('012',$x->evaluate('string(//cbc:InvoiceTypeCode/@name)')); },
    'special XML'=>function(){ $x=xpath((new XmlBuilder())->build(invoice(InvoiceType::SpecialSales,new Line('X','1','10',16,TaxCategory::Standard,specialTax:'2')))); eq('013',$x->evaluate('string(//cbc:InvoiceTypeCode/@name)')); eq('2.000000000',$x->evaluate('string(//cac:TaxSubtotal[cac:TaxCategory/cac:TaxScheme/cbc:ID="OTH"]/cbc:TaxAmount)')); },
    'customer XML'=>function(){ $x=xpath((new XmlBuilder())->build(invoice(payment:Payment::Receivable,buyer:new Buyer('عميل','00000000','TN','0790000000','JO-BA','19110')))); eq('022',$x->evaluate('string(//cbc:InvoiceTypeCode/@name)')); eq('JO-BA',$x->evaluate('string(//cbc:CountrySubentityCode)')); },
    'all return types'=>function(){ foreach(InvoiceType::cases() as $type){$ref=new ReturnReference('OLD','22222222-2222-4222-8222-222222222222','100','Damaged'); $x=xpath((new XmlBuilder())->build(invoice($type,new Line('X','1','2'),returnReference:$ref))); eq('381',$x->evaluate('string(//cbc:InvoiceTypeCode)')); eq('OLD',$x->evaluate('string(//cac:BillingReference//cbc:ID)')); eq('Damaged',$x->evaluate('string(//cbc:InstructionNote)')); }},
    'over-return rejected'=>fn()=>throws(InvalidArgumentException::class,fn()=>invoice(returnReference:new ReturnReference('OLD','22222222-2222-4222-8222-222222222222','1','Damaged'))),
    'payload and simulation isolation'=>function(){ $mock=new MockTransport(response()); $client=Client::simulation($mock); $xml=$client->prepare(invoice()); $r=$client->submitXml($xml); eq($xml,base64_decode(json_decode($mock->requests[0]['body'],true)['invoice'],true)); eq(Client::ENDPOINT,$mock->requests[0]['url']); eq(false,$r->accepted()); eq(true,$r->reportedAccepted()); eq(true,$r->simulated); eq('mock-signed',$r->signedInvoice()); },
    'duplicate result'=>function(){ $r=Client::simulation(new MockTransport(response('ALREADY_SUBMITTED')))->submit(invoice()); eq(true,$r->reportedAccepted()); },
    'rejection even on HTTP 200'=>function(){ $r=Client::simulation(new MockTransport(response('NOT_SUBMITTED')))->submit(invoice()); eq(false,$r->reportedAccepted()); },
    'HTTP error cannot be accepted'=>function(){ $r=Client::simulation(new MockTransport(response('SUBMITTED',400)))->submit(invoice()); eq(false,$r->reportedAccepted()); },
    'missing QR not accepted'=>function(){ $r=Client::simulation(new MockTransport(response(qr:null)))->submit(invoice()); eq(false,$r->reportedAccepted()); },
    'unknown state not accepted'=>function(){ $r=Client::simulation(new MockTransport(response('UNKNOWN')))->submit(invoice()); eq(false,$r->reportedAccepted()); },
    'malformed API response'=>fn()=>throws(TransportException::class,fn()=>Client::simulation(new MockTransport(new HttpResponse(500,'not json')))->submit(invoice())),
    'timeout retry uses identical bytes'=>function(){ $m=new MockTransport(new TransportException('timeout'),response('ALREADY_SUBMITTED')); $c=Client::simulation($m); $xml=$c->prepare(invoice()); throws(TransportException::class,fn()=>$c->submitXml($xml)); eq(1,count($m->requests)); $c->submitXml($xml); eq($m->requests[0],$m->requests[1]); },
    'DTD blocked before transport'=>function(){ $m=new MockTransport(response()); throws(InvalidArgumentException::class,fn()=>Client::simulation($m)->submitXml('<!DOCTYPE Invoice [<!ENTITY x SYSTEM "file:///etc/passwd">]><Invoice>&x;</Invoice>')); eq(0,count($m->requests)); },
    'header injection blocked'=>fn()=>throws(InvalidArgumentException::class,fn()=>new Credentials('id',"secret\r\nInjected: yes")),
    'credential debug redacted'=>function(){ $c=new Credentials('demo-id','demo-secret'); ob_start(); var_dump($c); $s=ob_get_clean(); eq(false,str_contains($s,'demo-secret')); },
];
$failed=0;
foreach($tests as $name=>$test) {
    try { $test(); echo "PASS $name\n"; }
    catch(Throwable $e) { ++$failed; fwrite(STDERR,"FAIL $name: ".$e->getMessage()."\n"); }
}
echo (count($tests)-$failed).'/'.count($tests)." tests passed\n";
exit($failed ? 1 : 0);
