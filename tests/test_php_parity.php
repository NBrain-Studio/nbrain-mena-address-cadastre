<?php
require_once __DIR__ . '/../php/src/Cadastre.php';
use NBrain\MenaAddressCadastre\Cadastre;

$v = json_decode(file_get_contents(__DIR__ . '/golden_vectors.json'), true);
$n = 0;
foreach ($v['short_addr'] as $s) {
    $r = Cadastre::parseSaudiShortAddress($s['in']);
    assert($r['valid'] === $s['out']['valid']);
    if ($r['valid']) {
        assert($r['region_iso'] === $s['out']['region_iso']);
    }
    $n++;
}
foreach ($v['fqs'] as $c) {
    $m = Cadastre::fqsToM2($c['f'], $c['q'], (string)$c['s']);
    if ($m !== $c['m2']) {
        fwrite(STDERR, "Mismatch: got $m expected {$c['m2']}\n");
        exit(1);
    }
    $n++;
}
echo "PHP_CADASTRE_PARITY_OK $n\n";
