import csv, datetime, functools, html, io, json, os, re, secrets, sqlite3, threading, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from flask import Flask, Response, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

DB = os.environ.get("DB_PATH", "data/ipcheck.db")
WORKERS = int(os.environ.get("WORKERS", "4"))
ADMIN_USER = "admin"
DEFAULT_PASSWORD = os.environ.get("ADMIN_PASSWORD", "P@ssw0rd123#!")
ABUSEIPDB_KEY = os.environ.get("ABUSEIPDB_KEY", "")
SECURITYTRAILS_KEY = os.environ.get("SECURITYTRAILS_KEY", "")
OTX_KEY = os.environ.get("OTX_KEY", "")  # optional: OTX answers without a key, a key raises its rate limit
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
PROXY_TYPES = ["Anonymizing VPN", "Tor Exit Node", "Server", "Public Proxy", "Web Proxy", "Search Engine Robot"]
VERDICTS = ("block", "whitelist")

# Columns the UI can sort by; also what /api/rows returns.
COLS = ["id", "check_date", "blockedaddr", "ip", "port", "blocked", "verdict", "verdict_at", "reason", "risk", "score", "proxies",
        "hostname", "isp", "org", "country", "fraud", "service", "svr_hostname", "dest_owner", "snaptime", "status",
        "abuse_score", "abuse_reports", "usage_type", "abuse_domain", "abuse_listed", "shodan_hostnames", "shodan_tags", "shodan_ports",
        "otx_domains", "otx_count", "otx_last", "st_host", "st_ips", "st_match", "lookup_errors"]
SEARCH = ["blockedaddr", "check_date", "reason", "risk", "proxies", "hostname", "isp", "org", "country", "svr_hostname", "dest_owner",
          "usage_type", "abuse_domain", "shodan_hostnames", "shodan_tags", "otx_domains"]
# AbuseIPDB and Shodan InternetDB fields; NULL = not fetched yet.
ENRICH = {"abuse_score": "INTEGER", "abuse_reports": "INTEGER", "usage_type": "TEXT", "abuse_domain": "TEXT", "abuse_listed": "TEXT",
          "shodan_hostnames": "TEXT", "shodan_tags": "TEXT", "shodan_ports": "TEXT",
          "otx_domains": "TEXT", "otx_count": "INTEGER", "otx_last": "TEXT",
          "st_host": "TEXT", "st_ips": "TEXT", "st_match": "TEXT", "lookup_errors": "TEXT", "enriched": "TEXT"}
RISK_ORDER = "CASE risk WHEN 'very high' THEN 5 WHEN 'high' THEN 4 WHEN 'medium' THEN 3 WHEN 'low' THEN 2 WHEN 'error' THEN 1 ELSE 0 END"

app = Flask(__name__)
app.config.update(MAX_CONTENT_LENGTH=100 * 1024 * 1024, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True)
run_lock = threading.Lock()
failed = {}  # ip -> (count, first_failure_ts); ponytail: in-memory, resets on restart


def db():
    c = sqlite3.connect(DB, timeout=30)
    c.row_factory = sqlite3.Row
    return c


