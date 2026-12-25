// The CLOGD conformance vectors, built from conformance/vectors/*.yaml by conformance/build.py, for implementations'
// tests. Each vector file is a JSON array of vectors, as conformance/schema.json describes them.
import { readFileSync } from 'node:fs';

const read = (path) => readFileSync(new URL(`../../${path}`, import.meta.url), 'utf8');

/** The vector files, in name order. */
export const VECTOR_FILES = Object.freeze(['core.json', 'fields.json', 'patterns.json', 'spans.json']);

/** The vector files, in name order: file name => JSON text. */
export function vectors() {
  return new Map(VECTOR_FILES.map((name) => [name, read(`conformance/vectors/${name}`)]));
}

/** The JSON Schema of a vector file. */
export function schema() {
  return read('conformance/schema.json');
}

/** The grammar, ISO/IEC 14977 EBNF. */
export function grammar() {
  return read('spec/grammar.ebnf');
}
