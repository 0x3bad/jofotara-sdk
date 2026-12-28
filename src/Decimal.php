<?php
declare(strict_types=1);
namespace JoFotara;

/** Non-negative decimal arithmetic, never binary floating point. */
final class Decimal
{
    public static function input(string $value): string
    {
        if (!preg_match('/\A[0-9]{1,15}(?:\.[0-9]{1,9})?\z/D', $value)) {
            throw new \InvalidArgumentException('Expected non-negative decimal string with at most 9 decimal places.');
        }
        return bcadd($value, '0', 9);
    }

    public static function round(string $value): string
    {
        return bcadd($value, '0.0000000005', 9);
    }

    public static function add(string $a, string $b): string { return bcadd($a, $b, 9); }
    public static function sub(string $a, string $b): string { return bcsub($a, $b, 9); }
    public static function mul(string $a, string $b): string { return self::round(bcmul($a, $b, 18)); }
    public static function percent(string $base, int $rate): string
    {
        return self::round(bcdiv(bcmul($base, (string) $rate, 18), '100', 18));
    }
    public static function cmp(string $a, string $b): int { return bccomp($a, $b, 9); }
}
