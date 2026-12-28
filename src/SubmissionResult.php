<?php
declare(strict_types=1);
namespace JoFotara;

final readonly class SubmissionResult
{
    /** @param array<string,mixed> $raw */
    private function __construct(public int $httpStatus, public string $status, public array $raw, public bool $simulated) {}

    public static function fromHttp(HttpResponse $http, bool $simulated): self
    {
        try { $raw = json_decode($http->body, true, 64, JSON_THROW_ON_ERROR); }
        catch (\JsonException) { throw new TransportException('Invalid API response; HTTP '.$http->status.'. Submission outcome may be unknown.'); }
        if (!is_array($raw) || !is_string($raw['EINV_STATUS'] ?? null)) {
            throw new TransportException('Missing invoice status; HTTP '.$http->status.'. Submission outcome may be unknown.');
        }
        return new self($http->status, $raw['EINV_STATUS'], $raw, $simulated);
    }
    /** Mock results are never proof of government acceptance. */
    public function accepted(): bool { return !$this->simulated && (!array_key_exists('simulated',$this->raw) || $this->raw['simulated'] === false) && (!array_key_exists('official',$this->raw) || $this->raw['official'] === true) && trim($this->qr() ?? '') !== 'SIMULATED-NOT-OFFICIAL' && $this->reportedAccepted(); }
    public function reportedAccepted(): bool
    {
        return $this->httpStatus === 200 && in_array($this->status, ['SUBMITTED','ALREADY_SUBMITTED'], true) && $this->qr() !== null;
    }
    public function qr(): ?string { return $this->field('EINV_QR'); }
    public function number(): ?string { return $this->field('EINV_NUM'); }
    public function governmentUuid(): ?string { return $this->field('EINV_INV_UUID'); }
    public function signedInvoice(): ?string { return $this->field('EINV_SIGNED_INVOICE') ?? $this->field('EINV_SINGED_INVOICE'); }
    public function errors(): array { $v=$this->raw['EINV_RESULTS']['ERRORS'] ?? []; return is_array($v) ? $v : []; }
    public function warnings(): array { $v=$this->raw['EINV_RESULTS']['WARNINGS'] ?? []; return is_array($v) ? $v : []; }
    public function __debugInfo(): array { return ['httpStatus'=>$this->httpStatus,'status'=>$this->status,'simulated'=>$this->simulated]; }
    private function field(string $key): ?string
    {
        $v=$this->raw[$key] ?? null;
        return is_string($v) && trim($v) !== '' ? $v : null;
    }
}
