# -*- coding: utf-8 -*-
"""The radar edition: Sonal's 18-Dec-2026 format, shared by RK and Westbury.

    harvest (code)  ->  one Claude call (writes + checks)  ->  validate (code)
                    ->  render (code)  ->  send  ->  bank sent stories

Code owns every guarantee: what was collected, which links may appear, the
countdown numbers, the layout and the dedup memory. The model only chooses
and writes. Shared files (identical in both repos): radar.py, sources.py,
radar_render.py. Each repo's main.py only names its edition.

Env:
  ANTHROPIC_API_KEY, NEWSLETTER_RECIPIENTS, GITHUB_TOKEN (see history.py)
  RADAR_MODEL        default claude-sonnet-5-5
  TEST_TO            send ONLY to this address, "[TEST]" subject, no history save
  RADAR_DRY_RUN=1    write edition_<ed>.json/.html locally, send nothing
"""
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

import anthropic
import requests

import history as hist
import radar_render
from sources import DATES, EDITIONS, RSS, RSS_KEYWORDS

MODEL = os.getenv("RADAR_MODEL", "claude-sonnet-5-5")
MCP_URL = "https://valuecart-email-mcp-production.up.railway.app/mcp/valuecart2026"
IST = timezone(timedelta(hours=5, minutes=30))
FRESH_DAYS = 7          # Sonal: nothing older than 7 days
NO_REPEAT_DAYS = 14     # Sonal: nothing sent in the last 14 days (the code filter is the 180-day archive)
PER_QUERY = 8
MAX_SEARCHES = 12       # web searches the writer may run to read/check stories
IMPACTS = ["government", "direct competition", "indirect competition", "market"]


# ---------------------------------------------------------------------------
# 1. Harvest
# ---------------------------------------------------------------------------

def _google_news(q):
    """Google News RSS search: free, no key. Serper ran out of credit (Dec 2026)."""
    r = requests.get("https://news.google.com/rss/search",
                     params={"q": f"{q} when:{FRESH_DAYS}d", "hl": "en-IN", "gl": "IN", "ceid": "IN:en"},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=20)
    r.raise_for_status()
    out = []
    for it in ET.fromstring(r.content).iter("item"):
        src = it.find("source")
        sname = (src.text or "") if src is not None else ""
        title = (it.findtext("title") or "").strip()
        if sname and title.endswith(" - " + sname):
            title = title[: -len(sname) - 3]
        try:
            d = parsedate_to_datetime(it.findtext("pubDate") or "").strftime("%d %b")
        except Exception:
            d = ""
        out.append({"title": title, "url": (it.findtext("link") or "").strip(),
                    "date": d, "source": sname, "snippet": ""})
    return out[:PER_QUERY]


def _rss(name, url):
    r = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0"})
    r.raise_for_status()
    cutoff = datetime.now(timezone.utc) - timedelta(days=FRESH_DAYS)
    out = []
    for it in ET.fromstring(r.content).iter("item"):
        title = (it.findtext("title") or "").strip()
        desc = re.sub(r"<[^>]+>", " ", it.findtext("description") or "")
        desc = re.sub(r"\s+", " ", desc).strip()[:300]
        try:
            when = parsedate_to_datetime(it.findtext("pubDate") or "")
            if when.tzinfo is None:
                when = when.replace(tzinfo=timezone.utc)
        except Exception:
            continue  # can't prove it's fresh
        if when < cutoff:
            continue
        if not any(k in f"{title} {desc}".lower() for k in RSS_KEYWORDS):
            continue
        out.append({"title": title, "url": (it.findtext("link") or "").strip(),
                    "date": when.strftime("%d %b"), "source": name, "snippet": desc})
    return out


