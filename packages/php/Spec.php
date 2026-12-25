<?php

declare(strict_types=1);

namespace Clogd;

/**
 * The CLOGD conformance vectors, built from conformance/vectors/*.yaml by conformance/build.py, for implementations'
 * tests. Each vector file is a JSON array of vectors, as conformance/schema.json describes them.
 */
final class Spec
{
    /** The vector files, in name order. */
    public const VECTOR_FILES = ['core.json', 'fields.json', 'patterns.json', 'spans.json'];

    /** @return array<string, string> file name => JSON text, in name order */
    public static function vectors(): array
    {
        $files = [];
        foreach (self::VECTOR_FILES as $name) {
            $files[$name] = self::read('conformance/vectors/' . $name);
        }
        return $files;
    }

    /** The JSON Schema of a vector file. */
    public static function schema(): string
    {
        return self::read('conformance/schema.json');
    }

    /** The grammar, ISO/IEC 14977 EBNF. */
    public static function grammar(): string
    {
        return self::read('spec/grammar.ebnf');
    }

    private static function read(string $path): string
    {
        $text = file_get_contents(__DIR__ . '/../../' . $path);
        if ($text === false) {
            throw new \RuntimeException('Missing ' . $path . ' in clogd/spec.');
        }
        return $text;
    }
}
