"""Run: python test_app.py  (no network)"""
import os, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
import app

test = b"""Snaptime,Fraud,Service,Dest. IP,Dest.Port,SVR. Hostname,Resolved IP,Dest. Asnum,Dest. Owner,Consume,Blocked Address
d,F,S,1.1.1.1,80,h,,1,o,1,1.1.1.1
d,F,S,1.1.1.1,80,h2,,1,o,1,1.1.1.1
d,F,S,104.17.3.81,80,h,38.47.185.38,1,o,1,38.47.185.38
d,F,S,2.2.2.2,443,h,,1,o,1,2.2.2.2
"""
bl = b"\xef\xbb\xbfIP Address,Port,Reason\n2.2.2.2,443,\n38.47.185.38,443,\n"
rows = app.build_rows(test, bl, "2026-12-01")
assert [r["blockedaddr"] for r in rows] == ["1.1.1.1:80", "38.47.185.38:80", "2.2.2.2:443"], rows  # dedupe + resolved IP wins
assert [r["blocked"] for r in rows] == ["NO", "NO", "YES"]  # port must match too
assert [r["status"] for r in rows] == ["pending", "pending", "skipped"]

page = '''<pre style="margin: 0 0 0 15px; text-transform: lowercase; white-space: pre-line; word-wrap: anywhere;">
 "ip":"1.1.1.1",\n "score":"85",\n "risk":"high",</pre>
<th>Hostname</th>\n<td>one.one</td>
<th>ISP Name</th>\n   <td><a href="x">AT&amp;T</a></td>
<th>Organization Name</th><td>n/a</td>
<th>Country Name</th><td>S&atilde;o Tom&eacute;</td>
<th>Server</th>\n<td><div class="risk yes">Yes</div></td>
<th>Tor Exit Node</th><td><div class="risk no">No</div></td>'''
r = app.parse_scamalytics(page)
assert r == {"risk": "high", "score": "85", "hostname": "one.one", "isp": "AT&T", "org": "n/a",
             "country": "São Tomé", "proxies": "Server"}, r

# AbuseIPDB + Shodan fields, with the HTTP calls stubbed
app.ABUSEIPDB_KEY = "k"
def fake_get(url, headers=None, missing=None, timeout=30):
    if "abuseipdb" in url:
        return {"data": {"abuseConfidenceScore": 0, "totalReports": 240, "usageType": "Content Delivery Network",
                         "domain": "google.com", "isWhitelisted": True}}
    if "securitytrails" in url:
        return {"current_dns": {"a": {"values": [{"ip": "8.8.8.8"}, {"ip": "8.8.4.4"}]}}}
    if "otx" in url:
        return {"passive_dns": [{"hostname": "old.example", "last": "2025-01-02T00:00:00"},
                                {"hostname": "new.example", "last": "2026-11-30T10:00:00"},
                                {"hostname": "old.example", "last": "2024-05-05T00:00:00"}]}
    return {"hostnames": ["dns.google", "a.example"], "tags": ["pqc"], "ports": [53, 443]}
app.get_json, real_get = fake_get, app.get_json
assert app.enrich("8.8.8.8") == {"abuse_score": 0, "abuse_reports": 240, "usage_type": "Content Delivery Network",
    "abuse_domain": "google.com", "abuse_listed": "YES", "shodan_hostnames": "dns.google,a.example",
    "shodan_tags": "pqc", "shodan_ports": "53,443", "otx_domains": "new.example,old.example", "otx_count": 2,
    "otx_last": "2026-11-30", "lookup_errors": None, "enriched": "done"}
def limited(url, headers=None, missing=None, timeout=30):
    if "abuseipdb" in url:
        raise app.urllib.error.HTTPError(url, 429, "Too Many Requests", {}, None)
    if "otx" in url or "securitytrails" in url:
        raise TimeoutError("The read operation timed out")
    return fake_get(url)
