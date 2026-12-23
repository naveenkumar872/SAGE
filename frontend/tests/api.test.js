import { test, mock } from 'node:test';
import assert from 'node:assert/strict';
import { login } from '../src/api.js';

Object.defineProperty(globalThis, 'localStorage', {
  configurable: true,
  value: { getItem: () => null },
});

test('login reports an unavailable server instead of a JSON parsing error', async () => {
  const fetchMock = mock.method(globalThis, 'fetch', async () => new Response('', { status: 502 }));
  try {
    await assert.rejects(login({}), /Server unavailable.*HTTP 502/);
  } finally {
    fetchMock.mock.restore();
  }
});

test('login preserves server validation errors', async () => {
  const fetchMock = mock.method(globalThis, 'fetch', async () =>
    new Response(JSON.stringify({ detail: 'Invalid email or password.' }), { status: 401 }));
  try {
    await assert.rejects(login({}), /Invalid email or password/);
  } finally {
    fetchMock.mock.restore();
  }
});

test('login rejects an invalid successful response', async () => {
  const fetchMock = mock.method(globalThis, 'fetch', async () => new Response('', { status: 200 }));
  try {
    await assert.rejects(login({}), /server returned an invalid response/);
  } finally {
    fetchMock.mock.restore();
  }
});
