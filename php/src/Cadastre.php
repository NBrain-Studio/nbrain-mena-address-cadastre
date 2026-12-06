<?php
declare(strict_types=1);

namespace NBrain\MenaAddressCadastre;

final class Cadastre
{
    private const SA_REGIONS = ['R' => ['code' => 'SA-01'], 'M' => ['code' => 'SA-02'], 'J' => ['code' => 'SA-02'], 'L' => ['code' => 'SA-03'], 'Q' => ['code' => 'SA-04'], 'E' => ['code' => 'SA-05'], 'D' => ['code' => 'SA-05'], 'A' => ['code' => 'SA-14'], 'T' => ['code' => 'SA-07'], 'H' => ['code' => 'SA-06'], 'Z' => ['code' => 'SA-08'], 'S' => ['code' => 'SA-09'], 'N' => ['code' => 'SA-10'], 'B' => ['code' => 'SA-11'], 'G' => ['code' => 'SA-12']];

    public static function normDigits(string $s): string
    {
        $ar = ['٠','١','٢','٣','٤','٥','٦','٧','٨','٩','۰','۱','۲','۳','۴','۵','۶','۷','۸','۹'];
        $en = ['0','1','2','3','4','5','6','7','8','9','0','1','2','3','4','5','6','7','8','9'];
        return trim(str_replace($ar, $en, $s));
    }

    public static function parseSaudiShortAddress(string $addr): array
    {
        $clean = strtoupper((string)preg_replace('/[\s-]+/', '', self::normDigits($addr)));
        if (!preg_match('/^[A-Z]{4}\d{4}$/', $clean)) {
            return ['valid' => false, 'normalized' => $clean];
        }
        $first = $clean[0];
        $bldg = (int)substr($clean, 4);
        if (!isset(self::SA_REGIONS[$first]) || $bldg < 2000) {
            return ['valid' => false, 'normalized' => $clean];
        }
        $reg = self::SA_REGIONS[$first];
        return [
            'valid' => true,
            'normalized' => $clean,
            'building_number' => substr($clean, 4),
            'region_iso' => $reg['code'],
        ];
    }

    public static function fqsToM2(int $feddan = 0, int $qirat = 0, string $sahm = '0'): string
    {
        $parts = explode('.', self::normDigits($sahm));
        $cs = $feddan * 57600 + $qirat * 2400 + ((int)($parts[0] ?? 0)) * 100 + (int)substr(($parts[1] ?? '') . '00', 0, 2);
        // Integer math: (cs * 25205 * 10000 + 172800) / 345600 fits safely in 64-bit PHP int up to > 50,000 feddans
        $scaled4 = intdiv($cs * 252050000 + 172800, 345600);
        return sprintf('%d.%04d', intdiv($scaled4, 10000), $scaled4 % 10000);
    }
}
