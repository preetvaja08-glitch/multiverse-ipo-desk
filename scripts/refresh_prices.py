#!/usr/bin/env python3
"""
Daily price refresh for Multiverse IPO Desk.

Reads data/ipos.json, fetches daily closes for every listed IPO and for the
Nifty 50, and rewrites data/prices.json and data/ipo-desk.csv.

Safety rules (these are the point of the script):
  * Everything is fetched and checked in memory first. If ANY fetch fails or
    any check fails, the script prints why and exits with code 1 WITHOUT
    touching the data files, so the last good data stays in place.
  * A value that existed before is never replaced by a blank.
  * The new "last price" date can never be older than the one already saved.

Price source: Yahoo Finance chart API (a backup source; NSE blocks automated
access). It is labelled as such in prices.json and on the site.

Standard library only, so the GitHub Action needs no installs.
"""
import csv, json, sys, time, datetime as dt, urllib.request, urllib.error, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IPOS = os.path.join(ROOT, "data", "ipos.json")
PRICES = os.path.join(ROOT, "data", "prices.json")
CSV_OUT = os.path.join(ROOT, "data", "ipo-desk.csv")
UA = {"User-Agent": "Mozilla/5.0"}
NIFTY = "^NSEI"
SOURCE = "Yahoo Finance chart API (backup source: NSE blocks automated access). Daily closes, NSE listing (.NS); BSE (.BO) only where an IPO has no NSE symbol"


class Fail(Exception):
    pass


def fetch(symbol, start):
    """Return a sorted list of (YYYY-MM-DD, close) from `start` to today."""
    p1 = int(dt.datetime.combine(start, dt.time()).replace(tzinfo=dt.timezone.utc).timestamp())
    p2 = int(time.time()) + 86400
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.request.quote(symbol) + f"?period1={p1}&period2={p2}&interval=1d&events=history")
    last_err = None
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                d = json.load(r)
            res = d["chart"]["result"][0]
            ts = res.get("timestamp") or []
            closes = res["indicators"]["quote"][0].get("close") or []
            off = res["meta"].get("gmtoffset", 19800)
            rows = []
            for t, c in zip(ts, closes):
                if c is None:
                    continue
                day = dt.datetime.fromtimestamp(t + off, dt.timezone.utc).strftime("%Y-%m-%d")
                rows.append((day, round(float(c), 2)))
            # de-duplicate (Yahoo sometimes repeats the live bar)
            out = {}
            for day, c in rows:
                out[day] = c
            return sorted(out.items())
        except Exception as e:  # network, 429, bad JSON
            last_err = e
            time.sleep(3 * (attempt + 1))
    raise Fail(f"{symbol}: price fetch failed after retries ({last_err})")


def first_on_or_after(series, day):
    for d, c in series:
        if d >= day:
            return d, c
    return None


def last_before(series, day):
    prev = None
    for d, c in series:
        if d >= day:
            break
        prev = (d, c)
    return prev


def add_months(day, n):
    y, m, d = map(int, day.split("-"))
    m += n
    y += (m - 1) // 12
    m = (m - 1) % 12 + 1
    for dd in (d, 30, 29, 28):
        try:
            return dt.date(y, m, dd).isoformat()
        except ValueError:
            continue


def pct(a, b):
    return None if (a is None or b in (None, 0)) else round((a / b - 1) * 100, 2)


