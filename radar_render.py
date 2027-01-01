# -*- coding: utf-8 -*-
"""Email-safe renderer for the radar editions, following Sonal's sample layout.

Edition JSON:
  brand, scope, brief[3],
  sections[{label, items[{title, business, impact, happened, means, todo,
                          sure, source, url}]}],
  left_out[str]
Dates coming up come from sources.DATES and are computed here, so the
countdown can never be stale or mistyped by the writer.

Email rules: <table> layout, every style inline, system fonts, explicit
background + colour, no <style> dependence, non-ASCII as entities.
"""
import html, json, sys
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote

from sources import DATES

IST = timezone(timedelta(hours=5, minutes=30))
SERIF = "Georgia,'Times New Roman',serif"
SANS = "Arial,Helvetica,sans-serif"
INK, MUTED, RULE, RED, BLUE, PANEL = "#111111", "#5f6368", "#cfd8dc", "#d50f0f", "#2f6b8a", "#e3ebf0"
FEEDBACK_TO = "aryan@valuecart.in"


def e(s):
    return html.escape(str(s or ""), quote=True).encode("ascii", "xmlcharrefreplace").decode()


def _brief(items):
    rows = "".join(
        f'<tr><td valign="top" style="font:400 15px/1.55 {SANS};color:{INK};padding:4px 8px 4px 0;width:18px;">{i}.</td>'
        f'<td style="font:400 15px/1.55 {SANS};color:{INK};padding:4px 0;">{e(t)}</td></tr>'
        for i, t in enumerate(items, 1))
    return (f'<tr><td style="padding:0 32px 14px 32px;background:#ffffff;">'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{PANEL};">'
            f'<tr><td style="padding:16px 20px;">'
            f'<div style="font:700 13px/1 {SANS};color:{BLUE};padding-bottom:8px;">The brief</div>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{rows}</table>'
            f'</td></tr></table></td></tr>')


def _dates(ed_key, today):
    rows = []
    for iso, label in DATES[ed_key]:
        d = date.fromisoformat(iso)
        left = (d - today).days
        if left < 0:
            continue
        nice = f"{d.day} {d.strftime('%b %Y')}"
        when = "Today" if left == 0 else f"{left} day{'s' if left != 1 else ''}"
        rows.append(
            f'<tr><td valign="top" style="font:700 20px/1.1 {SERIF};color:{RED};padding:8px 12px 8px 0;'
            f'white-space:nowrap;border-bottom:1px solid {RULE};">{when}</td>'
            f'<td style="font:400 15px/1.4 {SANS};color:{INK};padding:8px 0;border-bottom:1px solid {RULE};">'
            f'{e(nice)}: {e(label)}</td></tr>')
    if not rows:
        return ""
    return (f'<tr><td style="padding:0 32px 20px 32px;background:#ffffff;">'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            f'style="border:2px solid {RED};background:#ffffff;"><tr><td style="padding:14px 20px 8px 20px;">'
            f'<div style="font:700 13px/1 {SANS};color:{BLUE};padding-bottom:4px;">Dates coming up</div>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0">{"".join(rows)}</table>'
            f'</td></tr></table></td></tr>')


def _degraded(ed):
    """A dead GITHUB_TOKEN must never produce an edition that looks normal."""
    if not ed.get("degraded"):
        return ""
    return (f'<tr><td style="padding:0 32px 14px 32px;background:#ffffff;">'
            f'<div style="font:700 13px/1.5 {SANS};color:#ffffff;background:{RED};padding:10px 14px;">'
            f'Running without memory today: stories already sent may repeat.</div></td></tr>')


def _row(label, value_html):
    return (f'<tr><td valign="top" style="font:700 13px/1.5 {SANS};color:{MUTED};padding:5px 14px 5px 0;'
            f'width:112px;">{label}</td>'
            f'<td valign="top" style="font:400 15px/1.55 {SANS};color:{INK};padding:5px 0;">{value_html}</td></tr>')


