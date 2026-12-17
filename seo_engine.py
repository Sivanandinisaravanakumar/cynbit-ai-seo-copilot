
"""Rule-based SEO audit, keyword extraction and Groq AI content brief."""

import json
import re
import os
from collections import Counter
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


STOP = set("""a an and are as at be but by for from has have he her his i if in into is it its
of on or our she so that the their them they this to us was we were will with you your not can
more all any about out up how what when which who why than then these those also just""".split())


def fetch_html(url: str, timeout: int = 15) -> str:
    response = requests.get(
        url,
        timeout=timeout,
        headers={"User-Agent": "CynbitSEOCopilot/0.1"}
    )
    response.raise_for_status()
    return response.text


def _words(text: str):
    return [
        word for word in re.findall(r"[a-zA-Z][a-zA-Z'-]{2,}", text.lower())
        if word not in STOP
    ]


def top_keywords(text: str, n: int = 10):
    words = _words(text)
    unigrams = Counter(words)
    bigrams = Counter(
        f"{a} {b}" for a, b in zip(words, words[1:])
    )

    output = [(key, count) for key, count in bigrams.most_common(n) if count >= 2]
    output += [
        (key, count)
        for key, count in unigrams.most_common(n * 2)
        if count >= 2
    ]
    return output[:n]


def audit_html(html: str, url: str = "") -> dict:
    soup = BeautifulSoup(html, "html.parser")

    for tag in soup(["script", "style", "noscript"]):
        if tag.name == "script" and tag.get("type") == "application/ld+json":
            continue
        tag.decompose()

    text = soup.get_text(" ", strip=True)
    words = re.findall(r"\w+", text)

    title = (
        soup.title.string.strip()
        if soup.title and soup.title.string
        else ""
    )

    meta = soup.find("meta", attrs={"name": "description"})
    meta_desc = (meta.get("content") or "").strip() if meta else ""

    h1 = [tag.get_text(" ", strip=True) for tag in soup.find_all("h1")]
    h2 = [tag.get_text(" ", strip=True) for tag in soup.find_all("h2")]

    images = soup.find_all("img")
    missing_alt = [
        image.get("src", "?")
        for image in images
        if not (image.get("alt") or "").strip()
    ]

    host = urlparse(url).netloc
    links = [a.get("href", "") for a in soup.find_all("a", href=True)]

    internal = [
        link for link in links
        if link.startswith("/")
        or (host and host in urljoin(url, link))
    ]

    external = [
        link for link in links
        if link.startswith("http") and host not in link
    ]

    canonical = soup.find("link", rel="canonical")
    viewport = soup.find("meta", attrs={"name": "viewport"})

    og = [
        meta for meta in soup.find_all("meta")
        if (meta.get("property") or "").startswith("og:")
    ]

    structured_data = soup.find_all(
        "script", type="application/ld+json"
    )

    issues = []

    def add(severity, message, points):
        issues.append({
            "severity": severity,
            "issue": message,
            "points": points
        })

    if not title:
        add("high", "Missing <title> tag", 15)
    elif not 30 <= len(title) <= 60:
        add("medium", f"Title length is {len(title)} chars (aim 30-60)", 6)

    if not meta_desc:
        add("high", "Missing meta description", 12)
    elif not 70 <= len(meta_desc) <= 160:
        add("medium", f"Meta description is {len(meta_desc)} chars (aim 70-160)", 5)

    if len(h1) == 0:
        add("high", "No H1 heading", 12)
    elif len(h1) > 1:
        add("medium", f"{len(h1)} H1 headings (use exactly one)", 5)

    if len(h2) < 2:
        add("low", "Fewer than 2 H2 subheadings; weak content structure", 4)

    if images and len(missing_alt) / len(images) > 0.2:
        add("medium", f"{len(missing_alt)}/{len(images)} images lack alt text", 8)

    if len(words) < 300:
        add("medium", f"Thin content ({len(words)} words; aim 300+)", 8)

    if not canonical:
        add("low", "No canonical link", 3)

    if not viewport:
        add("high", "No mobile viewport meta tag", 10)

    if not og:
        add("low", "No Open Graph tags (weak social previews)", 3)

    if not structured_data:
        add("medium", "No JSON-LD structured data (missing rich-result chance)", 6)

    if len(internal) < 3:
        add("low", "Very few internal links", 3)

    score = max(0, 100 - sum(issue["points"] for issue in issues))

    return {
        "url": url,
        "score": score,
        "title": title,
        "meta_description": meta_desc,
        "h1": h1,
        "h2": h2,
        "word_count": len(words),
        "images": len(images),
        "images_missing_alt": len(missing_alt),
        "internal_links": len(internal),
        "external_links": len(external),
        "keywords": top_keywords(text),
        "issues": sorted(
            issues,
            key=lambda issue: {
                "high": 0,
                "medium": 1,
                "low": 2
            }[issue["severity"]]
        ),
        "excerpt": text[:1500],
    }


