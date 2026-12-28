<?php
declare(strict_types=1);
namespace JoFotara;

/** Outcome may be unknown after a connection failure: persist identity and reconcile. */
final class TransportException extends \RuntimeException {}
