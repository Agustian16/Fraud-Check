# Fraud Threat Analytic - IP Fraud Check

A small web app for daily IP fraud validation. Upload the day's test data CSV and blocklist CSV, and the app:

1. Builds `IP:Port` for every row (Resolved IP, or Dest. IP when it is empty), removes duplicates, and marks the ones already on the blocklist.
2. Looks up every IP that is not on the blocklist yet, in file order (top of the CSV first):
   - **Scamalytics**: risk, score, proxy/VPN flags, ISP, organization, country.
   - **AbuseIPDB**: abuse score, report count, usage type, owner domain, "whitelisted" flag.
   - **Shodan InternetDB**: hostnames seen on the IP.
   - **AlienVault OTX**: passive DNS, the domains that resolved to the IP.
   - **SecurityTrails**: whether the hostname seen in the traffic still points to the IP.
3. Shows everything in one searchable table, with history across days, so you can see which day an IP was validated.
4. Lets you whitelist an IP:Port, add a reason, and export the whitelist as CSV (`IP,Port,Reason`).

When a source hits its free quota or fails, its cell says why (for example "AbuseIPDB limit reached"). Use **Retry** in the summary row once the quota resets.

## Requirements

- Docker with Docker Compose v2 (`docker compose version`).
- Outbound HTTPS from the server to scamalytics.com, api.abuseipdb.com, internetdb.shodan.io, otx.alienvault.com and api.securitytrails.com.
- About 3 GB of free disk for the image build.

## How to deploy

1. Get the code on the server:

   ```bash
   git clone https://github.com/Agustian16/Fraud-Check.git
   cd Fraud-Check
   ```

2. Create the `.env` file with your API keys. It must exist even if you leave every key empty:

   ```bash
   cp .env.example .env      # Windows PowerShell: Copy-Item .env.example .env
   ```

   Then open `.env` and fill in `ABUSEIPDB_KEY`, `OTX_KEY` and `SECURITYTRAILS_KEY`. A source without a key is skipped. Never commit `.env`; it is already in `.gitignore`.

3. Build and start the container:

   ```bash
   docker compose up -d --build
   ```

4. Open `http://<server-ip>:8000` and sign in:

   - Username: `admin`
   - Password: `P@ssw0rd123#!`

   **Change the password right away:** account icon (top right) > **Change password**. The first-run password is set by `ADMIN_PASSWORD` in `docker-compose.yml` and is only used when the database is created.

5. Click **Upload data**, choose `testdatafilter<YYYYMMDD>.csv` and `blocklist-<YYYYMMDD>.csv`. The date is read from the test data file name. Lookups run in the background and the table fills in as they finish.

### Update to a new version

```bash
git pull
docker compose up -d --build
```

Data is kept in `./data/ipcheck.db` on the host, so it survives rebuilds. New columns are added to the database automatically.

### Operate

| Task | Command |
|---|---|
| See logs | `docker compose logs -f` |
| Stop | `docker compose down` |
| Back up the data | copy `./data/ipcheck.db` while the container is stopped |
| Change the port | edit `ports` in `docker-compose.yml`, for example `"8080:8000"` |

## Settings

Set in `docker-compose.yml` (`environment`) or `.env`:

| Variable | Default | What it does |
|---|---|---|
| `ADMIN_PASSWORD` | `P@ssw0rd123#!` | First-run password for `admin` |
| `WORKERS` | `4` | IPs looked up in parallel |
| `ABUSEIPDB_KEY` | empty | AbuseIPDB API key (free: 1,000 checks/day) |
| `OTX_KEY` | empty | AlienVault OTX key (works without one, but with a low rate limit) |
| `SECURITYTRAILS_KEY` | empty | SecurityTrails key (free: 50 lookups/month) |

## Free quota notes

- **AbuseIPDB** allows 1,000 checks a day. Each IP is checked once per uploaded day.
- **SecurityTrails** allows 50 lookups a month, and the free plan has no IP-to-domain search. The app looks up the hostname from the CSV instead, and reuses the answer for the same hostname on later days.
- **OTX** without a key is slow (20 s or more per IP) and often rate-limited. A free key helps.

## Run the self-test (no network)

```bash
pip install flask
python test_app.py
```

## Keyboard shortcuts

`J`/`K` move between rows, `W` whitelist, `U` clear the verdict, `R` edit the reason, `X` select, `/` search.
