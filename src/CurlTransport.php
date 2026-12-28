<?php
declare(strict_types=1);
namespace JoFotara;

/** Only the documented HTTPS production endpoint is reachable. No redirects or retries. */
final class CurlTransport implements Transport
{
    public function __construct(private readonly int $timeoutSeconds = 30)
    {
        if ($timeoutSeconds < 1 || $timeoutSeconds > 120) throw new \InvalidArgumentException('Timeout must be 1-120 seconds.');
    }

    public function post(string $url, #[\SensitiveParameter] array $headers, string $body): HttpResponse
    {
        if ($url !== Client::ENDPOINT) throw new \InvalidArgumentException('Only JoFotara production endpoint allowed.');
        $ch = curl_init($url);
        if ($ch === false) throw new TransportException('Unable to initialize HTTP transport.');
        $formatted = [];
        foreach ($headers as $name=>$value) {
            if (!preg_match('/\A[A-Za-z0-9-]+\z/', $name) || preg_match('/[\x00-\x1F\x7F]/', $value)) throw new \InvalidArgumentException('Invalid HTTP header.');
            $formatted[] = $name.': '.$value;
        }
        $data = '';
        try {
            if (!curl_setopt_array($ch, [
                CURLOPT_POST=>true, CURLOPT_POSTFIELDS=>$body, CURLOPT_HTTPHEADER=>$formatted,
                CURLOPT_FOLLOWLOCATION=>false, CURLOPT_PROXY=>'', CURLOPT_SSL_VERIFYPEER=>true, CURLOPT_SSL_VERIFYHOST=>2,
                CURLOPT_PROTOCOLS=>CURLPROTO_HTTPS, CURLOPT_CONNECTTIMEOUT=>min(10,$this->timeoutSeconds),
                CURLOPT_TIMEOUT=>$this->timeoutSeconds,
                CURLOPT_WRITEFUNCTION=>static function ($handle, string $chunk) use (&$data): int {
                    if (strlen($data)+strlen($chunk)>16*1024*1024) return 0;
                    $data .= $chunk;
                    return strlen($chunk);
                },
            ])) throw new TransportException('Unable to configure HTTP transport.');
            if (curl_exec($ch) === false) throw new TransportException('Connection failed (cURL '.curl_errno($ch).'); submission outcome may be unknown.');
            return new HttpResponse((int)curl_getinfo($ch, CURLINFO_HTTP_CODE), $data);
        } finally { curl_close($ch); }
    }
}
