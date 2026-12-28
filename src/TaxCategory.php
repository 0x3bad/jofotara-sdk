<?php
declare(strict_types=1);
namespace JoFotara;

enum TaxCategory: string
{
    case Standard = 'S';
    case Exempt = 'Z';
    case ZeroRated = 'O';
}
