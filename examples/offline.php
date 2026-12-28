<?php
declare(strict_types=1);
require dirname(__DIR__).'/vendor/autoload.php';
use JoFotara\{Client,HttpResponse,Invoice,InvoiceType,Line,MockTransport,Payment,Seller,TaxCategory};
$invoice = new Invoice(
    id: 'DEMO-001',
    uuid: Invoice::newUuid(),
    issueDate: '2026-12-28',
    counter: 1,
    seller: new Seller('متجر تجريبي','00000000','0000000'),
    type: InvoiceType::GeneralSales,
    payment: Payment::Cash,
    lines: [new Line('منتج تجريبي', '2', '10', 16, TaxCategory::Standard, '1')],
);
$mock = new MockTransport(new HttpResponse(200, '{"EINV_STATUS":"SUBMITTED","EINV_QR":"SIMULATED-NOT-OFFICIAL"}'));
$client = Client::simulation($mock);
$xml = $client->prepare($invoice);
echo $xml, PHP_EOL;
$result = $client->submitXml($xml);
echo json_encode(['simulated'=>$result->simulated,'reportedStatus'=>$result->status,'accepted'=>$result->accepted()],JSON_THROW_ON_ERROR), PHP_EOL;
