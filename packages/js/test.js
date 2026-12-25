import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdirSync } from 'node:fs';
import { VECTOR_FILES, vectors, schema, grammar } from './index.js';

test('every built file is listed', () => {
  const built = readdirSync(new URL('../../conformance/vectors/', import.meta.url)).filter((n) => n.endsWith('.json')).sort();
  assert.deepEqual(built, [...VECTOR_FILES]);
});

test('every file is a JSON array', () => {
  for (const [name, json] of vectors()) assert.ok(Array.isArray(JSON.parse(json)), name);
  assert.match(schema(), /CLOGD conformance vectors/);
  assert.match(grammar(), /Compact Log Directives/);
});
