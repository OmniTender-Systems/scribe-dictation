import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const root = process.cwd();

test('vercel serves the landing folder as static output', () => {
  const config = JSON.parse(readFileSync(join(root, 'vercel.json'), 'utf8'));
  assert.equal(config.outputDirectory, 'landing');
  assert.equal(config.framework, null);
});

test('no rewrite shadows /api functions', () => {
  const config = JSON.parse(readFileSync(join(root, 'vercel.json'), 'utf8'));
  const rewrites = config.rewrites || [];
  assert.ok(
    !rewrites.some(r => String(r.source).startsWith('/api')),
    'an /api rewrite would shadow the serverless functions and return 404'
  );
});

test('canonical handlers live in landing/api', () => {
  for (const name of ['affiliate.ts', 'create-checkout-session.ts']) {
    assert.ok(existsSync(join(root, 'landing/api', name)), `missing landing/api/${name}`);
  }
});

test('root copies stay in sync with the canonical handlers', () => {
  for (const name of ['affiliate.ts', 'create-checkout-session.ts']) {
    const canonical = readFileSync(join(root, 'landing/api', name), 'utf8');
    assert.ok(existsSync(join(root, 'api', name)), `missing api/${name}`);
    assert.equal(readFileSync(join(root, 'api', name), 'utf8'), canonical, `api/${name} diverged from landing/api/${name}`);
  }
});

test('affiliate subpath routes exist and re-export the handler', () => {
  for (const name of ['landing', 'conversion', 'stats']) {
    assert.ok(existsSync(join(root, 'landing/api/affiliate', `${name}.ts`)), `missing landing/api/affiliate/${name}.ts`);
    assert.ok(
      readFileSync(join(root, 'landing/api/affiliate', `${name}.ts`), 'utf8').includes("from '../affiliate'"),
      `landing/api/affiliate/${name}.ts must re-export the handler`
    );
    assert.ok(existsSync(join(root, 'api/affiliate', `${name}.ts`)), `missing api/affiliate/${name}.ts`);
    assert.ok(
      readFileSync(join(root, 'api/affiliate', `${name}.ts`), 'utf8').includes("from '../../landing/api/affiliate'"),
      `api/affiliate/${name}.ts must re-export the canonical handler`
    );
  }
});

test('checkout return pages exist', () => {
  for (const name of ['stripe-success.html', 'stripe-cancel.html']) {
    assert.ok(existsSync(join(root, 'landing', name)), `missing landing/${name}`);
  }
});