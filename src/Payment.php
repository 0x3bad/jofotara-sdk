<?php
declare(strict_types=1);
namespace JoFotara;

enum Payment: string
{
    case Cash = '1';
    case Receivable = '2';
}
