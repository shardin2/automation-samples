// Runs the Code-node scripts exactly as shipped inside workflows/*.json, with a tiny mock of n8n's sandbox.
// Usage: node test/run_tests.js
const fs = require('fs'), path = require('path'), crypto = require('crypto'), assert = require('assert');
const wfDir = path.join(__dirname, '..', 'workflows');
const load = (file, nodeName) => JSON.parse(fs.readFileSync(path.join(wfDir, file))).nodes.find(n => n.name === nodeName).parameters.jsCode;
const AsyncFn = Object.getPrototypeOf(async function () {}).constructor;
const run = async (code, items, rawBuf) => {
  const ctx = { helpers: { getBinaryDataBuffer: async () => { if (!rawBuf) throw new Error('no binary'); return rawBuf; } } };
  const $input = { first: () => items[0], all: () => items };
  return await new AsyncFn('$input', code).call(ctx, $input);
};
const SECRET = 'test-secret';
const hmac = (t, raw) => crypto.createHmac('sha256', SECRET).update(t + '.').update(raw).digest('hex');
const form = o => new URLSearchParams(o).toString();
let pass = 0, fail = 0;
const t = async (name, fn) => { try { await fn(); pass++; console.log('PASS', name); } catch (e) { fail++; console.log('FAIL', name, '-', e.message); } };

// Pipeline helper: webhook item -> Prep -> (our HMAC, same as the Crypto node) -> Verify
async function pipeline(rawBody, { header, secret = SECRET } = {}) {
  const parsed = Object.fromEntries(new URLSearchParams(rawBody));
  const headers = header === null ? {} : { 'x-gumroad-signature': header };
  const prep = (await run(load('1-gumroad-ping-to-airtable.json', 'Prep Signed Payload'), [{ json: { headers, body: parsed } }], Buffer.from(rawBody)))[0];
  const computed = crypto.createHmac('sha256', secret).update(prep.json.signedString).digest('hex');
  const out = await run(load('1-gumroad-ping-to-airtable.json', 'Verify & Normalize'), [{ json: { ...prep.json, computedSignature: computed } }]);
  return out[0].json;
}
const now = () => String(Math.floor(Date.now() / 1000));
const sale = { seller_id: 's1', product_id: 'p1', product_name: 'Test Product', email: 'buyer@example.com', full_name: 'Pat Buyer', price: '1900', currency: 'usd', sale_id: 'abc123', sale_timestamp: '2026-11-20T10:00:00Z', resource_name: 'sale', test: 'false', refunded: 'false', ip_country: 'US' };

(async () => {
  await t('valid signed sale is accepted and normalized', async () => {
    const raw = form(sale), ts = now();
    const r = await pipeline(raw, { header: `t=${ts},v1=${hmac(ts, raw)}` });
    assert.strictEqual(r.valid, true); assert.strictEqual(r['Dedupe Key'], 'sale:abc123');
    assert.strictEqual(r['Amount USD'], 19); assert.strictEqual(r.Signature, 'verified'); assert.strictEqual(r.Test, false);
  });
  await t('refund ping gets a different dedupe key than its sale (same sale_id)', async () => {
    const raw = form({ ...sale, resource_name: 'refund', refunded: 'true' }), ts = now();
    const r = await pipeline(raw, { header: `t=${ts},v1=${hmac(ts, raw)}` });
    assert.strictEqual(r['Dedupe Key'], 'refund:abc123'); assert.strictEqual(r['Refunded Flag'], true);
  });
  await t('retried delivery (new timestamp/signature) yields the SAME dedupe key', async () => {
    const raw = form({ ...sale, retry_count: '2' });
    const a = await pipeline(raw, { header: `t=${now()},v1=${hmac(now(), raw)}` });
    const ts2 = String(Number(now()) - 60);
    const b = await pipeline(raw, { header: `t=${ts2},v1=${hmac(ts2, raw)}` });
    assert.strictEqual(a['Dedupe Key'], b['Dedupe Key']); assert.strictEqual(b['Retry Count'], 2);
  });
  await t('tampered body is rejected', async () => {
    const raw = form(sale), ts = now(), good = hmac(ts, raw);
    const r = await pipeline(form({ ...sale, price: '1' }), { header: `t=${ts},v1=${good}` });
    assert.strictEqual(r.valid, false); assert.match(r.rejectReason, /bad signature/);
  });
  await t('wrong secret is rejected', async () => {
    const raw = form(sale), ts = now();
    const r = await pipeline(raw, { header: `t=${ts},v1=${hmac(ts, raw)}`, secret: 'other' });
    assert.strictEqual(r.valid, false);
  });
  await t('stale timestamp (replay) is rejected', async () => {
    const raw = form(sale), ts = String(Number(now()) - 3600);
    const r = await pipeline(raw, { header: `t=${ts},v1=${hmac(ts, raw)}` });
    assert.strictEqual(r.valid, false); assert.match(r.rejectReason, /stale/);
  });
  await t('missing signature is rejected when signature is required', async () => {
    const r = await pipeline(form(sale), { header: null });
    assert.strictEqual(r.valid, false); assert.match(r.rejectReason, /missing/);
  });
  await t('missing sale_id is rejected even if signature is valid', async () => {
    const { sale_id, ...rest } = sale; const raw = form(rest), ts = now();
    const r = await pipeline(raw, { header: `t=${ts},v1=${hmac(ts, raw)}` });
    assert.strictEqual(r.valid, false); assert.match(r.rejectReason, /sale_id/);
  });
  await t('test ping is flagged Test=true', async () => {
    const raw = form({ ...sale, test: 'true' }), ts = now();
    const r = await pipeline(raw, { header: `t=${ts},v1=${hmac(ts, raw)}` });
    assert.strictEqual(r.Test, true);
  });
  await t('reconcile: normalizes sales and adds a refund row for refunded sales', async () => {
    const page = { json: { sales: [{ id: 'x1', product_name: 'P', product_id: 'p1', email: 'a@b.co', price: 500, refunded: false, created_at: '2026-11-21T00:00:00Z' },
                                   { id: 'x2', product_name: 'P', product_id: 'p1', email: 'c@d.co', price: 1900, refunded: true }] } };
    const out = (await run(load('2-gumroad-nightly-reconcile.json', 'Normalize API Sales'), [page, { json: { sales: [] } }])).map(o => o.json['Dedupe Key']);
    assert.deepStrictEqual(out, ['sale:x1', 'sale:x2', 'refund:x2']);
  });
  await t('error formatter builds a readable alert', async () => {
    const out = await run(load('3-error-handler-slack.json', 'Format Alert'), [{ json: { workflow: { name: 'WF' }, execution: { lastNodeExecuted: 'Upsert', error: { message: 'boom' }, url: 'http://x' } } }]);
    assert.match(out[0].json.text, /WF.*Upsert[\s\S]*boom/);
  });
  console.log(`\n${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
})();