def _item(it, brand, date_str):
    subj = quote(f"{brand} {date_str} | feedback: {it['title']}")
    fb = (f'<a href="mailto:{FEEDBACK_TO}?subject={subj}%20%5Buseful%5D" style="color:{BLUE};">Useful</a>'
          f' &middot; <a href="mailto:{FEEDBACK_TO}?subject={subj}%20%5Bnot%20useful%5D" style="color:{BLUE};">Not useful</a>')
    src = (f'<a href="{e(it["url"])}" style="color:{BLUE};text-decoration:underline;">{e(it["source"])}</a>'
           if it.get("url") else e(it.get("source", "")))
    rows = "".join([
        _row("What happened", e(it["happened"])),
        _row(f"What it means", e(it["means"])),
        _row("What to do", e(it["todo"])),
        _row("How sure", f'<span style="display:inline-block;background:{PANEL};color:{INK};'
                         f'font:700 12px/1 {SANS};padding:6px 10px;border-radius:10px;">{e(it["sure"])}</span>'),
        _row("Source", f'{src} <span style="color:{MUTED};font-size:12px;">&nbsp;|&nbsp; {fb}</span>'),
    ])
    return (f'<tr><td style="padding:14px 32px 6px 32px;background:#ffffff;">'
            f'<div style="font:700 20px/1.3 {SERIF};color:{INK};">{e(it["title"])}</div>'
            f'<div style="font:400 13px/1.6 {SANS};color:{MUTED};padding:2px 0 6px 0;">'
            f'<span style="color:{BLUE};font-weight:700;">{e(it["business"])}</span> &middot; {e(it["impact"])}</div>'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
            f'style="border-bottom:1px solid {RULE};padding-bottom:10px;">{rows}</table></td></tr>')


def _section(sec, brand, date_str):
    head = (f'<tr><td style="padding:22px 32px 0 32px;background:#ffffff;">'
            f'<div style="font:700 13px/1 {SANS};color:{RED};padding-bottom:8px;border-bottom:1px solid {RULE};">'
            f'{e(sec["label"])}</div></td></tr>')
    return head + "".join(_item(it, brand, date_str) for it in sec["items"])


def render(ed, ed_key, today=None):
    today = today or datetime.now(IST).date()
    date_str = f"{today.strftime('%A')}, {today.day} {today.strftime('%B %Y')}"
    left = ""
    if ed.get("left_out"):
        lis = "".join(f'<li style="font:400 14px/1.6 {SANS};color:{INK};padding:2px 0;">{e(x)}</li>'
                      for x in ed["left_out"])
        left = (f'<tr><td style="padding:22px 32px 8px 32px;background:#ffffff;">'
                f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:{PANEL};">'
                f'<tr><td style="padding:14px 20px;"><div style="font:700 13px/1 {SANS};color:{BLUE};'
                f'padding-bottom:6px;">Left out today</div><ul style="margin:0;padding-left:18px;">{lis}</ul>'
                f'</td></tr></table></td></tr>')
    body = "".join(_section(s, ed["brand"], date_str) for s in ed["sections"] if s["items"])
    return f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(ed['brand'])}</title></head>
<body style="margin:0;padding:0;background:#f1f3f4;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f1f3f4;"><tr><td align="center" style="padding:20px 8px;">
<table role="presentation" width="640" cellpadding="0" cellspacing="0" style="width:640px;max-width:100%;background:#ffffff;">
<tr><td style="padding:28px 32px 6px 32px;background:#ffffff;border-top:5px solid {INK};">
  <div style="font:700 32px/1.15 {SERIF};color:{INK};">{e(ed['brand'])}</div>
  <div style="font:400 14px/1.6 {SANS};color:{MUTED};padding:4px 0 14px 0;">{e(date_str)} &middot; {e(ed['scope'])}</div>
</td></tr>
{_degraded(ed)}
{_brief(ed['brief'])}
{_dates(ed_key, today)}
{body}
{left}
<tr><td style="padding:14px 32px 26px 32px;background:#ffffff;font:400 12px/1.6 {SANS};color:{MUTED};">
An item goes in only if it changes our costs, sales or compliance, takes effect soon or has a date, and someone can act on it.
Tap <em>Useful</em> or <em>Not useful</em> under any item to tell us.<br>{e(ed['brand'])} &middot; {e(date_str)} &middot; Confidential
</td></tr>
</table></td></tr></table></body></html>"""


if __name__ == "__main__":  # re-render a saved edition: python radar_render.py rk|wb
    key = sys.argv[1]
    ed = json.load(open(f"edition_{key}.json", encoding="utf-8"))
    out = f"edition_{key}.html"
    open(out, "w", encoding="utf-8").write(render(ed, key))
    print(out)