def init_db():
    os.makedirs(os.path.dirname(DB) or ".", exist_ok=True)
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS rows(
          id INTEGER PRIMARY KEY, check_date TEXT, snaptime TEXT, fraud TEXT, service TEXT,
          dest_ip TEXT, port TEXT, svr_hostname TEXT, resolved_ip TEXT, dest_owner TEXT, consume TEXT,
          blockedaddr TEXT, ip TEXT, blocked TEXT, status TEXT,
          risk TEXT, score TEXT, hostname TEXT, proxies TEXT, isp TEXT, org TEXT, country TEXT,
          verdict TEXT, verdict_at TEXT, source_file TEXT, reason TEXT,
          UNIQUE(check_date, blockedaddr));
        CREATE INDEX IF NOT EXISTS ix_ip ON rows(ip);
        CREATE INDEX IF NOT EXISTS ix_status ON rows(status);
        CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT);
        """)
        have = {r[1] for r in c.execute("PRAGMA table_info(rows)")}
        # databases created before these columns existed
        for col, kind in {"verdict": "TEXT", "verdict_at": "TEXT", "source_file": "TEXT", "reason": "TEXT", **ENRICH}.items():
            if col not in have:
                c.execute(f"ALTER TABLE rows ADD COLUMN {col} {kind}")
        if "enriched" in have and not have >= set(ENRICH):  # a lookup source was added: look up enriched rows again
            c.execute("UPDATE rows SET enriched=NULL WHERE enriched IS NOT NULL")
        c.execute("INSERT OR IGNORE INTO settings VALUES('password_hash', ?)", (generate_password_hash(DEFAULT_PASSWORD),))
        c.execute("INSERT OR IGNORE INTO settings VALUES('secret_key', ?)", (secrets.token_hex(32),))
        app.secret_key = c.execute("SELECT value FROM settings WHERE key='secret_key'").fetchone()[0]


def setting(key):
    with db() as c:
        return c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()[0]


# ---------- auth ----------

def login_required(view):
    @functools.wraps(view)
    def wrapped(*a, **kw):
        if session.get("user") != ADMIN_USER:
            if request.path.startswith("/api/") or request.method != "GET":
                return jsonify(error="Signed out. Reload the page and sign in again."), 401
            return redirect(url_for("login", next=request.full_path if request.query_string else request.path))
        return view(*a, **kw)
    return wrapped


def too_many_failures(addr):
    count, since = failed.get(addr, (0, 0))
    if time.time() - since > 300:
        failed.pop(addr, None)
        return False
    return count >= 5


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    addr = request.remote_addr or "?"
    if request.method == "POST":
        if too_many_failures(addr):
            error = "Too many failed attempts. Wait 5 minutes and try again."
        elif (request.form.get("username") == ADMIN_USER
              and check_password_hash(setting("password_hash"), request.form.get("password", ""))):
            failed.pop(addr, None)
            session.clear()
            session["user"] = ADMIN_USER
            nxt = request.args.get("next", "/")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else "/")
        else:
            count, since = failed.get(addr, (0, time.time()))
            failed[addr] = (count + 1, since)
            error = "Username or password is wrong."
    return render_template("login.html", error=error, username=request.form.get("username", "")), (401 if error else 200)


@app.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.post("/api/password")
@login_required
def change_password():
    data = request.get_json(silent=True) or {}
    if not check_password_hash(setting("password_hash"), data.get("current", "")):
        return jsonify(error="Current password is wrong.", field="current"), 400
    new = data.get("new", "")
    if len(new) < 10:
        return jsonify(error="New password needs at least 10 characters.", field="new"), 400
    with db() as c:
        c.execute("UPDATE settings SET value=? WHERE key='password_hash'", (generate_password_hash(new),))
    return jsonify(ok=True)


# ---------- daily processing ----------

def read_csv(data):
    return csv.DictReader(io.StringIO(data.decode("utf-8-sig", errors="replace")))


def iso_snaptime(value):
    """30/11/2026 03:11 -> 2026-11-30 03:11; anything else is kept as given."""
    try:
        return datetime.datetime.strptime((value or "").strip(), "%d/%m/%Y %H:%M").strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return value


def build_rows(test_bytes, blocklist_bytes, check_date, source_file=None):
    """Same steps as the Excel sheet: L = IP:port (Resolved IP, else Dest. IP), M = in blocklist?, then dedupe on L."""
    blocklist = {f"{r['IP Address'].strip()}:{r['Port'].strip()}" for r in read_csv(blocklist_bytes) if r.get("IP Address")}
    out, seen = [], set()
    for r in read_csv(test_bytes):
        ip = (r.get("Resolved IP") or "").strip() or (r.get("Dest. IP") or "").strip()
        if not ip:
            continue
        key = f"{ip}:{(r.get('Dest.Port') or '').strip()}"
        if key in seen:
            continue
        seen.add(key)
        blocked = "YES" if key in blocklist else "NO"
        out.append({
            "check_date": check_date, "snaptime": iso_snaptime(r.get("Snaptime")), "source_file": source_file, "fraud": r.get("Fraud"), "service": r.get("Service"),
            "dest_ip": r.get("Dest. IP"), "port": r.get("Dest.Port"), "svr_hostname": r.get("SVR. Hostname"),
            "resolved_ip": r.get("Resolved IP"), "dest_owner": r.get("Dest. Owner"), "consume": r.get("Consume"),
            "blockedaddr": key, "ip": ip, "blocked": blocked,
            # Already on the blocklist -> no need to validate again.
            "status": "skipped" if blocked == "YES" else "pending",
        })
    return out


def _grab(pattern, text):
    m = re.search(pattern, text, re.S)
    return html.unescape(m.group(1).strip()) if m else None


def parse_scamalytics(page):
    pre = _grab(r'<pre style="margin: 0 0 0 15px;[^"]*">(.*?)</pre>', page) or ""
    risk = _grab(r'"risk":"([^"]*)"', pre)
    if risk is None:
        raise ValueError("risk block not found (rate-limited or page changed)")
    proxies = [p for p in PROXY_TYPES
               if re.search(rf'<th>{re.escape(p)}</th>\s*<td><div class="risk yes">Yes</div></td>', page)]
    return {
        "risk": risk, "score": _grab(r'"score":"([^"]*)"', pre) or "-",
        "hostname": _grab(r"<th>Hostname</th>\s*<td>(.*?)</td>", page) or "Unknown",
        "isp": _grab(r"<th>ISP Name</th>\s*<td><a[^>]*>(.*?)</a></td>", page) or "Unknown",
        "org": _grab(r"<th>Organization Name</th>\s*<td>(.*?)</td>", page) or "Unknown",
        "country": _grab(r"<th>Country Name</th>\s*<td>(.*?)</td>", page) or "Unknown",
        "proxies": ",".join(proxies) or "No Proxies",
    }


def get_json(url, headers=None, missing=None, timeout=30):
    """GET a JSON API; `missing` is returned on 404 (Shodan answers 404 for IPs it has never seen)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.load(resp)
    except urllib.error.HTTPError as e:
        if e.code == 404 and missing is not None:
            return missing
        raise


