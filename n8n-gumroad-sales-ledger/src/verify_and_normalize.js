// Node: "Verify & Normalize" (Code, run once for all items)
// Input: output of the Crypto HMAC node (property `computedSignature`) merged onto the prep fields.
// Output: one flat record ready for Airtable, plus `valid` / `rejectReason`.
const REQUIRE_SIGNATURE = true;      // MUST stay true on any internet-reachable webhook. Local curl tests should sign the body instead of flipping this.
const MAX_SKEW_SECONDS = 300;        // Gumroad guidance: reject timestamps > 5 min off

const j = $input.first().json;
const b = j.body || {};

// Constant-time string compare (no `crypto` import needed in the Code node sandbox).
function safeEqual(a, c) {
  if (typeof a !== 'string' || typeof c !== 'string' || a.length !== c.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ c.charCodeAt(i);
  return diff === 0;
}

let valid = true;
let rejectReason = '';
let signatureStatus = 'unsigned-accepted';

if (j.sigHeaderPresent) {
  const ts = /^\d+$/.test(j.sigTimestamp) ? Number(j.sigTimestamp) : NaN;
  const skew = Math.abs(Date.now() / 1000 - ts);
  if (!j.rawBodyPresent) { valid = false; rejectReason = 'raw body unavailable; enable rawBody on the Webhook node'; signatureStatus = 'error'; }
  else if (Number.isNaN(ts) || skew > MAX_SKEW_SECONDS) { valid = false; rejectReason = 'stale or malformed signature timestamp'; signatureStatus = 'stale'; }
  else if (!safeEqual(String(j.computedSignature || ''), String(j.sigClaimed || ''))) { valid = false; rejectReason = 'bad signature'; signatureStatus = 'bad'; }
  else { signatureStatus = 'verified'; }
} else if (REQUIRE_SIGNATURE) {
  valid = false; rejectReason = 'missing X-Gumroad-Signature header'; signatureStatus = 'missing';
}

if (valid && !b.sale_id) { valid = false; rejectReason = 'payload has no sale_id'; signatureStatus = signatureStatus + '+malformed'; }

const resource = String(b.resource_name || 'sale');
const toBool = v => String(v).toLowerCase() === 'true';
const cents = Number.parseInt(b.price, 10);

return [{
  json: {
    valid,
    rejectReason,
    // Idempotency key. Gumroad delivers at-least-once and refunds reuse the sale_id,
    // so the key is resource_name + sale_id (never sale_id alone, never the signature).
    'Dedupe Key': `${resource}:${b.sale_id || 'unknown'}`,
    'Event': resource,
    'Sale ID': b.sale_id || '',
    'Event Time': b.sale_timestamp || j.receivedAt,
    'Product': b.product_name || '',
    'Product ID': b.product_id || '',
    'Buyer Email': b.email || '',
    'Buyer Name': b.full_name || '',
    // Gumroad sends USD cents regardless of listing currency.
    'Amount USD': Number.isFinite(cents) ? cents / 100 : null,
    'Listing Currency': b.currency || '',
    'Offer Code': b.offer_code || '',
    'Country': b.ip_country || '',
    'License Key': b.license_key || '',
    'Test': toBool(b.test),
    'Refunded Flag': toBool(b.refunded),
    'Retry Count': b.retry_count ? Number(b.retry_count) : 0,
    'Signature': signatureStatus,
    'Source': 'webhook',
    'Received At': j.receivedAt,
  },
}];
