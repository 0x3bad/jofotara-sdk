<?php
declare(strict_types=1);
namespace JoFotara;

final readonly class ReturnReference
{
    public string $originalTotal;
    public function __construct(public string $id, public string $uuid, string $originalTotal, public string $reason)
    {
        if (trim($id) === '' || !Invoice::validUuid($uuid) || trim($reason) === '') throw new \InvalidArgumentException('Original invoice ID, UUID and return reason are required.');
        $this->originalTotal = Decimal::input($originalTotal);
    }
}