def harvest(ed_key, sent_urls, sent_keys):
    """Candidate items not already sent. Failures are printed, never swallowed."""
    items, failures = {}, []

    def add(n, tag):
        u = n.get("url", "")
        if not u or hist.normalize_url(u) in sent_urls or hist.normalize_headline(n["title"]) in sent_keys:
            return
        it = items.setdefault(hist.normalize_url(u), {**n, "tags": []})
        if tag not in it["tags"]:
            it["tags"].append(tag)

    for q, biz, impact in EDITIONS[ed_key]["queries"]:
        try:
            for n in _google_news(q):
                add(n, f"{biz}/{impact}")
        except Exception as e:
            failures.append(f"search '{q}': {e}")
        time.sleep(1.0)  # Google News 429s without a pause
    for name, url in RSS.items():
        try:
            for n in _rss(name, url):
                add(n, f"rss/{name}")
        except Exception as e:
            failures.append(f"rss {name}: {e}")
    for f in failures:
        print(f"  [harvest] FAIL {f}")
    return list(items.values()), failures


# ---------------------------------------------------------------------------
# 2. Write (one Claude call)
# ---------------------------------------------------------------------------

def _edition_tool(cfg):
    item = {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "ref": {"type": "integer", "description": "The [number] of the harvested item this is based on, or -1 if it comes only from your own web search."},
            "url": {"type": "string", "description": "The publisher's article URL exactly as your web search returned it, if you read the story there; otherwise an empty string."},
            "source": {"type": "string", "description": "Just the publication and date, e.g. 'Business Standard, 25 Dec'. Nothing else."},
            "title": {"type": "string", "description": "Headline in plain words, under 12 words."},
            "business": {"type": "string", "enum": cfg["businesses"]},
            "impact": {"type": "string", "enum": IMPACTS},
            "happened": {"type": "string", "description": "What happened: facts only, with the date, numbers and who said it."},
            "means": {"type": "string", "description": "What it means for this business specifically."},
            "todo": {"type": "string", "description": "What to do: name the team and the action, or say 'No action' and what to watch."},
            "sure": {"type": "string", "description": "How sure, in at most 8 words, e.g. 'Confirmed rule', 'Company claim, not audited', 'Proposal only'."},
        },
        "required": ["ref", "url", "source", "title", "business", "impact", "happened", "means", "todo", "sure"],
    }
    return {
        "name": "submit_edition",
        "description": "Publish today's edition. Call it once, at the end. The template renders and sends it.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "subject_hook": {"type": "string", "description": "The top one or two stories in under 12 words, for the subject line."},
                "brief": {"type": "array", "items": {"type": "string"}, "description": "Exactly 3 one-sentence points: the most important things today."},
                "sections": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "additionalProperties": False,
                        "properties": {
                            "label": {"type": "string", "enum": cfg["sections"]},
                            "items": {"type": "array", "items": item},
                        },
                        "required": ["label", "items"],
                    },
                },
                "left_out": {"type": "array", "items": {"type": "string"}, "description": "3-6 notable items you did NOT include, each with the reason in a few words."},
            },
            "required": ["subject_hook", "brief", "sections", "left_out"],
        },
    }