def why(e):
    """Short reason a lookup failed, shown in the table."""
    if isinstance(e, urllib.error.HTTPError):
        return "limit reached" if e.code == 429 else "key rejected" if e.code in (401, 403) else f"HTTP {e.code}"
    return "timed out" if "timed out" in str(e) else "failed"


def otx_summary(records):
    """Unique hostnames, most recently seen first; the newest sighting date."""
    records = sorted(records, key=lambda r: r.get("last") or "", reverse=True)
    names = list(dict.fromkeys(r["hostname"] for r in records if r.get("hostname")))
    return {"otx_domains": ",".join(names[:50]), "otx_count": len(names),
            "otx_last": (records[0].get("last") or "")[:10] if records else ""}


HOSTNAME = re.compile(r"^(?=.*[a-z])[a-z0-9-]+(\.[a-z0-9-]+)*\.[a-z]{2,}$", re.I)


def securitytrails(ip, host):
    """Does the hostname seen in the traffic still point at this IP? Free plan: 50 domain lookups a month."""
    with db() as c:  # ponytail: a hostname is looked up once and reused, to spare the monthly quota
        known = c.execute("SELECT st_ips FROM rows WHERE st_host=? AND st_ips IS NOT NULL LIMIT 1", (host,)).fetchone()
    if known:
        ips = known[0]
    else:
        d = get_json(f"https://api.securitytrails.com/v1/domain/{urllib.parse.quote(host)}",
                     {"APIKEY": SECURITYTRAILS_KEY}, missing={})
        ips = ",".join(v["ip"] for v in ((d.get("current_dns") or {}).get("a") or {}).get("values") or [] if v.get("ip"))
    return {"st_host": host, "st_ips": ips, "st_match": "YES" if ip in ips.split(",") else "NO"}


