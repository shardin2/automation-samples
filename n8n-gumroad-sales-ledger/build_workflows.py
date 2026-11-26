#!/usr/bin/env python3
"""Generates the importable n8n workflow JSON files from src/*.js (so code stays testable)."""
import json, os, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
js = lambda n: open(os.path.join(HERE, "src", n)).read()
def nid(seed): return str(uuid.uuid5(uuid.NAMESPACE_URL, "sales-ledger/" + seed))

AIRTABLE_COLS = ["Dedupe Key","Event","Sale ID","Event Time","Product","Product ID","Buyer Email","Buyer Name",
                 "Amount USD","Listing Currency","Offer Code","Country","License Key","Test","Refunded Flag",
                 "Retry Count","Signature","Source","Received At"]

def airtable_upsert(name, pos, seed):
    return {
        "parameters": {
            "operation": "upsert",
            "base": {"__rl": True, "mode": "id", "value": "appREPLACEWITHBAS"},
            "table": {"__rl": True, "mode": "name", "value": "Sales Ledger"},
            "columns": {
                "mappingMode": "defineBelow",
                "value": {c: "={{ $json['%s'] }}" % c for c in AIRTABLE_COLS},
                "matchingColumns": ["Dedupe Key"],
                "schema": [],
            },
            "options": {},
        },
        "id": nid(seed), "name": name, "type": "n8n-nodes-base.airtable", "typeVersion": 2.1, "position": pos,
        "retryOnFail": True, "maxTries": 4, "waitBetweenTries": 3000,
        "credentials": {"airtableTokenApi": {"id": "REPLACE", "name": "Airtable Personal Access Token"}},
    }

def slack(name, pos, seed, text_expr):
    return {
        "parameters": {
            "select": "channel",
            "channelId": {"__rl": True, "mode": "name", "value": "#sales"},
            "text": text_expr,
            "otherOptions": {},
        },
        "id": nid(seed), "name": name, "type": "n8n-nodes-base.slack", "typeVersion": 2.3, "position": pos,
        "credentials": {"slackApi": {"id": "REPLACE", "name": "Slack"}},
    }

def note(text, pos, w=420, h=220, color=4):
    return {"parameters": {"content": text, "height": h, "width": w, "color": color},
            "id": nid("note" + text[:20]), "name": "Note " + text[:18].strip(), "type": "n8n-nodes-base.stickyNote",
            "typeVersion": 1, "position": pos}

def conn(*pairs):
    c = {}
    for src, dst, out in pairs:
        c.setdefault(src, {"main": []})
        while len(c[src]["main"]) <= out: c[src]["main"].append([])
        c[src]["main"][out].append({"node": dst, "type": "main", "index": 0})
    return c

# ------------------------------------------------------------------ 1. webhook receiver
w1_nodes = [
    {"parameters": {"httpMethod": "POST", "path": "gumroad-ping", "responseMode": "onReceived",
                    "options": {"rawBody": True}},
     "id": nid("wh"), "name": "Gumroad Ping", "type": "n8n-nodes-base.webhook", "typeVersion": 2,
     "position": [0, 200], "webhookId": nid("whid")},
    {"parameters": {"jsCode": js("prep_signed_payload.js")},
     "id": nid("prep"), "name": "Prep Signed Payload", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [220, 200]},
    {"parameters": {"action": "hmac", "type": "SHA256", "value": "={{ $json.signedString }}",
                    "dataPropertyName": "computedSignature", "secret": "REPLACE_WITH_GUMROAD_SIGNING_SECRET",
                    "encoding": "hex"},
     "id": nid("hmac"), "name": "Compute HMAC", "type": "n8n-nodes-base.crypto", "typeVersion": 1, "position": [440, 200]},
    {"parameters": {"jsCode": js("verify_and_normalize.js")},
     "id": nid("ver"), "name": "Verify & Normalize", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [660, 200]},
    {"parameters": {"conditions": {"options": {"caseSensitive": True, "leftValue": "", "typeValidation": "strict", "version": 2},
                                   "conditions": [{"id": nid("c1"), "leftValue": "={{ $json.valid }}",
                                                   "rightValue": "", "operator": {"type": "boolean", "operation": "true", "singleValue": True}}],
                                   "combinator": "and"}, "options": {}},
     "id": nid("if"), "name": "Valid?", "type": "n8n-nodes-base.if", "typeVersion": 2.2, "position": [880, 200]},
    airtable_upsert("Upsert Ledger Row", [1100, 100], "at1"),
    slack("Notify Sales Channel", [1320, 100], "sl1",
          "={{ ($('Verify & Normalize').item.json.Test ? '[TEST] ' : '') + ($('Verify & Normalize').item.json.Event === 'refund' ? ':money_with_wings: Refund' : ':moneybag: Sale') + ': ' + $('Verify & Normalize').item.json.Product + ' for $' + $('Verify & Normalize').item.json['Amount USD'] + ' (' + $('Verify & Normalize').item.json['Buyer Email'] + ')' }}"),
    {"parameters": {"errorMessage": "={{ 'Rejected Gumroad ping: ' + $json.rejectReason }}"},
     "id": nid("stop"), "name": "Reject Ping", "type": "n8n-nodes-base.stopAndError", "typeVersion": 1, "position": [1100, 320]},
    note("**What this does**\nGumroad Ping -> verify signature -> idempotent upsert into Airtable -> Slack alert.\n\n- Responds 200 immediately (Gumroad allows 5s).\n- Dedupes on `resource_name:sale_id` (at-least-once delivery; refunds reuse sale_id).\n- Bad/missing signature -> Reject Ping -> error workflow alerts you.\n- Nightly reconcile workflow backfills anything dropped.", [0, -80], 520, 230),
]
w1 = {
    "name": "Gumroad Ping -> Airtable Sales Ledger",
    "nodes": w1_nodes,
    "connections": conn(("Gumroad Ping","Prep Signed Payload",0),("Prep Signed Payload","Compute HMAC",0),
                        ("Compute HMAC","Verify & Normalize",0),("Verify & Normalize","Valid?",0),
                        ("Valid?","Upsert Ledger Row",0),("Valid?","Reject Ping",1),
                        ("Upsert Ledger Row","Notify Sales Channel",0)),
    "settings": {"executionOrder": "v1", "saveDataErrorExecution": "all", "saveDataSuccessExecution": "all"},
    "active": False, "pinData": {}, "tags": [],
}