def fallback_brief(audit: dict) -> dict:
    keywords = [keyword for keyword, _ in audit["keywords"][:5]]

    return {
        "mode": "rule-based fallback",
        "priority_fixes": [
            f"[{issue['severity'].upper()}] {issue['issue']}"
            for issue in audit["issues"][:6]
        ],
        "suggested_title": (
            f"{keywords[0].title()} | Cynbit"
            if keywords else "Add a keyword-led title | Cynbit"
        )[:60],
        "suggested_meta": (
            f"Cynbit helps businesses with "
            f"{', '.join(keywords[:3]) or 'web and SEO services'}. "
            "Get a free consultation."
        )[:155],
        "content_brief": {
            "target_keywords": keywords,
            "suggested_h2s": [
                f"What is {keyword}?"
                for keyword in keywords[:3]
            ],
            "note": "AI unavailable. This brief was generated using SEO audit rules."
        }
    }


PROMPT = """You are a senior SEO strategist at a web design and SEO agency.

Given this page audit, return ONLY valid JSON with these keys:
- priority_fixes: list of 5 short actionable strings
- suggested_title: maximum 60 characters
- suggested_meta: maximum 155 characters
- content_brief:
    - target_keywords: list of keywords
    - search_intent: string
    - suggested_h2s: list of 5 headings
    - faq: list of 3 objects with q and a
    - internal_link_ideas: list of 3 suggestions

Base everything ONLY on the audit data.
Do not invent statistics.

AUDIT:
{audit}
"""


def ai_brief(
    a: dict,
    api_key: str,
    model: str = "",
    base_url: str = ""
) -> dict:
    """Generate an AI SEO brief using Groq's OpenAI-compatible API."""

    if not api_key or not api_key.strip():
        return fallback_brief(a)

    base_url = (
        base_url
        or os.getenv("LLM_BASE_URL")
        or "https://api.groq.com/openai/v1"
    ).rstrip("/")

    model = (
        model
        or os.getenv("LLM_MODEL")
        or "openai/gpt-oss-120b"
    )

    slim_audit = {
        key: a[key]
        for key in (
            "url", "score", "title", "meta_description",
            "h1", "h2", "word_count", "keywords",
            "issues", "excerpt"
        )
    }

    try:
        response = requests.post(
            f"{base_url}/chat/completions",
            headers={
                "Authorization": f"Bearer {api_key.strip()}",
                "Content-Type": "application/json"
            },
            json={
                "model": model,
                "max_tokens": 1500,
                "temperature": 0.3,
                "messages": [
                    {
                        "role": "user",
                        "content": PROMPT.replace(
                            "{audit}",
                            json.dumps(slim_audit)
                        )
                    }
                ]
            },
            timeout=60
        )

        if not response.ok:
            raise RuntimeError(
                f"AI API error {response.status_code}: "
                f"{response.text[:300]}"
            )

        raw = response.json()["choices"][0]["message"]["content"]
        raw = re.sub(
            r"^```(?:json)?|```$",
            "",
            raw.strip(),
            flags=re.M
        ).strip()

        result = json.loads(raw)
        result["mode"] = "AI-generated"
        return result

    except Exception as error:
        result = fallback_brief(a)
        result["mode"] = f"fallback (AI error: {str(error)[:250]})"
        return result