def enrich(ip, host=None):
    """AbuseIPDB (owner, reports), Shodan InternetDB (hostnames, tags, ports), AlienVault OTX (passive DNS),
    SecurityTrails (does the seen hostname resolve to this IP).
    A source that fails or hits its limit leaves its fields empty and says why in lookup_errors."""
    out, errors = {}, []
    q = urllib.parse.quote(ip)
    if ABUSEIPDB_KEY:
        try:
            qs = urllib.parse.urlencode({"ipAddress": ip, "maxAgeInDays": 90})
            d = get_json(f"https://api.abuseipdb.com/api/v2/check?{qs}", {"Key": ABUSEIPDB_KEY})["data"]
            out.update(abuse_score=d.get("abuseConfidenceScore"), abuse_reports=d.get("totalReports"),
                       usage_type=d.get("usageType") or "", abuse_domain=d.get("domain") or "",
                       abuse_listed="YES" if d.get("isWhitelisted") else "NO")
        except Exception as e:
            errors.append(f"AbuseIPDB: {why(e)}")
    try:
        d = get_json(f"https://internetdb.shodan.io/{q}", missing={})
        out.update(shodan_hostnames=",".join(d.get("hostnames") or []), shodan_tags=",".join(d.get("tags") or []),
                   shodan_ports=",".join(str(p) for p in d.get("ports") or []))
    except Exception as e:
        errors.append(f"Shodan: {why(e)}")
    try:
        d = get_json(f"https://otx.alienvault.com/api/v1/indicators/IPv4/{q}/passive_dns",
                     {"X-OTX-API-KEY": OTX_KEY} if OTX_KEY else None, timeout=90)  # OTX can take 20s+ per IP
        out.update(otx_summary(d.get("passive_dns") or []))
    except Exception as e:
        errors.append(f"OTX: {why(e)}")
    if SECURITYTRAILS_KEY and host and HOSTNAME.match(host):
        try:
            out.update(securitytrails(ip, host.lower()))
        except Exception as e:
            errors.append(f"SecurityTrails: {why(e)}")
    out["lookup_errors"] = "; ".join(errors) or None
    out["enriched"] = "error" if errors else "done"
    return out


