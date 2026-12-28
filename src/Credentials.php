<?php
declare(strict_types=1);
namespace JoFotara;

final readonly class Credentials
{
    public function __construct(private string $clientId, #[\SensitiveParameter] private string $secretKey)
    {
        foreach ([$clientId,$secretKey] as $value) if ($value === '' || preg_match('/[\x00-\x20\x7F]/', $value)) throw new \InvalidArgumentException('Invalid credential header.');
    }

    /** @return array<string,string> */
    public function headers(): array { return ['Client-Id'=>$this->clientId, 'Secret-Key'=>$this->secretKey]; }
    public function __serialize(): array { throw new \LogicException('Credentials and production clients must not be serialized.'); }
    public function __debugInfo(): array { return ['clientId'=>'[REDACTED]', 'secretKey'=>'[REDACTED]']; }
}