def main():
    db = json.load(open(IPOS))
    old = json.load(open(PRICES)) if os.path.exists(PRICES) else {"series": {}}
    old_series = old.get("series", {})
    today = dt.date.today().isoformat()

    listed = [i for i in db["ipos"] if i.get("listing_date") and i["listing_date"] <= today]
    first_listing = min(i["listing_date"] for i in listed)
    start = dt.date.fromisoformat(first_listing) - dt.timedelta(days=10)

    nifty = fetch(NIFTY, start)
    if len(nifty) < 50:
        raise Fail(f"Nifty series too short ({len(nifty)} rows)")
    nifty_last = nifty[-1]

    new_series, problems = {}, []
    for ipo in listed:
        sym = ipo.get("yahoo_symbol") or ((ipo.get("nse_symbol") + ".NS") if ipo.get("nse_symbol") else (str(ipo.get("bse_code")) + ".BO" if ipo.get("bse_code") else None))
        if not sym:
            problems.append(f"{ipo['id']}: no NSE symbol or BSE code in ipos.json")
            continue
        try:
            s = fetch(sym, dt.date.fromisoformat(ipo["listing_date"]) - dt.timedelta(days=5))
        except Fail as e:
            problems.append(str(e))
            continue
        s = [(d, c) for d, c in s if d >= ipo["listing_date"]]
        if not s:
            problems.append(f"{ipo['id']} ({sym}): no closes since listing")
            continue
        lst = ipo["listing_date"]
        base = last_before(nifty, lst)          # Nifty close the session before listing
        rec = {"symbol": sym, "first_close": {"date": s[0][0], "close": s[0][1]},
               "last": {"date": s[-1][0], "close": s[-1][1]},
               "nifty_base": {"date": base[0], "close": base[1]} if base else None,
               "nifty_last": {"date": nifty_last[0], "close": nifty_last[1]}}
        for key, n in (("m1", 1), ("m3", 3)):
            target = add_months(lst, n)
            hit = first_on_or_after(s, target)
            nh = first_on_or_after(nifty, target)
            rec[key] = {"date": hit[0], "close": hit[1]} if hit else None
            rec["nifty_" + key] = {"date": nh[0], "close": nh[1]} if nh else None
        # never blank-out good data
        prev = old_series.get(ipo["id"])
        if prev:
            if prev.get("last") and rec["last"]["date"] < prev["last"]["date"]:
                problems.append(f"{ipo['id']}: new last date {rec['last']['date']} is older than saved {prev['last']['date']}")
            for k in ("m1", "m3", "nifty_m1", "nifty_m3", "nifty_base"):
                if prev.get(k) and not rec.get(k):
                    problems.append(f"{ipo['id']}: {k} would go blank")
        if rec["last"]["close"] <= 0:
            problems.append(f"{ipo['id']}: non-positive price")
        new_series[ipo["id"]] = rec
        time.sleep(0.4)

    if problems:
        print("REFRESH FAILED, nothing written. Problems:")
        for p in problems:
            print("  -", p)
        sys.exit(1)

    out = {"as_of": today, "prices_as_of": nifty_last[0], "source": SOURCE,
           "nifty": {"symbol": NIFTY, "last": {"date": nifty_last[0], "close": nifty_last[1]}},
           "series": new_series}
    tmp = PRICES + ".tmp"
    json.dump(out, open(tmp, "w"), indent=1, ensure_ascii=False)
    os.replace(tmp, PRICES)
    write_csv(db, out)
    print(f"OK: {len(new_series)} IPOs refreshed, prices as of {nifty_last[0]}")


def write_csv(db, prices):
    cols = ["id", "company", "sector", "exchange", "listing_date", "nse_symbol", "bse_code",
            "issue_size_cr", "fresh_issue_cr", "ofs_cr", "price_band_low", "price_band_high", "issue_price",
            "mcap_at_issue_cr", "anchor_cr", "sub_overall_x", "sub_qib_x", "sub_nii_x", "sub_retail_x",
            "brlms", "listing_open_nse", "listing_close_nse", "listing_gain_close_pct",
            "price_1m", "return_1m_pct", "nifty_1m_pct", "price_3m", "return_3m_pct", "nifty_3m_pct",
            "current_price", "current_price_date", "return_since_issue_pct", "nifty_same_period_pct",
            "valuation_metric", "issuer_pe_at_upper_band", "peer_avg_pe_rhp", "valuation_source",
            "source_primary", "source_crosscheck", "rhp_url", "flags"]
    tmp = CSV_OUT + ".tmp"
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for i in db["ipos"]:
            p = prices["series"].get(i["id"], {})
            ip = i.get("issue_price")
            nb = (p.get("nifty_base") or {}).get("close")
            g = lambda k: (p.get(k) or {}).get("close")
            v = i.get("valuation") or {}
            sub = i.get("subscription") or {}
            w.writerow([
                i["id"], i["company"], i["sector"], i.get("exchange"), i.get("listing_date"), i.get("nse_symbol"), i.get("bse_code"),
                i.get("issue_size_cr"), i.get("fresh_issue_cr"), i.get("ofs_cr"), i.get("price_band_low"), i.get("price_band_high"), ip,
                i.get("mcap_at_issue_cr"), i.get("anchor_cr"), sub.get("overall"), sub.get("qib"), sub.get("nii"), sub.get("retail"),
                "; ".join(i.get("brlms") or []), i.get("listing_open_nse"), i.get("listing_close_nse"), pct(i.get("listing_close_nse"), ip),
                g("m1"), pct(g("m1"), ip), pct(g("nifty_m1"), nb), g("m3"), pct(g("m3"), ip), pct(g("nifty_m3"), nb),
                g("last"), (p.get("last") or {}).get("date"), pct(g("last"), ip), pct(g("nifty_last"), nb),
                v.get("metric"), v.get("issuer_pe_upper"), v.get("peer_avg_pe"), v.get("source"),
                (i.get("sources") or {}).get("primary"), (i.get("sources") or {}).get("crosscheck"), (i.get("sources") or {}).get("rhp"),
                "; ".join(i.get("flags") or [])])
    os.replace(tmp, CSV_OUT)


if __name__ == "__main__":
    try:
        main()
    except Fail as e:
        print("REFRESH FAILED, nothing written:", e)
        sys.exit(1)
