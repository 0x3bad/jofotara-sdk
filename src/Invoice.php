<?php
declare(strict_types=1);
namespace JoFotara;

final readonly class Invoice
{
    /** @param non-empty-list<Line> $lines */
    public function __construct(
        public string $id,
        public string $uuid,
        public string $issueDate,
        public int $counter,
        public Seller $seller,
        public InvoiceType $type,
        public Payment $payment,
        public array $lines,
        public ?Buyer $buyer = null,
        public ?ReturnReference $returnReference = null,
        public ?string $note = null,
        public int $scope = 0,
        public string $currency = "JOD",
    ) {
        if ($scope < 0 || $scope > 5 || !in_array($currency, explode(" ", "JOD USD EUR SAR AED OMR GBP QAR KWD BHD AUD CAD JPY CHF TRY SYP EGP SEK"), true)) throw new \InvalidArgumentException("Invalid scope or currency.");
        $date = \DateTimeImmutable::createFromFormat('!Y-m-d', $issueDate);
        if (trim($id) === '' || !self::validUuid($uuid) || !$date || $date->format('Y-m-d') !== $issueDate || $counter < 1) {
            throw new \InvalidArgumentException('Invalid invoice ID, UUID, date or counter.');
        }
        if (!$lines || count($lines)>1000 || !array_is_list($lines)) throw new \InvalidArgumentException('At least one line is required.');
        foreach ($lines as $line) {
            if (!$line instanceof Line) throw new \InvalidArgumentException('Expected Line objects.');
            if ($type === InvoiceType::Income && ($line->rate !== 0 || $line->consumerPrice !== null)) throw new \InvalidArgumentException('Income invoices do not carry sales tax.');
            if ($scope !== 0 && $line->rate !== 0) throw new \InvalidArgumentException("Nonlocal profile requires zero general tax.");
            if ($type !== InvoiceType::SpecialSales && Decimal::cmp($line->specialTax, '0') !== 0) throw new \InvalidArgumentException('Special tax requires a special-sales invoice.');
        }
        if ($returnReference !== null) {
            if ($id === $returnReference->id && strcasecmp($uuid, $returnReference->uuid) === 0) throw new \InvalidArgumentException('Return must have a new identity.');
            if (Decimal::cmp($this->totals()['total'], $returnReference->originalTotal) > 0) throw new \InvalidArgumentException('Return exceeds original invoice total.');
            if ($buyer !== null) throw new \InvalidArgumentException('Return customer data must be omitted in the local return profile.');
        } elseif (($payment === Payment::Receivable || $currency !== "JOD" || $scope === 2 || Decimal::cmp($this->totals()['total'], '10000') > 0) && $buyer === null) {
            throw new \InvalidArgumentException('Buyer required for receivables, foreign currencies, development area, or cash above JOD 10,000.');
        }
        if ($returnReference === null && $scope === 2 && $buyer?->idScheme !== "TN") throw new \InvalidArgumentException("Development area requires buyer tax number.");
    }

    public static function validUuid(string $uuid): bool
    {
        return (bool) preg_match('/\A[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\z/i', $uuid);
    }
    public static function newUuid(): string
    {
        $bytes = random_bytes(16);
        $bytes[6] = chr((ord($bytes[6]) & 15) | 64);
        $bytes[8] = chr((ord($bytes[8]) & 63) | 128);
        return vsprintf('%s%s-%s-%s-%s-%s%s%s', str_split(bin2hex($bytes), 4));
    }

    /** @return array{gross:string,discount:string,net:string,specialTax:string,tax:string,total:string} */
    public function totals(): array
    {
        $totals = array_fill_keys(['gross','discount','net','specialTax','tax','total'], '0.000000000');
        foreach ($this->lines as $line) foreach ($totals as $key => $value) $totals[$key] = Decimal::add($value, $line->$key);
        return $totals;
    }

    public function typeCode(): string { return (string)$this->scope.$this->payment->value.$this->type->value; }
}
