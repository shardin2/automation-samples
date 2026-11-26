// Node: "Prep Signed Payload" (Code, run once for all items)
// Gumroad signs: HMAC-SHA256( secret, t + "." + rawBody ). We must hash the RAW bytes,
// not a re-encoded copy of the parsed form fields, so the Webhook node has rawBody enabled.
const item = $input.first();
const sigHeader = (item.json.headers && item.json.headers['x-gumroad-signature']) || '';
const parts = Object.fromEntries(
  sigHeader.split(',').map(p => p.trim().split('=')).filter(a => a.length >= 2).map(a => [a[0], a.slice(1).join('=')])
);
let raw = '';
try {
  const buf = await this.helpers.getBinaryDataBuffer(0, 'data');
  raw = buf.toString('utf8');
} catch (e) {
  raw = '';
}
return [{
  json: {
    body: item.json.body || {},
    receivedAt: new Date().toISOString(),
    sigHeaderPresent: sigHeader !== '',
    sigTimestamp: parts.t || '',
    sigClaimed: parts.v1 || '',
    rawBodyPresent: raw !== '',
    signedString: (parts.t || '') + '.' + raw,
  },
}];