def _prompt(cfg, ed_key, items, recent, today):
    dates = "\n".join(f"- {d}: {label}" for d, label in DATES[ed_key]
                      if d >= today.isoformat()) or "- none"
    sent = "\n".join(f"- {t}" for t in recent) or "- none"
    lines = []
    for i, it in enumerate(items):
        lines.append(f"[{i}] {it['title']} ({it['source']}, {it['date']}) tags: {', '.join(it['tags'][:3])}")
        if it.get("snippet"):
            lines.append(f"     {it['snippet'][:220]}")
    example = _EXAMPLE_ITEM_WB if ed_key == "wb" else _EXAMPLE_ITEM_RK
    return f"""Today is {today.strftime('%A, %d %B %Y')} (India). Write today's {cfg['brand']} ({cfg['scope']}).

WHO READS IT
{cfg['context']}

WHAT GOES IN
An item goes in only if it changes our costs, sales or compliance, takes effect soon or has a date,
and someone in the business can act on it. Prefer 5-9 strong items over a full list. A section may be
empty: leave it out. There is no "quiet today" list of companies with no news.
- Fresh: the event happened in the last {FRESH_DAYS} days. An older event goes in only if something new happened to it this week.
- No repeats: do not include anything already sent in the last {NO_REPEAT_DAYS} days (list below), even from a different outlet, unless there is a real new development; then say what is new.
- Sections: {', '.join(cfg['sections'])}. Government items first.

HOW TO WRITE EACH ITEM (four lines)
- What happened: only facts you have read in the article or in your web search, with dates and numbers. Never guess a number, date or name. If a detail isn't confirmed, leave it out or say it is unconfirmed.
- What it means: for THIS business, not the industry in general.
- What to do: name a team and a concrete action, or "No action" plus what to watch.
- How sure: the strength of the evidence (confirmed rule / company claim / report / proposal / estimate).
Each line is 1-3 short sentences, about 60 words at most; a busy owner reads an item in 15 seconds.
Give only the facts that matter to the action, not every detail you found. No hype, no jargon, no "significant", "landscape", "amid".

CHECK BEFORE YOU WRITE
The harvest below has headlines only. Before writing an item, use web search to read what the story actually
says (up to {MAX_SEARCHES} searches: spend them on the items you will include). If search can't confirm the story,
drop it into left_out. You may add a story you found only through search (ref -1) if it passes every rule.

DATES COMING UP (the template prints the countdown itself; don't write day counts in items)
{dates}

ALREADY SENT IN THE LAST {NO_REPEAT_DAYS} DAYS
{sent}

HARVEST ({len(items)} items, already filtered against everything sent before)
{chr(10).join(lines)}

FORMAT EXAMPLE (from an old edition: copy the style, never the facts)
{example}

When done, call submit_edition once. Put in left_out the notable stories you skipped and why
(e.g. "older than 7 days", "already sent 28 Dec", "no effect on our stores")."""


_EXAMPLE_ITEM_RK = json.dumps({
    "title": "Flipkart Minutes passes 1,300 dark stores, orders up 4x",
    "business": "RKW", "impact": "direct competition",
    "happened": "In a year-end email to staff (25 Dec), Flipkart's interim CEO said Minutes orders grew about 4x in 2026, with more than 1,300 micro-fulfilment centres in 150+ cities, and transacting sellers up 51%.",
    "means": "Flipkart Minutes is now a fourth rival of real scale against Amazon Now, alongside Blinkit, Zepto and Instamart. The 51% rise in sellers suggests brands RKW buys from may be supplying Minutes directly.",
    "todo": "RKW: ask Amazon for Amazon Now's 2027 store and city plan, and check which of RKW's top 50 brands now list on Flipkart Minutes.",
    "sure": "Company claim (internal email), not audited",
    "source": "Business Standard, 25 Dec"}, ensure_ascii=False, indent=1)

_EXAMPLE_ITEM_WB = json.dumps({
    "title": "Nike arrives on Myntra's 30-minute M-Now",
    "business": "Westbury", "impact": "direct competition",
    "happened": "Nike marked its debut on M-Now, Myntra's delivery service promising orders in about 30 minutes, with an outdoor campaign in Mumbai and Delhi (22 Dec). The reports don't say who supplies the Nike stock.",
    "means": "Myntra now has a fast lane for Nike. If Westbury isn't supplying it, Nike shoppers in those cities can get Nike faster from someone else's stock on a marketplace where Westbury sells.",
    "todo": "Westbury Myntra team: find out who supplies Nike on M-Now, and what it takes to place Westbury's Nike stock in M-Now locations.",
    "sure": "Brand campaign; who supplies it is unconfirmed",
    "source": "afaqs, 22 Dec"}, ensure_ascii=False, indent=1)


def _result_urls(block):
    """URLs a web_search_tool_result block returned (dict or SDK object)."""
    d = block if isinstance(block, dict) else block.model_dump()
    content = d.get("content")
    if not isinstance(content, list):  # an error object, not results
        return []
    return [r.get("url", "") for r in content if isinstance(r, dict) and r.get("url")]


