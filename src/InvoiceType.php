<?php
declare(strict_types=1);
namespace JoFotara;

enum InvoiceType: string
{
    case Income = '1';
    case GeneralSales = '2';
    case SpecialSales = '3';
}