app.SECURITYTRAILS_KEY = "k"
st = app.enrich("8.8.8.8", "DNS.google")
assert (st["st_host"], st["st_ips"], st["st_match"]) == ("dns.google", "8.8.8.8,8.8.4.4", "YES"), st
assert app.enrich("1.2.3.4", "dns.google")["st_match"] == "NO"
assert "st_host" not in app.enrich("8.8.8.8", "10.0.0.1") and "st_host" not in app.enrich("8.8.8.8", "")  # not a hostname: no quota spent
app.get_json = limited
e = app.enrich("8.8.8.8")
assert e["lookup_errors"] == "AbuseIPDB: limit reached; OTX: timed out" and e["enriched"] == "error", e
assert e["shodan_tags"] == "pqc" and "abuse_score" not in e and "otx_count" not in e, e
assert app.enrich("8.8.8.8", "fresh.example")["lookup_errors"].endswith("SecurityTrails: timed out")
app.get_json = real_get
app.kick = lambda: None  # keep the rest offline
print("ok")

# login + verdict flow
c = app.app.test_client()
assert c.get("/").status_code == 302
assert c.get("/api/rows").status_code == 401
assert c.post("/login", data={"username": "admin", "password": "wrong"}).status_code == 401
assert c.post("/login", data={"username": "admin", "password": "P@ssw0rd123#!"}).status_code == 302
assert c.post("/login?next=//evil.com", data={"username": "admin", "password": "P@ssw0rd123#!"}).headers["Location"] == "/"
r = c.post("/upload", data={"testdata": (__import__("io").BytesIO(test), "testdatafilter20261201.csv"),
                            "blocklist": (__import__("io").BytesIO(bl), "blocklist-20261201.csv")})
assert r.json["rows"] == 3, r.json
ids = [x["id"] for x in c.get("/api/rows?verdict=awaiting").json["rows"]]
assert len(ids) == 2
assert c.post("/api/verdict", json={"ids": ids[:1], "verdict": "block"}).status_code == 200
assert c.get("/api/rows?verdict=awaiting").json["total"] == 1
assert "IP Address,Port,Reason" in c.get("/export?verdict=block&format=blocklist").data.decode()
# re-upload keeps the verdict
c.post("/upload", data={"testdata": (__import__("io").BytesIO(test), "testdatafilter20261201.csv"),
                        "blocklist": (__import__("io").BytesIO(bl), "blocklist-20261201.csv")})
assert c.get("/api/rows?verdict=block").json["total"] == 1
assert c.post("/api/password", json={"current": "nope", "new": "x" * 12}).status_code == 400
assert c.post("/api/password", json={"current": "P@ssw0rd123#!", "new": "NewPassword!1"}).status_code == 200
c.post("/logout")
assert c.post("/login", data={"username": "admin", "password": "NewPassword!1"}).status_code == 302
row = c.get("/api/rows?q=1.1.1.1").json["rows"][0]
assert row["snaptime"] == "d", row
with app.db() as d:
    assert d.execute("SELECT source_file FROM rows WHERE ip='1.1.1.1'").fetchone()[0] == "testdatafilter20261201.csv + blocklist-20261201.csv"
assert app.iso_snaptime("30/11/2026 03:11") == "2026-11-30 03:11"
wl = c.get("/api/rows?q=1.1.1.1").json["rows"][0]["id"]
assert c.post("/api/verdict", json={"ids": [wl], "verdict": "whitelist"}).status_code == 200
assert c.post("/api/reason", json={"id": wl, "reason": "  CDN   resolver "}).json["reason"] == "CDN resolver"
out = c.get("/export?format=whitelist").data.decode().splitlines()
assert out == ["IP,Port,Reason", "1.1.1.1,80,CDN resolver"], out
c.post("/api/reason", json={"id": wl, "reason": "=HYPERLINK(1)"})
assert "'=HYPERLINK(1)" in c.get("/export?format=whitelist").data.decode()
print("auth+verdict ok")