def write(cfg, prompt):
    """Run the writer. Returns (edition_input, search_urls, usage_log)."""
    client = anthropic.Anthropic()
    tool = _edition_tool(cfg)
    tools = [{"type": "web_search_20260318", "name": "web_search", "max_uses": MAX_SEARCHES,
              "user_location": {"type": "approximate", "country": "IN"}}, tool]
    system = (f"You write {cfg['brand']}, a daily radar for the owners of the business described. "
              "Accuracy beats coverage: a wrong fact costs more than a missed story.")
    messages = [{"role": "user", "content": prompt}]
    search_urls, usage = set(), []
    for _turn in range(6):
        with client.beta.messages.stream(
            model=MODEL, max_tokens=32000, system=system, tools=tools, messages=messages,
            output_config={"effort": "high"},
            betas=["server-side-fallback-2026-07-01"],
            extra_body={"fallbacks": "default"},
        ) as stream:
            resp = stream.get_final_message()
        u = resp.usage
        usage.append({"in": u.input_tokens, "out": u.output_tokens,
                      "searches": getattr(getattr(u, "server_tool_use", None), "web_search_requests", 0) or 0})
        print(f"  [writer] stop={resp.stop_reason} model={resp.model} in={u.input_tokens} out={u.output_tokens}")
        for b in resp.content:
            if b.type == "web_search_tool_result":
                search_urls.update(_result_urls(b))
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason == "pause_turn":
            continue
        if resp.stop_reason == "tool_use":
            calls = [b for b in resp.content if b.type == "tool_use" and b.name == "submit_edition"]
            if calls:
                return calls[0].input, search_urls, usage
            # a call to a tool we don't run: tell the model and let it finish
            messages.append({"role": "user", "content": [
                {"type": "tool_result", "tool_use_id": b.id, "content": "Unknown tool.", "is_error": True}
                for b in resp.content if b.type == "tool_use"]})
            continue
        if resp.stop_reason == "end_turn":
            messages.append({"role": "user", "content": "Now call submit_edition with the edition."})
            continue
        raise RuntimeError(f"writer stopped early: {resp.stop_reason} "
                           f"{getattr(resp, 'stop_details', None)}")
    raise RuntimeError("writer never called submit_edition")


# ---------------------------------------------------------------------------
# 3. Validate: code, not the model, decides which links may appear
# ---------------------------------------------------------------------------

def validate(raw, items, search_urls, cfg):
    allowed_search = {hist.normalize_url(u) for u in search_urls}
    seen, dropped, sections = set(), [], []
    for label in cfg["sections"]:  # fixed order, whatever order the model used
        kept = []
        for sec in raw.get("sections", []):
            if sec.get("label") != label:
                continue
            for it in sec.get("items", []):
                ref = it.get("ref", -1)
                if hist.normalize_url(it.get("url", "")) in allowed_search:
                    url = it["url"].strip()   # publisher page the writer actually read
                elif isinstance(ref, int) and 0 <= ref < len(items):
                    url = items[ref]["url"]   # Google News link from the harvest
                else:
                    dropped.append(it.get("title", "?"))
                    continue
                if hist.normalize_url(url) in seen:
                    continue
                seen.add(hist.normalize_url(url))
                kept.append({k: (it.get(k) or "").strip() for k in
                             ("title", "business", "impact", "happened", "means", "todo", "sure", "source")}
                            | {"url": url})
        if kept:
            sections.append({"label": label, "items": kept})
    if dropped:
        print(f"  [validate] dropped {len(dropped)} item(s) whose link was not harvested or searched:")
        for t in dropped:
            print(f"             - {t[:90]}")
    return sections


# ---------------------------------------------------------------------------
# 4. Send
# ---------------------------------------------------------------------------

