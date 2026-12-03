"""ICICIBOI monitor: one run checks due sources, records changes and writes the data feed.

Outputs (in data/):
  status.json   health of every source and of the run itself
  changes.json  detected changes to bank pages (newest first), with added/removed lines
  news.json     candidate business developments from news feeds (unverified)
  fi_news.json  headlines about tracked banks and NBFCs: results, rates, launches (unverified)
  rbi.json      RBI press releases, notifications and publications, routine items filtered out, tagged by topic
  research.json ICICI Bank Economic Research Desk reports (titles, summaries, PDF links)
  snapshots/    the latest cleaned text of each bank page (git history keeps every version)

Run:  python monitor/run.py [--force] [--sources path] [--data path]
"""
import argparse
import datetime as dt
import difflib
import hashlib
import html as htmllib
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.robotparser
import xml.etree.ElementTree as ET

import requests
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.dirname(__file__))
from extract import extract, similar  # noqa: E402

UA = "ICICIBOI-monitor/1.0 (public product-page and news monitoring; contact via GitHub repo)"
TIMEOUT = 30
PAUSE = 2.0           # seconds between requests to the same site
MAX_CHANGES = 400
NEWS_DAYS = 60
MIN_TEXT = 400        # below this, a page probably needs JavaScript or was blocked
NUM = re.compile(r"(?:₹|rs\.?|inr)?\s?\d[\d,]*(?:\.\d+)?\s?(?:%|lakh|crore|cr|x|times)?", re.I)
VOLATILE = re.compile(r"(©|copyright|\b\d{1,2}:\d{2}\b|last updated|session|cookie|loading|please wait)", re.I)


