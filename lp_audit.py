#!/usr/bin/env python3
"""Machine audit of one landing page before you turn ads on.

  python3 lp_audit.py <url> [--pixel <meta_pixel_id>] [--ga <G-XXXX>] [--out <folder>] [--no-links]

Prints ✅ / ⚠️ / ❌ for: HTML load time, title / description / Open Graph, draft words,
common typos, prices found, tracking (Meta Pixel, GA4, GTM, custom events), image weight,
missing alt text, broken anchors and links. Writes <out>/page_text.txt so you can proofread
every line. Exit code 1 if anything blocking was found.
It does not replace tapping through the page on a real 390 px phone: do that by hand.
Standard library only (Python 3.8+).
"""
import argparse, concurrent.futures as cf, html, os, re, sys, time, urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin

UA = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148"
DRAFT = ["draft", "test", "lorem", "ipsum", "todo", "tbd", "xxx", "{{", "}}", "undefined", "nan", "null", "variant b", "copy of"]
TYPO = [(r"\s+[,.;:!?](?!\d)", "space before punctuation"),
        (r"[,;:!?](?=[A-Za-z])", "missing space after punctuation"),
        (r"\b(\w+) \1\b", "repeated word"),
        (r"  +", "double space"),
        (r"\b(u|ur|pls|thx|w/)\b", "chat abbreviation")]
PRICE = r"(?:[$€£]\s?\d[\d,.]*|\d[\d,.]*\s?(?:USD|EUR|GBP|đ|₫|VND))"


def get(url, method="GET", timeout=20):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        body = r.read() if method == "GET" else b""
        return r.status, r.headers, body, time.time() - t