def check_ip(ip):
    with db() as c:
        pending = c.execute("SELECT 1 FROM rows WHERE ip=? AND status='pending'", (ip,)).fetchone()
        host = c.execute("SELECT svr_hostname FROM rows WHERE ip=? AND status!='skipped' AND svr_hostname!='' "
                         "ORDER BY id LIMIT 1", (ip,)).fetchone()
    extra = enrich(ip, host and host[0].strip())
    with db() as c:
        c.execute(f"UPDATE rows SET {', '.join(f'{k}=:{k}' for k in extra)} WHERE ip=:ip AND status!='skipped' "
                  "AND (enriched IS NULL OR enriched='error')", {**extra, "ip": ip})
    if not pending:
        return
    try:
        req = urllib.request.Request(f"https://scamalytics.com/ip/{ip}", headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            res = parse_scamalytics(resp.read().decode("utf-8", errors="replace"))
        res["status"] = "done"
    except Exception as e:
        res = {"risk": "error", "score": "-", "hostname": str(e)[:200], "isp": None, "org": None,
               "country": None, "proxies": None, "status": "error"}
    with db() as c:
        c.execute("""UPDATE rows SET risk=:risk, score=:score, hostname=:hostname, isp=:isp, org=:org,
                     country=:country, proxies=:proxies, status=:status
                     WHERE ip=:ip AND status='pending'""", {**res, "ip": ip})


def run_pending():
    # ponytail: one in-process runner; run gunicorn with a single worker so it stays the only one.
    if not run_lock.acquire(blocking=False):
        return
    try:
        while True:
            with db() as c:
                # In file order (top of the CSV first), so if a free quota runs out it is the bottom rows that miss out.
                ips = [r[0] for r in c.execute("SELECT ip FROM rows WHERE status='pending' "
                                               "OR (status IN ('done','error') AND enriched IS NULL) GROUP BY ip ORDER BY MIN(id)")]
            if not ips:
                return
            with ThreadPoolExecutor(WORKERS) as ex:
                list(ex.map(check_ip, ips))
    finally:
        run_lock.release()


def kick():
    threading.Thread(target=run_pending, daemon=True).start()


# ---------- pages & API ----------

@app.get("/")
@login_required
def index():
    return render_template("index.html")


@app.post("/upload")
@login_required
def upload():
    test, blocklist = request.files.get("testdata"), request.files.get("blocklist")
    if not test or not blocklist or not test.filename or not blocklist.filename:
        return jsonify(error="Choose both files: the test data CSV and the blocklist CSV."), 400
    check_date = request.form.get("check_date", "").strip()
    if not check_date:
        m = re.search(r"(20\d{2})(\d{2})(\d{2})", test.filename or "")
        check_date = f"{m[1]}-{m[2]}-{m[3]}" if m else datetime.date.today().isoformat()
    try:
        datetime.date.fromisoformat(check_date)
        rows = build_rows(test.read(), blocklist.read(), check_date,
                          f"{os.path.basename(test.filename)} + {os.path.basename(blocklist.filename)}")
    except (ValueError, KeyError) as e:
        return jsonify(error=f"Could not read the files ({e}). Check that the column headers match the usual export."), 400
    if not rows:
        return jsonify(error="The test data file has no rows with a Dest. IP."), 400
    with db() as c:
        # Re-uploading a day replaces that day, but keeps verdicts already given to the same IP:Port.
        kept = {r[0]: (r[1], r[2], r[3]) for r in c.execute(
            "SELECT blockedaddr, verdict, verdict_at, reason FROM rows WHERE check_date=? "
            "AND (verdict IS NOT NULL OR reason IS NOT NULL)", (check_date,))}
        for r in rows:
            r["verdict"], r["verdict_at"], r["reason"] = kept.get(r["blockedaddr"], (None, None, None))
        c.execute("DELETE FROM rows WHERE check_date=?", (check_date,))
        keys = list(rows[0])
        c.executemany(f"INSERT INTO rows({','.join(keys)}) VALUES({','.join(':' + k for k in keys)})", rows)
    kick()
    return jsonify(check_date=check_date, rows=len(rows), to_check=sum(r["status"] == "pending" for r in rows))


@app.get("/api/batches")
@login_required
def batches():
    with db() as c:
        rs = c.execute("""SELECT check_date, COUNT(*) total, SUM(blocked='YES') on_blocklist,
            SUM(status='pending' OR (status!='skipped' AND enriched IS NULL)) pending,
            SUM(status='error' OR enriched='error') errors,
            SUM(blocked='NO' AND verdict IS NULL) awaiting,
            SUM(verdict='block') block, SUM(verdict='whitelist') whitelist
            FROM rows GROUP BY check_date ORDER BY check_date DESC""").fetchall()
    return jsonify([dict(r) for r in rs])


@app.post("/api/retry")
@login_required
def retry():
    with db() as c:
        day = (request.args.get("date", ""),) * 2
        n = c.execute("UPDATE rows SET status='pending' WHERE status='error' AND (?='' OR check_date=?)", day).rowcount
        c.execute("UPDATE rows SET enriched=NULL WHERE enriched='error' AND (?='' OR check_date=?)", day)
    kick()
    return jsonify(requeued=n)


@app.post("/api/verdict")
@login_required
def set_verdict():
    data = request.get_json(silent=True) or {}
    verdict = data.get("verdict")
    ids = [int(i) for i in data.get("ids", []) if str(i).isdigit()]
    if verdict not in VERDICTS + (None,) or not ids:
        return jsonify(error="Unknown verdict."), 400
    at = datetime.datetime.now().isoformat(timespec="seconds") if verdict else None
    with db() as c:
        c.execute(f"UPDATE rows SET verdict=?, verdict_at=? WHERE id IN ({','.join('?' * len(ids))})", [verdict, at, *ids])
    return jsonify(ok=True, verdict=verdict, verdict_at=at)


@app.post("/api/reason")
@login_required
def set_reason():
    data = request.get_json(silent=True) or {}
    reason = " ".join(str(data.get("reason") or "").split())[:300] or None
    if not str(data.get("id", "")).isdigit():
        return jsonify(error="Unknown row."), 400
    with db() as c:
        c.execute("UPDATE rows SET reason=? WHERE id=?", (reason, int(data["id"])))
    return jsonify(ok=True, reason=reason)


def cell(value):
    """Keep typed text from running as a spreadsheet formula when the CSV is opened in Excel."""
    value = "" if value is None else str(value)
    return "'" + value if value[:1] in ("=", "+", "-", "@") else value


def filtered(args):
    where, params = [], []
    for col in ("check_date", "blocked", "risk", "status"):
        if args.get(col):
            where.append(f"{col}=?")
            params.append(args[col])
    v = args.get("verdict")
    if v == "awaiting":
        where.append("blocked='NO' AND verdict IS NULL")
    elif v in VERDICTS:
        where.append("verdict=?")
        params.append(v)
    q = args.get("q", "").strip()
    if q:
        where.append("(" + " OR ".join(f"{c} LIKE ?" for c in SEARCH) + ")")
        params += [f"%{q}%"] * len(SEARCH)
    return (" WHERE " + " AND ".join(where)) if where else "", params


@app.get("/api/rows")
@login_required
def rows_api():
    a = request.args
    where, params = filtered(a)
    sort = a.get("sort", "risk")
    order = RISK_ORDER if sort == "risk" else sort if sort in COLS else "check_date"
    direction = "ASC" if a.get("dir") == "asc" else "DESC"
    size = max(1, min(int(a.get("size", 50) or 50), 500))
    page = max(0, int(a.get("page", 0) or 0))
    with db() as c:
        n = c.execute("SELECT COUNT(*) FROM rows" + where, params).fetchone()[0]
        data = c.execute(f"SELECT {','.join(COLS)} FROM rows{where} ORDER BY {order} {direction}, check_date DESC, id "
                         "LIMIT ? OFFSET ?", params + [size, page * size]).fetchall()
    return jsonify(total=n, page=page, size=size, rows=[dict(r) for r in data])


@app.get("/export")
@login_required
def export():
    fmt = request.args.get("format")
    args = request.args.to_dict()
    if fmt in ("blocklist", "whitelist"):
        args["verdict"] = "block" if fmt == "blocklist" else "whitelist"
    where, params = filtered(args)
    buf = io.StringIO()
    stamp = request.args.get("check_date") or "all"
    with db() as c:
        rs = c.execute(f"SELECT * FROM rows{where} ORDER BY check_date DESC, id", params).fetchall()
    if fmt == "blocklist":
        # Same layout as the daily blocklist file, ready to merge into it.
        w = csv.writer(buf)
        w.writerow(["IP Address", "Port", "Reason"])
        for r in rs:
            w.writerow([r["ip"], r["port"], cell(r["reason"] or f"{r['fraud']} {r['check_date']} risk {r['risk']} ({r['score']})")])
        name = f"blocklist-additions-{stamp}.csv"
    elif fmt == "whitelist":
        w = csv.writer(buf)
        w.writerow(["IP", "Port", "Reason"])
        for r in rs:
            w.writerow([r["ip"], r["port"], cell(r["reason"])])
        name = f"whitelist-{stamp}.csv"
    else:
        w = csv.writer(buf, delimiter=";")
        # Same layout as checkip4.sh output, plus date, blocklist flag and verdict.
        w.writerow(["Date", "IP:Port", "IP", "On blocklist", "Verdict", "Verdict at", "Reason", "Hostname", "Risk", "Proxies",
                    "Owner", "Organization", "Country", "AbuseIPDB score", "AbuseIPDB reports", "Usage type", "Domain",
                    "AbuseIPDB whitelisted", "Shodan hostnames", "Shodan tags", "Open ports",
                    "OTX domains", "OTX domain count", "OTX last seen", "SecurityTrails hostname",
                    "SecurityTrails A records", "Hostname points to this IP", "Lookup errors"])
        for r in rs:
            risk = "Already blocked" if r["status"] == "skipped" else f"{r['risk']} ({r['score']})"
            w.writerow([r["check_date"], r["blockedaddr"], r["ip"], r["blocked"], r["verdict"] or "", r["verdict_at"] or "",
                        cell(r["reason"]), r["hostname"], risk, r["proxies"], r["isp"], r["org"], r["country"],
                        r["abuse_score"], r["abuse_reports"], r["usage_type"], r["abuse_domain"], r["abuse_listed"],
                        r["shodan_hostnames"], r["shodan_tags"], r["shodan_ports"],
                        r["otx_domains"], r["otx_count"], r["otx_last"], r["st_host"], r["st_ips"], r["st_match"],
                        r["lookup_errors"]])
        name = f"ipcheck-{stamp}.csv"
    return Response(buf.getvalue(), mimetype="text/csv", headers={"Content-Disposition": f"attachment; filename={name}"})


init_db()
kick()  # resume anything left pending by a restart

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