# ------------------------------------------------------------------ 2. nightly reconcile
w2_nodes = [
    {"parameters": {"rule": {"interval": [{"field": "days", "triggerAtHour": 3, "triggerAtMinute": 15}]}},
     "id": nid("sch"), "name": "Nightly 03:15", "type": "n8n-nodes-base.scheduleTrigger", "typeVersion": 1.2, "position": [0, 200]},
    {"parameters": {"method": "GET", "url": "https://api.gumroad.com/v2/sales",
                    "authentication": "genericCredentialType", "genericAuthType": "httpQueryAuth",
                    "sendQuery": True,
                    "queryParameters": {"parameters": [{"name": "after", "value": "={{ $now.minus({days: 3}).toFormat('yyyy-MM-dd') }}"}]},
                    "options": {"pagination": {"pagination": {"paginationMode": "responseContainsNextURL",
                                                              "nextURL": "={{ $response.body.next_page_url ? 'https://api.gumroad.com' + $response.body.next_page_url : '' }}",
                                                              "paginationCompleteWhen": "other",
                                                              "completeExpression": "={{ !$response.body.next_page_url }}",
                                                              "limitPagesFetched": True, "maxRequests": 20}}}},
     "id": nid("http"), "name": "Fetch Last 3 Days of Sales", "type": "n8n-nodes-base.httpRequest", "typeVersion": 4.2, "position": [220, 200],
     "retryOnFail": True, "maxTries": 4, "waitBetweenTries": 5000,
     "credentials": {"httpQueryAuth": {"id": "REPLACE", "name": "Gumroad access_token (query param named access_token)"}}},
    {"parameters": {"jsCode": js("normalize_api_sales.js")},
     "id": nid("norm"), "name": "Normalize API Sales", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [440, 200]},
    airtable_upsert("Upsert Ledger Row", [660, 200], "at2"),
    note("**Safety net**\nGumroad can drop pings after retries run out. This re-reads the last 3 days from the API and upserts the same keys, so the ledger self-heals and double-delivery never creates duplicates.\n\nCredential: Header/Query Auth with query param `access_token` = your Gumroad application access token.", [0, -60], 520, 200),
]
w2 = {
    "name": "Gumroad Nightly Reconcile",
    "nodes": w2_nodes,
    "connections": conn(("Nightly 03:15","Fetch Last 3 Days of Sales",0),("Fetch Last 3 Days of Sales","Normalize API Sales",0),
                        ("Normalize API Sales","Upsert Ledger Row",0)),
    "settings": {"executionOrder": "v1"}, "active": False, "pinData": {}, "tags": [],
}

# ------------------------------------------------------------------ 3. error handler
w3_nodes = [
    {"parameters": {}, "id": nid("err"), "name": "Error Trigger", "type": "n8n-nodes-base.errorTrigger", "typeVersion": 1, "position": [0, 0]},
    {"parameters": {"jsCode": js("format_error.js")}, "id": nid("fmt"), "name": "Format Alert", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [220, 0]},
    slack("Send Alert", [440, 0], "sl3", "={{ $json.text }}"),
]
w3 = {
    "name": "Error Handler -> Slack",
    "nodes": w3_nodes,
    "connections": conn(("Error Trigger","Format Alert",0),("Format Alert","Send Alert",0)),
    "settings": {"executionOrder": "v1"}, "active": False, "pinData": {}, "tags": [],
}

os.makedirs(os.path.join(HERE, "workflows"), exist_ok=True)
for fn, wf in [("1-gumroad-ping-to-airtable.json", w1), ("2-gumroad-nightly-reconcile.json", w2), ("3-error-handler-slack.json", w3)]:
    wf["id"] = nid(fn)[:16].replace("-", "")
    json.dump(wf, open(os.path.join(HERE, "workflows", fn), "w"), indent=2)
    print("wrote", fn, len(wf["nodes"]), "nodes")