class Page(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "template"}

    def __init__(s):
        super().__init__()
        s.text, s.links, s.imgs, s.ids, s.meta, s.title = [], [], [], set(), {}, ""
        s._skip, s._in_title = 0, False

    def handle_starttag(s, tag, a):
        a = dict(a)
        if a.get("id"): s.ids.add(a["id"])
        if tag == "a" and a.get("name"): s.ids.add(a["name"])
        if tag in s.SKIP: s._skip += 1
        if tag == "title": s._in_title = True
        if tag == "a" and a.get("href"): s.links.append(a["href"])
        if tag == "img": s.imgs.append((a.get("src") or a.get("data-src") or "", a.get("alt")))
        if tag == "video": s.imgs.append(("VIDEO preload=" + (a.get("preload") or "(default)"), ""))
        if tag == "meta":
            k = a.get("property") or a.get("name")
            if k: s.meta[k.lower()] = a.get("content", "")
        if tag in ("p", "div", "li", "h1", "h2", "h3", "h4", "br", "section", "td", "button", "label", "option"):
            s.text.append("\n")

    def handle_endtag(s, tag):
        if tag in s.SKIP and s._skip: s._skip -= 1
        if tag == "title": s._in_title = False

    def handle_data(s, d):
        if s._in_title: s.title += d
        elif not s._skip: s.text.append(d)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url"); ap.add_argument("--pixel"); ap.add_argument("--ga")
    ap.add_argument("--out", default="."); ap.add_argument("--no-links", action="store_true")
    a = ap.parse_args()
    bad = 0

    def say(ok, msg):
        nonlocal bad
        if ok is False: bad += 1
        print({True: "✅", None: "⚠️ ", False: "❌"}[ok], msg)

    # 1. load the HTML 3 times, keep the median
    times, status, body = [], None, b""
    for i in range(3):
        u = a.url + ("&" if "?" in a.url else "?") + f"qa=1&_nocache={int(time.time())}{i}"
        status, _, body, t = get(u); times.append(t)
    t = sorted(times)[1]
    say(status == 200 and t <= 1.5 if status == 200 else False, f"HTML {status}, {len(body)/1024:.0f} KB, loads in {t:.2f}s (target ≤ 1.5s)")
    src = body.decode("utf-8", "replace")
    p = Page(); p.feed(src)

    # 2. title / description / Open Graph
    title, desc = html.unescape(p.title.strip()), p.meta.get("description", "")
    say(bool(title), f"title: {title or '(empty)'}")
    say(bool(desc), f"description: {desc[:160] or '(empty)'}")
    for k in ("og:title", "og:description", "og:image"):
        say(bool(p.meta.get(k)), f"{k}: {p.meta.get(k, '(empty)')[:160]}")
    seo = " ".join([title, desc] + [p.meta.get(k, "") for k in ("og:title", "og:description", "og:image")]).lower()
    found = [w for w in DRAFT if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", seo)]
    say(not found, "Title / description / OG free of draft words" + (f": found {found}" if found else ""))

    # 3. visible text
    txt = html.unescape("".join(p.text))
    lines = [re.sub(r"[ \t]+", " ", l).strip() for l in txt.split("\n")]
    lines = [l for l in lines if l]
    os.makedirs(a.out, exist_ok=True)
    fn = os.path.join(a.out, "page_text.txt")
    open(fn, "w", encoding="utf-8").write("\n".join(f"{i+1:>4}  {l}" for i, l in enumerate(lines)))
    say(None, f"{len(lines)} lines of text → {fn} (read ALL of it: spelling, numbers, plan names)")
    low = "\n".join(lines).lower()
    found = [w for w in DRAFT if re.search(r"(?<!\w)" + re.escape(w) + r"(?!\w)", low)]
    say(not found, "Page text free of draft words" + (f": found {found}" if found else ""))
    hits = [f"line {i+1} [{why}]: {l[:90]}" for i, l in enumerate(lines) for rx, why in TYPO if re.search(rx, l)]
    say(None if hits else True, f"Common typos: {len(hits)}" + "".join("\n     " + h for h in hits[:25]))
    prices = sorted(set(re.findall(PRICE, "\n".join(lines))))
    say(None, f"Prices on the page (must match the form, checkout and follow-up messages): {prices or 'none found'}")

    # 4. tracking
    pix = sorted(set(re.findall(r"fbq\(\s*['\"]init['\"]\s*,\s*['\"](\d+)", src)))
    if a.pixel: say(a.pixel in src, f"Meta Pixel {a.pixel} in the HTML (init seen: {pix or 'none: may load via a tag manager'})")
    else: say(None, f"Meta Pixel init: {pix or 'not in the HTML'}")
    ga = sorted(set(re.findall(r"\bG-[A-Z0-9]{6,12}\b", src)))
    gtm = sorted(set(re.findall(r"\bGTM-[A-Z0-9]{4,10}\b", src)))
    if a.ga: say(a.ga in src, f"GA4 {a.ga} in the HTML (seen: {ga or 'none'})")
    else: say(None, f"GA4: {ga or 'not in the HTML'} · GTM: {gtm or 'none'}")
    ev = sorted(set(re.findall(r"fbq\(\s*['\"](?:track|trackCustom)['\"]\s*,\s*['\"]([\w ]+)['\"]", src)))
    ev += sorted(set(re.findall(r"gtag\(\s*['\"]event['\"]\s*,\s*['\"]([\w ]+)['\"]", src)))
    say(True if ev else None, f"Events fired from the page: {ev or 'none found (check in Events Manager / GA4 DebugView)'}")
    say(True if "qa=1" in src else None, "Has a ?qa=1 branch (internal tests do not fire tracking)" if "qa=1" in src else "No ?qa=1 branch: your test submissions will fire real conversions")

    # 5. images / weight
    imgs = [urljoin(a.url, s) for s, _ in p.imgs if s and not s.startswith(("data:", "VIDEO"))]
    for s, _ in p.imgs:
        if s.startswith("VIDEO"): say("none" in s, s + " (use preload=none below the fold)")
    noalt = sum(1 for s, alt in p.imgs if not s.startswith("VIDEO") and not alt)

    def head(u):
        try:
            _, h, _, _ = get(u, "HEAD", 15); return u, int(h.get("Content-Length") or 0)
        except Exception:
            return u, -1
    with cf.ThreadPoolExecutor(12) as ex:
        sizes = dict(ex.map(head, sorted(set(imgs))))
    big = [(u, n) for u, n in sizes.items() if n > 300 * 1024]
    broken = [u for u, n in sizes.items() if n < 0]
    total = sum(n for n in sizes.values() if n > 0)
    say(not broken, f"{len(sizes)} images, {total/1024/1024:.1f} MB total; broken: {len(broken)}" + "".join("\n     " + u for u in broken[:10]))
    say(not big, f"Images over 300 KB: {len(big)}" + "".join(f"\n     {n/1024:.0f} KB {u}" for u, n in big[:10]))
    say(True if noalt == 0 else None, f"Images without alt text: {noalt}")

    # 6. anchors and links
    anchors = [h for h in p.links if h.startswith("#") and len(h) > 1]
    miss = sorted({h for h in anchors if h[1:] not in p.ids})
    say(not miss, f"{len(set(anchors))} #anchors; anchors with no target: {miss}")
    special = sorted({h for h in p.links if h.startswith(("tel:", "mailto:", "sms:", "https://wa.me"))})
    if special: say(None, f"Call / mail / chat links (tap them on a phone): {special}")
    ext = sorted({urljoin(a.url, h) for h in p.links if h.startswith(("http", "/"))})
    if not a.no_links and ext:
        def chk(u):
            try: return u, get(u, "GET", 15)[0]
            except Exception as e: return u, getattr(e, "code", str(e)[:40])
        with cf.ThreadPoolExecutor(10) as ex:
            res = list(ex.map(chk, ext))
        badl = [(u, c) for u, c in res if c != 200]
        say(not badl, f"{len(ext)} links; failing: {len(badl)}" + "".join(f"\n     {c} {u}" for u, c in badl))
    print(f"\n{'❌ ' + str(bad) + ' blocking issue(s)' if bad else '✅ Nothing blocking'} · still by hand: proofread page_text.txt, tap through at 390 px, screenshot 360/390 px, one test submission end to end")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
