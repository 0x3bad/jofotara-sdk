<?php
declare(strict_types=1);
$root=dirname(__DIR__);
foreach (['src','tests','examples'] as $folder) {
    foreach (glob("$root/$folder/*.php") as $path) {
        passthru(escapeshellarg(PHP_BINARY).' -l '.escapeshellarg($path), $status);
        if ($status !== 0) exit($status);
    }
}
