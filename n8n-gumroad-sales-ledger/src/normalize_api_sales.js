// Node: "Normalize API Sales" (Code, run once for all items) in the nightly reconcile workflow.
// Input: pages from GET https://api.gumroad.com/v2/sales (each item is one page: { sales: [...] }).
// Output: one Airtable record per sale event; refunded sales also get a `refund:` row so the
// ledger matches what the webhook workflow would have written.
const out = [];
const nowIso = new Date().toISOString();
for (const page of $input.all()) {
  const sales = (page.json && page.json.sales) || [];
  for (const s of sales) {
    const id = s.sale_id || s.id;
    if (!id) continue;
    const cents = Number.parseInt(s.price, 10);
    const base = {
      'Sale ID': id,
      'Product': s.product_name || '',
      'Product ID': s.product_id || '',
      'Buyer Email': s.email || '',
      'Buyer Name': s.full_name || '',
      'Amount USD': Number.isFinite(cents) ? cents / 100 : null,
      'Listing Currency': s.currency || '',
      'Offer Code': s.offer_code || '',
      'Country': s.country || '',
      'License Key': s.license_key || '',
      'Test': false,
      'Retry Count': 0,
      'Signature': 'api',
      'Source': 'reconcile',
      'Received At': nowIso,
    };
    out.push({ json: { ...base, 'Dedupe Key': `sale:${id}`, 'Event': 'sale', 'Event Time': s.created_at || s.timestamp || nowIso, 'Refunded Flag': false } });
    if (s.refunded === true || s.refunded === 'true') {
      out.push({ json: { ...base, 'Dedupe Key': `refund:${id}`, 'Event': 'refund', 'Event Time': nowIso, 'Refunded Flag': true } });
    }
  }
}
return out;
