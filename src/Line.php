<?php
declare(strict_types=1);
namespace JoFotara;

final readonly class Line
{
    public string $quantity;
    public string $unitPrice;
    public string $discount;
    public string $specialTax;
    public string $gross;
    public string $net;
    public string $tax;
    public string $total;
    public ?string $consumerPrice;

    public function __construct(
        public string $name,
        string $quantity,
        string $unitPrice,
        public int $rate = 0,
        public TaxCategory $category = TaxCategory::ZeroRated,
        string $discount = '0',
        string $specialTax = '0',
        ?string $consumerPrice = null,
    ) {
        if (trim($name) === '') throw new \InvalidArgumentException('Line description is required.');
        $this->quantity = Decimal::input($quantity);
        $this->unitPrice = Decimal::input($unitPrice);
        $this->discount = Decimal::input($discount);
        $this->specialTax = Decimal::input($specialTax);
        if (Decimal::cmp($this->quantity, '0') <= 0) throw new \InvalidArgumentException('Quantity must be positive.');
        if (!in_array($rate, [0,1,2,3,4,5,7,8,10,16], true) || (($rate > 0) !== ($category === TaxCategory::Standard))) {
            throw new \InvalidArgumentException('Tax category and rate do not match supported guide rates.');
        }
        $this->gross = Decimal::mul($this->quantity, $this->unitPrice);
        if (Decimal::cmp($this->discount, $this->gross) > 0) throw new \InvalidArgumentException('Discount exceeds gross line value.');
        $this->net = Decimal::sub($this->gross, $this->discount);
        $this->consumerPrice = $consumerPrice === null ? null : Decimal::input($consumerPrice);
        if ($this->consumerPrice !== null && Decimal::cmp($this->consumerPrice, $this->unitPrice) < 0) throw new \InvalidArgumentException("Consumer price below unit price.");
        $base = $this->consumerPrice !== null && Decimal::cmp($this->consumerPrice, $this->unitPrice) > 0 ? Decimal::mul($this->quantity, $this->consumerPrice) : $this->net;
        $this->tax = Decimal::percent(Decimal::add($base, $this->specialTax), $rate);
        $this->total = Decimal::add(Decimal::add($this->net, $this->specialTax), $this->tax);
    }
}
