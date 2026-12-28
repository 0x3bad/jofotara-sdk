<?php
declare(strict_types=1);
namespace JoFotara;

/** In-process test double. Never makes network requests and never records credentials. */
final class MockTransport implements Transport
{
    /** @var list<array{url:string,body:string}> */
    public array $requests = [];
    /** @var list<HttpResponse|TransportException> */
    private array $responses;

    public function __construct(HttpResponse|TransportException ...$responses) { $this->responses = $responses; }

    public function post(string $url, #[\SensitiveParameter] array $headers, string $body): HttpResponse
    {
        $this->requests[] = ['url'=>$url, 'body'=>$body];
        $response = array_shift($this->responses);
        if ($response instanceof TransportException) throw $response;
        if ($response === null) throw new TransportException('No mock response configured.');
        return $response;
    }
}
