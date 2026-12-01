# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users
One security/fraud analyst, working alone, signed in as a single `admin` account. Each day they validate the destination IPs seen in fraud traffic (HTTP Injector, SSH Tunnel) and decide which go on the blocklist and which are legitimate.

## Product Purpose
Replaces a manual daily routine: Excel formulas (IP:Port join, VLOOKUP against the blocklist, remove duplicates) followed by running `checkip4.sh` against Scamalytics. The analyst uploads two CSVs, the app does the join, dedupe, blocklist match and reputation lookup, and keeps every day's result. Success: the daily check takes minutes, and when a validation turns out wrong, the analyst can find on which day an IP was validated and what was decided.

## Operating Context
- Daily inputs: `testdatafilter<YYYYMMDD>.csv` (Snaptime, Fraud, Service, Dest. IP, Dest.Port, SVR. Hostname, Resolved IP, Dest. Asnum, Dest. Owner, Consume, Blocked Address) and `blocklist-<YYYYMMDD>.csv` (IP Address, Port, Reason). Both change every day.
- Volume per day: ~2,400 rows → ~170 unique IP:Port → ~140 IPs to look up.
- Runs as a Docker container on an internal host; desktop browser use.

## Capabilities and Constraints
- IP:Port = Resolved IP if present, else Dest. IP, joined with Dest.Port. Blocked = IP:Port present in that day's blocklist. Dedupe on IP:Port per day.
- Only rows not already on the blocklist are looked up on Scamalytics (scraped HTML; can rate-limit or change format).
- Verdict (Blocklist / Whitelist) is decided per day per IP:Port; it does not carry over to other days, because the inputs change daily.
- History is searchable across all days; export to CSV.
- Single admin login; password changeable.

## Brand Commitments
Interface language: English. No brand assets exist.

## Evidence on Hand
Sample inputs: `testdatafilter20261201.csv`, `blocklist-20261201.csv`. Reference script: `checkip4.sh` (Downloads).

## Product Principles
- The day's decision queue comes first: what still needs a verdict is never more than one glance away.
- Every value shown is traceable to its day and source file.
- Faster than the Excel routine it replaces, or it has failed.