def now():
    return dt.datetime.now(dt.timezone.utc)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def save(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def due(rec, every_hours, force):
    if force or not rec or not rec.get("last_checked"):
        return True
    last = dt.datetime.strptime(rec["last_checked"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    return now() - last >= dt.timedelta(hours=every_hours) - dt.timedelta(minutes=20)


_robots = {}


def allowed(url):
    parts = urllib.parse.urlsplit(url)
    base = f"{parts.scheme}://{parts.netloc}"
    if parts.scheme == "file" or parts.hostname in ("localhost", "127.0.0.1"):
        return True
    if base not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = requests.get(base + "/robots.txt", headers={"User-Agent": UA}, timeout=15)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except requests.RequestException:
            rp.parse([])
        _robots[base] = rp
    return _robots[base].can_fetch(UA, url)


def get_feed(url, tries=2):
    """GET with one polite retry when a server says 'too many requests' or is briefly unavailable."""
    for i in range(tries):
        r = requests.get(url, headers={"User-Agent": UA}, timeout=TIMEOUT)
        if r.status_code not in (429, 503) or i == tries - 1:
            return r
        wait = r.headers.get("Retry-After", "")
        time.sleep(min(int(wait), 60) if wait.isdigit() else 20)
    return r


def clean_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg", "header", "footer", "nav", "form", "iframe"]):
        tag.decompose()
    lines, seen = [], set()
    for raw in soup.get_text("\n").splitlines():
        line = re.sub(r"\s+", " ", raw).strip()
        if len(line) < 3 or VOLATILE.search(line) or line in seen:
            continue
        seen.add(line)
        lines.append(line)
    return "\n".join(lines)


def render_with_browser(url):
    """Fallback for pages that need JavaScript. Returns HTML or None if Playwright isn't installed."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return None
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(user_agent=UA)
            pg.goto(url, timeout=60000, wait_until="networkidle")
            html = pg.content()
            b.close()
            return html
    except Exception as e:  # noqa: BLE001
        print("  browser fallback failed:", e)
        return None


def fetch_page(url):
    """Returns (text, http_status, method, error)."""
    if not allowed(url):
        return None, None, "robots", "Blocked by the site's robots.txt, so not collected"
    status, html, err = None, None, None
    try:
        r = requests.get(url, headers={"User-Agent": UA, "Accept-Language": "en-IN,en;q=0.9"}, timeout=TIMEOUT)
        status = r.status_code
        if "charset" not in r.headers.get("content-type", "").lower():
            r.encoding = r.apparent_encoding or "utf-8"
        if r.ok:
            html = r.text
        else:
            err = f"HTTP {r.status_code}"
    except requests.RequestException as e:
        err = type(e).__name__
    text = clean_text(html) if html else ""
    method = "http"
    if len(text) < MIN_TEXT and status not in (404, 410):
        rendered = render_with_browser(url)
        if rendered:
            t2 = clean_text(rendered)
            if len(t2) > len(text):
                text, method, err = t2, "browser", None
    if len(text) < MIN_TEXT and not err:
        err = "Page returned too little text (may need JavaScript or blocks automated access)"
    return (text or None), status, method, err


def numbers(lines):
    out = set()
    for ln in lines:
        for m in NUM.findall(ln):
            m = m.strip()
            if re.search(r"\d", m) and len(m) > 1:
                out.add(m)
    return out


def diff(old, new):
    a, b = old.splitlines(), new.splitlines()
    added, removed = [], []
    for op in difflib.ndiff(a, b):
        if op.startswith("+ "):
            added.append(op[2:])
        elif op.startswith("- "):
            removed.append(op[2:])
    na, nr = numbers(added), numbers(removed)
    figures = bool((na - nr) or (nr - na))
    severity = "pricing or limits" if figures else ("wording" if len(added) + len(removed) <= 4 else "content")
    return added[:40], removed[:40], sorted(na - nr)[:20], sorted(nr - na)[:20], severity


def check_pages(cfg, status, changes, data_dir, force):
    snapdir = os.path.join(data_dir, "snapshots")
    os.makedirs(snapdir, exist_ok=True)
    recs = {r["id"]: r for r in status.get("sources", [])}
    last_host = {}
    for src in cfg.get("pages", []):
        if not src.get("active", True):
            continue
        rec = recs.setdefault(src["id"], {"id": src["id"]})
        rec.update({"kind": "page", "bank": src["bank"], "name": src["name"], "url": src["url"], "every_hours": src["every_hours"]})
        if not due(rec, src["every_hours"], force):
            continue
        host = urllib.parse.urlsplit(src["url"]).netloc
        if host in last_host and time.time() - last_host[host] < PAUSE:
            time.sleep(PAUSE)
        print("page", src["id"], src["url"])
        text, code, method, err = fetch_page(src["url"])
        last_host[host] = time.time()
        rec["last_checked"] = iso(now())
        rec["http"] = code
        rec["method"] = method
        if not text or err:
            rec["ok"] = False
            rec["error"] = err or "No text"
            rec["consecutive_failures"] = rec.get("consecutive_failures", 0) + 1
            continue  # keep the last good snapshot; a failed fetch is not a change
        else:
            rec["ok"] = True
            rec["error"] = None
            rec["consecutive_failures"] = 0
            rec["last_ok"] = rec["last_checked"]
        h = hashlib.sha256(text.encode()).hexdigest()[:16]
        snap = os.path.join(snapdir, src["id"] + ".txt")
        old = open(snap, encoding="utf-8").read() if os.path.exists(snap) else None
        rec["chars"] = len(text)
        if old is None:
            changes.insert(0, {"source": src["id"], "bank": src["bank"], "name": src["name"], "url": src["url"],
                               "detected": rec["last_checked"], "kind": "first capture", "severity": "baseline",
                               "added": [], "removed": [], "fig_new": [], "fig_old": [], "verification": "baseline"})
            rec["last_changed"] = rec["last_checked"]
        elif rec.get("hash") != h and old != text:
            added, removed, fn, fo, sev = diff(old, text)
            if added or removed:
                changes.insert(0, {"source": src["id"], "bank": src["bank"], "name": src["name"], "url": src["url"],
                                   "detected": rec["last_checked"], "kind": "changed", "severity": sev,
                                   "added": added, "removed": removed, "fig_new": fn, "fig_old": fo,
                                   "verification": "needs review"})
                rec["last_changed"] = rec["last_checked"]
        rec["hash"] = h
        with open(snap, "w", encoding="utf-8") as f:
            f.write(text)
    status["sources"] = list(recs.values())


def check_news(cfg, status, news, force):
    recs = {r["id"]: r for r in status.get("sources", [])}
    cutoff = now() - dt.timedelta(days=NEWS_DAYS)
    news[:] = [n for n in news if n.get("published", "") >= iso(cutoff)[:10]]
    for src in cfg.get("news", []):
        if not src.get("active", True):
            continue
        rec = recs.setdefault(src["id"], {"id": src["id"]})
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": src["query"], "hl": "en-IN", "gl": "IN", "ceid": "IN:en"}) if not src.get("url") else src["url"]
        rec.update({"kind": "news", "bank": None, "state": src.get("state"), "name": "News: " + (src.get("state") or "tenders and orders"),
                    "url": url, "every_hours": src["every_hours"]})
        if not due(rec, src["every_hours"], force):
            continue
        print("news", src["id"])
        rec["last_checked"] = iso(now())
        try:
            r = get_feed(url)
            rec["http"] = r.status_code
            r.raise_for_status()
            root = ET.fromstring(r.content)
        except (requests.RequestException, ET.ParseError) as e:
            rec["ok"], rec["error"] = False, type(e).__name__
            rec["consecutive_failures"] = rec.get("consecutive_failures", 0) + 1
            continue
        found = new = 0
        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            desc = BeautifulSoup(item.findtext("description") or "", "html.parser").get_text(" ")
            pub = item.findtext("pubDate") or ""
            publisher = (item.find("source").text if item.find("source") is not None else "") or ""
            try:
                pdate = dt.datetime.strptime(pub[:25].strip(), "%a, %d %b %Y %H:%M:%S").date().isoformat()
            except ValueError:
                pdate = rec["last_checked"][:10]
            if pdate < iso(cutoff)[:10]:
                continue
            x = extract(title, desc, src.get("state"))
            if not x:
                continue
            found += 1
            dup = next((n for n in news if n["url"] == link or (similar(n["title"], title) >= 0.6)), None)
            if dup:
                if link != dup["url"] and publisher and publisher not in dup.get("also", []) and publisher != dup.get("publisher"):
                    dup.setdefault("also", []).append(publisher)
                continue
            new += 1
            nid = hashlib.sha1(link.encode()).hexdigest()[:12]
            news.append({"id": nid, "title": re.sub(r"\s+-\s+[^-]{2,60}$", "", title), "publisher": publisher, "url": link,
                         "published": pdate, "collected": rec["last_checked"], "verification": "unverified", **x})
        rec.update({"ok": True, "error": None, "consecutive_failures": 0, "last_ok": rec["last_checked"],
                    "items_matched": found, "items_new": new})
        if new:
            rec["last_changed"] = rec["last_checked"]
        time.sleep(3)
    news.sort(key=lambda n: (n["published"], n["collected"]), reverse=True)
    del news[600:]
    status["sources"] = list(recs.values())


def check_fi_news(cfg, status, fi_news, force):
    """Headlines about tracked banks and NBFCs. Kept apart from news.json, which holds business developments."""
    recs = {r["id"]: r for r in status.get("sources", [])}
    cutoff = now() - dt.timedelta(days=NEWS_DAYS)
    fi_news[:] = [n for n in fi_news if n.get("published", "") >= iso(cutoff)[:10]]
    for src in cfg.get("fi_news", []):
        if not src.get("active", True):
            continue
        rec = recs.setdefault(src["id"], {"id": src["id"]})
        url = "https://news.google.com/rss/search?" + urllib.parse.urlencode(
            {"q": src["query"], "hl": "en-IN", "gl": "IN", "ceid": "IN:en"})
        rec.update({"kind": "fi_news", "bank": src.get("inst"), "state": None, "name": "Institution news: " + src.get("inst", src["id"]),
                    "url": url, "every_hours": src["every_hours"]})
        if not due(rec, src["every_hours"], force):
            continue
        print("fi_news", src["id"])
        rec["last_checked"] = iso(now())
        must = re.compile(src.get("match", re.escape(src.get("inst", ""))), re.I)
        try:
            r = get_feed(url)
            rec["http"] = r.status_code
            r.raise_for_status()
            root = ET.fromstring(r.content)
        except (requests.RequestException, ET.ParseError) as e:
            rec["ok"], rec["error"] = False, type(e).__name__
            rec["consecutive_failures"] = rec.get("consecutive_failures", 0) + 1
            continue
        found = new = 0
        for item in root.iter("item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub = item.findtext("pubDate") or ""
            publisher = (item.find("source").text if item.find("source") is not None else "") or ""
            if not must.search(title):
                continue
            try:
                pdate = dt.datetime.strptime(pub[:25].strip(), "%a, %d %b %Y %H:%M:%S").date().isoformat()
            except ValueError:
                pdate = rec["last_checked"][:10]
            if pdate < iso(cutoff)[:10]:
                continue
            found += 1
            clean = re.sub(r"\s+-\s+[^-]{2,60}$", "", title)
            if any(n["url"] == link or similar(n["title"], clean) >= 0.6 for n in fi_news):
                continue
            new += 1
            fi_news.append({"id": hashlib.sha1(link.encode()).hexdigest()[:12], "inst": src.get("inst"), "title": clean,
                            "publisher": publisher, "url": link, "published": pdate, "collected": rec["last_checked"],
                            "verification": "unverified"})
        rec.update({"ok": True, "error": None, "consecutive_failures": 0, "last_ok": rec["last_checked"],
                    "items_matched": found, "items_new": new})
        if new:
            rec["last_changed"] = rec["last_checked"]
        time.sleep(3)
    fi_news.sort(key=lambda n: (n["published"], n["collected"]), reverse=True)
    del fi_news[300:]
    status["sources"] = list(recs.values())


# ---------- RBI watch ----------
RBI_ROUTINE = re.compile(
    r"money market operations|auction|treasury bill|t-bill|government stock|state government securities|"
    r"\bsdl\b|variable rate (reverse )?repo|\bvrrr?\b|\bomo\b|open market operation|underwriting|"
    r"extension of period|certificate of registration|directions under section 35a|"
    r"reserve money|money supply|weekly statistical supplement|lending and deposit rates of scheduled|"
    r"sovereign gold bond|premature redemption|cut-off|full auction result|tender|"
    r"ecb / fccb|ecb/fccb|\bfccb\b|issue of duplicate|withdrawal of", re.I)
RBI_PENALTY = re.compile(r"monetary penalty|imposes penalty|penalty on", re.I)
RBI_TAGS = [
    ("Rates and policy", r"monetary policy|policy repo|repo rate|\bmpc\b|statement on developmental|liquidity adjustment"),
    ("Selling and conduct", r"mis-?sell|responsible business conduct|consent|customer service|grievance|ombudsman|"
                            r"fair practice|\bkyc\b|know your customer|digital lending|dark pattern|recovery agent|"
                            r"charges|consumer protection|complaint"),
    ("Deposits and accounts", r"deposit|savings|current account|inoperative|unclaimed|nominat|cash reserve|\bcrr\b"),
    ("Lending", r"priority sector|\bmsme\b|micro, small|loan|credit|lending|collateral|gold|housing|agricultur|kisan|lead bank"),
    ("NBFCs and competitors", r"\bnbfc\b|non-banking|small finance bank|payments bank"),
    ("Payments and digital", r"\bupi\b|payment|card|neft|rtgs|electronic banking|fraud|cyber|digital"),
    ("Forex and trade", r"\bfema\b|foreign exchange|export|import|remittance|\blrs\b|external commercial|forex|rupee"),
    ("Data and reports", r"trend and progress|financial stability|annual report|bulletin|sectoral deployment|survey|"
                         r"handbook|report on|statistics|data on"),
]
RBI_KEEP_PENALTY = re.compile(r"hdfc|axis|kotak|state bank|\bsbi\b|indusind|yes bank|idfc|federal|karur|city union|"
                              r"tamilnad mercantile|south indian bank|csb|canara|indian bank|union bank|bank of baroda|"
                              r"punjab national|bank of india|idbi|bajaj finance|shriram|muthoot|manappuram|cholamandalam|"
                              r"tata capital|icici", re.I)
RBI_KEEP_DAYS = 120


def rbi_classify(title, text):
    """Return (keep, tags, why). Routine market operations and small penalties are dropped."""
    t = title + " " + text[:600]
    if RBI_PENALTY.search(title):
        return (bool(RBI_KEEP_PENALTY.search(title)), ["Penalty on a tracked institution"], "penalty")
    if RBI_ROUTINE.search(title):
        return (False, [], "routine")
    tags = [name for name, rx in RBI_TAGS if re.search(rx, t, re.I)]
    return (True, tags or ["Other"], "kept")


def check_rbi(cfg, status, rbi, force):
    recs = {r["id"]: r for r in status.get("sources", [])}
    cutoff = iso(now() - dt.timedelta(days=RBI_KEEP_DAYS))[:10]
    rbi[:] = [n for n in rbi if n.get("published", "") >= cutoff]
    for src in cfg.get("rbi", []):
        if not src.get("active", True):
            continue
        rec = recs.setdefault(src["id"], {"id": src["id"]})
        rec.update({"kind": "rbi", "bank": "RBI", "state": None, "name": "RBI: " + src["name"],
                    "url": src["url"], "every_hours": src["every_hours"]})
        if not due(rec, src["every_hours"], force):
            continue
        print("rbi", src["id"])
        rec["last_checked"] = iso(now())
        if not allowed(src["url"]):
            rec.update({"ok": False, "error": "robots.txt disallows"})
            continue
        try:
            r = get_feed(src["url"])
            rec["http"] = r.status_code
            r.raise_for_status()
            root = ET.fromstring(r.content)
        except (requests.RequestException, ET.ParseError) as e:
            rec["ok"], rec["error"] = False, type(e).__name__
            rec["consecutive_failures"] = rec.get("consecutive_failures", 0) + 1
            continue
        seen = kept = routine = new = 0
        for item in root.iter("item"):
            title = re.sub(r"\s+", " ", (item.findtext("title") or "")).strip()
            link = (item.findtext("link") or "").strip()
            if not title or not link:
                continue
            seen += 1
            text = re.sub(r"\s+", " ", BeautifulSoup(item.findtext("description") or "", "html.parser").get_text(" ")).strip()
            pub = (item.findtext("pubDate") or "").strip()
            try:
                pdate = dt.datetime.strptime(pub[:25].strip(), "%a, %d %b %Y %H:%M:%S").date().isoformat()
            except ValueError:
                pdate = rec["last_checked"][:10]
            if pdate < cutoff:
                continue
            keep, tags, why = rbi_classify(title, text)
            if not keep:
                routine += 1
                continue
            kept += 1
            if any(n["url"] == link for n in rbi):
                continue
            new += 1
            rbi.append({"id": hashlib.sha1(link.encode()).hexdigest()[:12], "feed": src["name"], "title": title,
                        "url": link, "published": pdate, "collected": rec["last_checked"],
                        "summary": text[:320], "tags": tags,
                        "draft": bool(re.search(r"\bdraft\b|comments", title, re.I)),
                        "source_tier": 1})
        rec.update({"ok": True, "error": None, "consecutive_failures": 0, "last_ok": rec["last_checked"],
                    "items_matched": kept, "items_new": new, "items_routine": routine, "items_seen": seen})
        if new:
            rec["last_changed"] = rec["last_checked"]
        time.sleep(PAUSE)
    rbi.sort(key=lambda n: (n["published"], n["collected"]), reverse=True)
    del rbi[300:]
    status["sources"] = list(recs.values())


# ---------- ICICI Bank Economic Research Desk ----------
def parse_research(html, base):
    """The reports page embeds a JSON array of report objects ({"title", "description", "pdfLink", "datetime", ...})."""
    # The list may sit in plain JSON, in an HTML attribute (&quot;-escaped) or inside a script string (\\"-escaped).
    variants = [html]
    unesc = htmllib.unescape(html)
    if unesc != html:
        variants.append(unesc)
    variants += [v.replace('\\"', '"').replace("\\/", "/") for v in list(variants) if '\\"title\\"' in v]
    for text in variants:
        out = _research_from(text, base)
        if out:
            return out
    return []


def _research_from(html, base):
    dec = json.JSONDecoder()
    out, pos = [], 0
    rx = re.compile(r'\{\s*"title"\s*:')
    while True:
        m = rx.search(html, pos)
        if not m:
            break
        i = m.start()
        try:
            obj, end = dec.raw_decode(html, i)
        except ValueError:
            pos = i + 9
            continue
        pos = end
        if not isinstance(obj, dict) or "datetime" not in obj:
            continue
        try:
            when = dt.datetime.strptime(obj["datetime"].strip(), "%d %b %y %I:%M %p")
        except (ValueError, AttributeError):
            continue
        link = obj.get("pdfLink") or ""
        if not link:
            link = next((v for v in obj.values() if isinstance(v, str) and v.lower().endswith(".pdf")), "")
        if not link:
            continue
        cat = (obj.get("tagTitle") or ["Report"])
        cat = cat[0] if isinstance(cat, list) and cat else "Report"
        desc = re.sub(r"\s+", " ", BeautifulSoup(obj.get("description") or "", "html.parser").get_text(" ")).strip()
        out.append({"id": hashlib.sha1(link.encode()).hexdigest()[:12], "title": (obj.get("title") or "").strip(),
                    "category": cat, "published": when.strftime("%Y-%m-%dT%H:%M"),
                    "summary": desc[:400], "url": urllib.parse.urljoin(base, link), "source_tier": 1})
    return out


def check_research(cfg, status, research, force):
    recs = {r["id"]: r for r in status.get("sources", [])}
    for src in cfg.get("research", []):
        if not src.get("active", True):
            continue
        rec = recs.setdefault(src["id"], {"id": src["id"]})
        rec.update({"kind": "research", "bank": "ICICI", "state": None, "name": src["name"],
                    "url": src["url"], "every_hours": src["every_hours"]})
        if not due(rec, src["every_hours"], force):
            continue
        print("research", src["id"])
        rec["last_checked"] = iso(now())
        if not allowed(src["url"]):
            rec.update({"ok": False, "error": "robots.txt disallows"})
            continue
        try:
            r = requests.get(src["url"], headers={"User-Agent": UA}, timeout=60)
            rec["http"] = r.status_code
            r.raise_for_status()
            items = parse_research(r.text, src["url"])
            method = "http"
            if not items:  # the list may be filled in by JavaScript
                rendered = render_with_browser(src["url"])
                if rendered:
                    items, method = parse_research(rendered, src["url"]), "browser"
        except requests.RequestException as e:
            rec["ok"], rec["error"] = False, type(e).__name__
            rec["consecutive_failures"] = rec.get("consecutive_failures", 0) + 1
            continue
        rec["method"] = method
        if not items:
            t = r.text
            hint = (f"pdfLink x{t.count('pdfLink')}, Morning Market Starter x{t.count('Morning Market Starter')}, "
                    f"&quot; x{t.count('&quot;')}, {len(t)//1024} KB")
            rec.update({"ok": False, "error": "no reports found (page layout may have changed; " + hint + ")"})
            rec["consecutive_failures"] = rec.get("consecutive_failures", 0) + 1
            continue
        known = {x["id"] for x in research}
        new = 0
        for it in items:
            if it["id"] not in known:
                it["collected"] = rec["last_checked"]
                research.append(it)
                known.add(it["id"])
                new += 1
        rec.update({"ok": True, "error": None, "consecutive_failures": 0, "last_ok": rec["last_checked"],
                    "items_matched": len(items), "items_new": new})
        if new:
            rec["last_changed"] = rec["last_checked"]
    research.sort(key=lambda n: n["published"], reverse=True)
    del research[250:]
    status["sources"] = list(recs.values())


def main():
    ap = argparse.ArgumentParser()
    here = os.path.dirname(os.path.abspath(__file__))
    ap.add_argument("--sources", default=os.path.join(here, "sources.json"))
    ap.add_argument("--data", default=os.path.join(here, "..", "data"))
    ap.add_argument("--force", action="store_true", help="check every source now, ignoring schedules")
    ap.add_argument("--only", choices=["pages", "news"], help="run just one part")
    a = ap.parse_args()
    os.makedirs(a.data, exist_ok=True)
    cfg = load(a.sources, {})
    status = load(os.path.join(a.data, "status.json"), {})
    changes = load(os.path.join(a.data, "changes.json"), [])
    news = load(os.path.join(a.data, "news.json"), [])
    fi_news = load(os.path.join(a.data, "fi_news.json"), [])
    rbi = load(os.path.join(a.data, "rbi.json"), [])
    research = load(os.path.join(a.data, "research.json"), [])
    started = now()
    active_ids = {s["id"] for s in cfg.get("pages", []) + cfg.get("news", []) + cfg.get("fi_news", [])
                  + cfg.get("rbi", []) + cfg.get("research", []) if s.get("active", True)}
    status["sources"] = [s for s in status.get("sources", []) if s["id"] in active_ids]
    if a.only != "news":
        check_pages(cfg, status, changes, a.data, a.force)
    if a.only != "pages":
        check_news(cfg, status, news, a.force)
        check_fi_news(cfg, status, fi_news, a.force)
        check_rbi(cfg, status, rbi, a.force)
        check_research(cfg, status, research, a.force)
    del changes[MAX_CHANGES:]
    srcs = status["sources"]
    status["run"] = {
        "started": iso(started), "finished": iso(now()),
        "seconds": round((now() - started).total_seconds()),
        "sources_total": len(srcs),
        "sources_ok": sum(1 for s in srcs if s.get("ok")),
        "sources_failing": [s["id"] for s in srcs if s.get("ok") is False],
        "needs_attention": [s["id"] for s in srcs if s.get("consecutive_failures", 0) >= 3],
        "runner": "github-actions" if os.environ.get("GITHUB_ACTIONS") else "local",
    }
    status["schema"] = 1
    save(os.path.join(a.data, "status.json"), status)
    save(os.path.join(a.data, "changes.json"), changes)
    save(os.path.join(a.data, "news.json"), news)
    save(os.path.join(a.data, "fi_news.json"), fi_news)
    save(os.path.join(a.data, "rbi.json"), rbi)
    save(os.path.join(a.data, "research.json"), research)
    r = status["run"]
    print(f"done in {r['seconds']}s: {r['sources_ok']}/{r['sources_total']} sources ok; "
          f"{len(changes)} change records; {len(news)} news items; {len(fi_news)} institution headlines; "
          f"{len(rbi)} RBI items; {len(research)} research reports")


if __name__ == "__main__":
    main()
