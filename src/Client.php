<?php
declare(strict_types=1);
namespace JoFotara;

final class Client
{
    public const ENDPOINT = 'https://backend.jofotara.gov.jo/core/invoices/';
    private function __construct(
        private readonly Credentials $credentials,
        private readonly Transport $transport,
        private readonly bool $simulated,
    ) {}

    public static function simulation(MockTransport $transport): self
    {
        return new self(new Credentials('mock-client', 'mock-secret'), $transport, true);
    }

    /** Explicit opt-in. Use only with authorized real business transactions. */
    public static function production(Credentials $credentials, int $timeoutSeconds = 30): self
    {
        return new self($credentials, new CurlTransport($timeoutSeconds), false);
    }

    public function prepare(Invoice $invoice): string { return (new XmlBuilder())->build($invoice); }

    /** Submit already-built XML so callers can persist identical bytes before sending. */
    public function submitXml(string $xml): SubmissionResult
    {
        if (strlen($xml) > 2*1024*1024 || !preg_match('//u',$xml) || preg_match('/\x00|<!\s*(?:DOCTYPE|ENTITY)/i', $xml)) throw new \InvalidArgumentException('Unsafe, non-UTF-8 or oversized XML.');
        $doc = new \DOMDocument();
        if (!@$doc->loadXML($xml, LIBXML_NONET) || $doc->doctype !== null || $doc->documentElement?->localName !== 'Invoice' || $doc->documentElement?->namespaceURI !== XmlBuilder::NS) {
            throw new \InvalidArgumentException('Expected a UBL Invoice XML document.');
        }
        $body = json_encode(['invoice'=>base64_encode($xml)], JSON_THROW_ON_ERROR);
        $response = $this->transport->post(self::ENDPOINT, $this->credentials->headers()+['Content-Type'=>'application/json','Accept'=>'application/json'], $body);
        return SubmissionResult::fromHttp($response, $this->simulated);
    }

    public function submit(Invoice $invoice): SubmissionResult { return $this->submitXml($this->prepare($invoice)); }
    public function __serialize(): array { throw new \LogicException('Credentials and production clients must not be serialized.'); }
    public function __debugInfo(): array { return ['simulated'=>$this->simulated]; }
}
