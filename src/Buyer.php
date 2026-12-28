<?php
declare(strict_types=1);
namespace JoFotara;

final readonly class Buyer
{
    public function __construct(
        public string $name,
        public ?string $id = null,
        public ?string $idScheme = null,
        public ?string $phone = null,
        public ?string $governorate = null,
        public ?string $postalCode = null,
    ) {
        if (trim($name) === '') throw new \InvalidArgumentException('Buyer name is empty.');
        if (($id === null) !== ($idScheme === null) || ($id !== null && (!ctype_digit($id) || !in_array($idScheme, ['TN','NIN','PN'], true)))) {
            throw new \InvalidArgumentException('Buyer ID and scheme must be valid and supplied together.');
        }
        if ($phone !== null && !preg_match('/\A[0-9]{9,14}\z/', $phone)) throw new \InvalidArgumentException('Invalid buyer phone.');
        if ($governorate !== null && !in_array($governorate, ['JO-BA','JO-MN','JO-MD','JO-MA','JO-KA','JO-JA','JO-IR','JO-AZ','JO-AT','JO-AQ','JO-AM','JO-AJ'], true)) throw new \InvalidArgumentException('Unknown governorate.');
        if ($postalCode !== null && !preg_match('/\A[0-9]{1,5}\z/', $postalCode)) throw new \InvalidArgumentException('Postal code must contain 1-5 digits.');
    }
}
