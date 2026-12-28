<?php
declare(strict_types=1);
namespace JoFotara;

interface Transport
{
    /** @param array<string,string> $headers */
    public function post(string $url, #[\SensitiveParameter] array $headers, string $body): HttpResponse;
}
