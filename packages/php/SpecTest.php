<?php

declare(strict_types=1);

namespace Clogd\Tests;

use Clogd\Spec;
use PHPUnit\Framework\TestCase;

final class SpecTest extends TestCase
{
    /** Every built file is listed: conformance/build.py writes one JSON file per YAML file. */
    public function testEveryBuiltFileIsListed(): void
    {
        $built = array_map('basename', glob(__DIR__ . '/../../conformance/vectors/*.json') ?: []);
        sort($built);
        self::assertSame($built, Spec::VECTOR_FILES);
    }

    public function testEveryFileIsAJsonArray(): void
    {
        foreach (Spec::vectors() as $name => $json) {
            $vectors = json_decode($json, true, 512, JSON_THROW_ON_ERROR);
            self::assertTrue(is_array($vectors) && array_is_list($vectors), $name);
        }
        self::assertStringContainsString('CLOGD conformance vectors', Spec::schema());
        self::assertStringContainsString('Compact Log Directives', Spec::grammar());
    }
}
