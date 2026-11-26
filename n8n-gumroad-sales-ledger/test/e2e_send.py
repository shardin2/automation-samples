import hmac,hashlib,time,urllib.parse,urllib.request,sys
URL="http://localhost:5679/webhook/e2e-gumroad-ping"
def send(label, fields, secret="test-secret", ts=None, sign=True):
    raw=urllib.parse.urlencode(fields).encode()
    ts=str(ts or int(time.time()))
    h={"Content-Type":"application/x-www-form-urlencoded"}
    if sign: h["X-Gumroad-Signature"]=f"t={ts},v1="+hmac.new(secret.encode(),ts.encode()+b"."+raw,hashlib.sha256).hexdigest()
    r=urllib.request.urlopen(urllib.request.Request(URL,raw,h),timeout=10)
    print(label,"->HTTP",r.status)
base={"seller_id":"s1","product_id":"p1","product_name":"E2E Product","email":"b@example.com","price":"1900","currency":"usd","sale_id":"E2E1","sale_timestamp":"2026-11-26T10:00:00Z","resource_name":"sale","test":"false","refunded":"false"}
send("valid sale",base)
send("valid sale retried",base)
send("refund",{**base,"resource_name":"refund","refunded":"true"})
send("bad signature",base,secret="wrong")
send("unsigned",base,sign=False)
send("stale",base,ts=int(time.time())-4000)
