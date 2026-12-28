<?php
declare(strict_types=1);
namespace JoFotara;

final readonly class Seller
{
    public function __construct(public string $name, public string $taxId, public string $incomeSource)
    {
        if (trim($name) === '' || !ctype_digit($taxId) || !ctype_digit($incomeSource)) {
            throw new \InvalidArgumentException('Seller name, numeric tax ID and income source are required.');
        }
    }
}