def send(recipients, subject, body_html):
    """One POST per recipient. Returns how many the MCP accepted."""
    ok = 0
    for to in recipients:
        payload = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                   "params": {"name": "send_email",
                              "arguments": {"to": to, "subject": subject, "body_html": body_html}}}
        try:
            resp = requests.post(MCP_URL, json=payload, timeout=60,
                                 headers={"Content-Type": "application/json",
                                          "Accept": "application/json, text/event-stream"})
            resp.raise_for_status()
            text = resp.text
            failed = '"isError":true' in text.replace(" ", "") or '"error"' in text[:200]
            print(f"  [send] {to}: {'FAILED ' + text[:160] if failed else 'sent'}")
            ok += 0 if failed else 1
        except Exception as e:
            # don't retry blind: the mail may have gone out anyway
            print(f"  [send] {to}: ERROR {e} (may still have been delivered)")
    return ok


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def run(ed_key):
    cfg = EDITIONS[ed_key]
    now = datetime.now(IST)
    today, today_iso = now.date(), now.strftime("%Y-%m-%d")
    test_to = os.getenv("TEST_TO", "").strip()
    dry = os.getenv("RADAR_DRY_RUN") == "1"
    recipients = ([test_to] if test_to else
                  [r.strip() for r in os.getenv("NEWSLETTER_RECIPIENTS", "aryan@valuecart.in").split(",") if r.strip()])
    print(f"\n{'=' * 60}\n{cfg['brand']} (radar) | {today_iso} | model {MODEL}\n"
          f"to: {', '.join(recipients)}{'  [TEST]' if test_to else ''}{'  [DRY RUN]' if dry else ''}\n{'=' * 60}")

    entries, sha = hist.load_history()
    recent = hist.recent_titles(entries, today_iso, NO_REPEAT_DAYS)
    print(f"  [history] {len(entries)} stories in archive; {len(recent)} sent in the last {NO_REPEAT_DAYS} days.")

    items, failures = harvest(ed_key, hist.sent_urls(entries), hist.sent_keys(entries))
    print(f"  [harvest] {len(items)} new candidate items, {len(failures)} failures.")
    if not items:
        sys.exit("No candidates harvested: not sending an empty edition.")

    raw, search_urls, usage = write(cfg, _prompt(cfg, ed_key, items, recent, today))
    sections = validate(raw, items, search_urls, cfg)
    n = sum(len(s["items"]) for s in sections)
    if not n:
        sys.exit("The writer produced no usable item: not sending an empty edition.")

    tin = sum(x["in"] for x in usage); tout = sum(x["out"] for x in usage); ns = sum(x["searches"] for x in usage)
    print(f"  [cost] {tin} in / {tout} out tokens, {ns} searches "
          f"~= ${tin * 2e-6 + tout * 10e-6 + ns * 0.01:.2f} at Sonnet 5.5 rates")

    subject = f"{cfg['brand']} | {today.day} {today.strftime('%b %Y')} | {raw.get('subject_hook', '').strip()}"
    edition = {"brand": cfg["brand"], "scope": cfg["scope"], "subject": subject,
               "brief": [b for b in raw.get("brief", []) if b][:3], "sections": sections,
               "left_out": [x for x in raw.get("left_out", []) if x][:6],
               "degraded": not hist.LAST_LOAD_OK}
    body_html = radar_render.render(edition, ed_key, today)
    print(f"  [edition] {n} items in {len(sections)} sections, {len(body_html)} bytes.")

    if dry or test_to:
        with open(f"edition_{ed_key}.json", "w", encoding="utf-8") as f:
            json.dump(edition, f, ensure_ascii=False, indent=1)
        with open(f"edition_{ed_key}.html", "w", encoding="utf-8") as f:
            f.write(body_html)
    if dry:
        print("  [dry run] wrote edition files; nothing sent, history untouched.")
        return
    sent = send(recipients, ("[TEST] " if test_to else "") + subject, body_html)
    if test_to:
        print("  [test] history NOT saved.")
        return
    if sent:
        stories = [{"title": it["title"], "url": it["url"]} for s in sections for it in s["items"]]
        hist.save_history(entries, stories, sha, today_iso, [])
    else:
        print("  [history] nothing was delivered, so nothing banked.")
