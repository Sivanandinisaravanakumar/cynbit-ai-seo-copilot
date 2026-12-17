"""Rule-based on-page SEO audit + keyword extraction (no API key needed)."""
import json
import re
from collections import Counter
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

STOP = set("""a an and are as at be but by for from has have he her his i if in into is it its
of on or our she so that the their them they this to us was we were will with you your not can
more all any about out up how what when which who why than then these those also just""".split())


def fetch_html(url: str, timeout: int = 15) -> str:
    r = requests.get(url, timeout=timeout, headers={"User-Agent": "CynbitSEOCopilot/0.1"})
    r.raise_for_status()
    return r.text


def _words(text: str):
    return [w for w in re.findall(r"[a-zA-Z][a-zA-Z'-]{2,}", text.lower()) if w not in STOP]


def top_keywords(text: str, n: int = 10):
    ws = _words(text)
    uni = Counter(ws)
    bi = Counter(f"{a} {b}" for a, b in zip(ws, ws[1:]))
    out = [(k, c) for k, c in bi.most_common(n) if c >= 2]
    out += [(k, c) for k, c in uni.most_common(n * 2) if c >= 2]
    return out[:n]


def audit_html(html: str, url: str = "") -> dict:
    soup = BeautifulSoup(html, "html.parser")
    for t in soup(["script", "style", "noscript"]):
        if t.name != "script" or t.get("type") != "application/ld+json":
            t.decompose()
    text = soup.get_text(" ", strip=True)
    words = re.findall(r"\w+", text)

    title = (soup.title.string or "").strip() if soup.title and soup.title.string else ""
    md = soup.find("meta", attrs={"name": "description"})
    meta_desc = (md.get("content") or "").strip() if md else ""
    h1 = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]
    h2 = [h.get_text(" ", strip=True) for h in soup.find_all("h2")]
    imgs = soup.find_all("img")
    no_alt = [i.get("src", "?") for i in imgs if not (i.get("alt") or "").strip()]
    host = urlparse(url).netloc
    links = [a.get("href", "") for a in soup.find_all("a", href=True)]
    internal = [l for l in links if l.startswith("/") or (host and host in urljoin(url, l))]
    external = [l for l in links if l.startswith("http") and host not in l]
    canonical = soup.find("link", rel="canonical")
    viewport = soup.find("meta", attrs={"name": "viewport"})
    og = [m for m in soup.find_all("meta") if (m.get("property") or "").startswith("og:")]
    ld = soup.find_all("script", type="application/ld+json")

    issues = []  # (severity, message, points_lost)

    def add(sev, msg, pts):
        issues.append({"severity": sev, "issue": msg, "points": pts})

    if not title: add("high", "Missing <title> tag", 15)
    elif not 30 <= len(title) <= 60: add("medium", f"Title length is {len(title)} chars (aim 30-60)", 6)
    if not meta_desc: add("high", "Missing meta description", 12)
    elif not 70 <= len(meta_desc) <= 160: add("medium", f"Meta description is {len(meta_desc)} chars (aim 70-160)", 5)
    if len(h1) == 0: add("high", "No H1 heading", 12)
    elif len(h1) > 1: add("medium", f"{len(h1)} H1 headings (use exactly one)", 5)
    if len(h2) < 2: add("low", "Fewer than 2 H2 subheadings; weak content structure", 4)
    if imgs and len(no_alt) / len(imgs) > 0.2:
        add("medium", f"{len(no_alt)}/{len(imgs)} images lack alt text", 8)
    if len(words) < 300: add("medium", f"Thin content ({len(words)} words; aim 300+)", 8)
    if not canonical: add("low", "No canonical link", 3)
    if not viewport: add("high", "No mobile viewport meta tag", 10)
    if not og: add("low", "No Open Graph tags (weak social previews)", 3)
    if not ld: add("medium", "No JSON-LD structured data (missing rich-result chance)", 6)
    if len(internal) < 3: add("low", "Very few internal links", 3)

    score = max(0, 100 - sum(i["points"] for i in issues))
    return {
        "url": url, "score": score, "title": title, "meta_description": meta_desc,
        "h1": h1, "h2": h2, "word_count": len(words), "images": len(imgs),
        "images_missing_alt": len(no_alt), "internal_links": len(internal),
        "external_links": len(external), "keywords": top_keywords(text),
        "issues": sorted(issues, key=lambda i: {"high": 0, "medium": 1, "low": 2}[i["severity"]]),
        "excerpt": text[:1500],
    }


def fallback_brief(a: dict) -> dict:
    kw = [k for k, _ in a["keywords"][:5]]
    return {
        "mode": "rule-based fallback (no API key set)",
        "priority_fixes": [f"[{i['severity'].upper()}] {i['issue']}" for i in a["issues"][:6]],
        "suggested_title": (f"{kw[0].title()} | Cynbit" if kw else "Add a keyword-led title | Cynbit")[:60],
        "suggested_meta": f"Cynbit helps businesses with {', '.join(kw[:3]) or 'web and SEO services'}. Get a free consultation.",
        "content_brief": {"target_keywords": kw, "suggested_h2s": [f"What is {k}?" for k in kw[:3]],
                          "note": "Add an API key in the sidebar for a full AI-written brief."},
    }


PROMPT = """You are a senior SEO strategist at a web design / SEO agency.
Given this page audit (JSON), return ONLY valid JSON with keys:
priority_fixes (list of 5 short, actionable strings, highest impact first),
suggested_title (<=60 chars), suggested_meta (<=155 chars),
content_brief {target_keywords:[...], search_intent:str, suggested_h2s:[5 items], faq:[3 {q,a}], internal_link_ideas:[3]}.
Base everything ONLY on the audit data. Do not invent statistics.

AUDIT:
{audit}"""


def ai_brief(a: dict, api_key: str, model: str = "", base_url: str = "") -> dict:
    """Calls any OpenAI-compatible chat-completions endpoint (OpenAI, Groq, OpenRouter, ...)."""
    import os
    base_url = (base_url or os.getenv("LLM_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
    model = model or os.getenv("LLM_MODEL") or "gpt-4o-mini"
    slim = {k: a[k] for k in ("url", "score", "title", "meta_description", "h1", "h2",
                              "word_count", "keywords", "issues", "excerpt")}
    r = requests.post(
        f"{base_url}/chat/completions",
        headers={"Authorization": f"Bearer {api_key}"},
        json={"model": model, "max_tokens": 1500, "temperature": 0.3,
              "messages": [{"role": "user", "content": PROMPT.replace("{audit}", json.dumps(slim))}]},
        timeout=60,
    )
    if not r.ok:
        raise RuntimeError(f"{r.status_code}: {r.text[:200]}")
    raw = r.json()["choices"][0]["message"]["content"]
    raw = r.json()["choices"][0]["message"]["content"]
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    try:
        out = json.loads(raw)
    except json.JSONDecodeError:
        out = fallback_brief(a)
        out["mode"] = "fallback (model returned invalid JSON)"
        return out
    out["mode"] = "AI-generated"
    return out
