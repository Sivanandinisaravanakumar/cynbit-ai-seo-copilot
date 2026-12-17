# Technical Approach Report: AI SEO Audit + Content Brief Copilot

## 1. Architecture
```
URL / pasted HTML
      │
      ▼
 fetch_html (requests)  ──►  BeautifulSoup parse
      │
      ▼
 Deterministic audit engine (seo_engine.audit_html)
   title/meta/H1/H2, alt text, viewport, canonical, OG, JSON-LD,
   word count, links, keyword/bigram frequency  ──► score 0-100 + issues[]
      │
      ▼
 LLM layer (any OpenAI-compatible chat API)  ◄── grounded JSON audit only
   → prioritised fixes, title/meta rewrite, content brief, FAQs
      │  (no API key / error / bad JSON → rule-based fallback)
      ▼
 Streamlit UI (metrics, issue list, JSON brief)
```

## 2. Model choices
| Task | Choice | Why |
|---|---|---|
| Fact extraction & scoring | Rules (no ML) | Deterministic, testable, free, explainable to clients |
| Keyword extraction | Unigram/bigram frequency with stopwords | Fast, no dependencies; v2: embeddings/KeyBERT |
| Brief generation | General-purpose chat LLM (configurable) | Good structured-JSON writing; provider, base URL and model are env-configurable (LLM_BASE_URL, LLM_MODEL) |
| Fallback | Template from audit data | App never hard-fails without a key |

Principle: **use ML only where language generation is genuinely needed.**

## 3. Data pipeline
- **Input:** public URL or HTML. **No training data needed**; the LLM is used zero-shot.
- **Processing:** strip scripts/styles (keep JSON-LD), extract fields, compute metrics.
- **LLM input:** a slimmed audit JSON (≤1,500-char text excerpt) to control cost and keep grounding.
- **Output:** JSON, parsed defensively (code-fence stripping, `JSONDecodeError` fallback).

## 4. Prompt engineering
- Role framing (senior SEO strategist at an agency).
- Strict output schema, "return ONLY valid JSON".
- Grounding constraint: "Base everything ONLY on the audit data. Do not invent statistics."
- Length limits on title/meta match SEO best practice (≤60 / ≤155 chars).

## 5. Evaluation plan
- **Unit tests** (`tests/`): a deliberately bad page must score low and flag specific issues; a good page must score ≥90; fallback brief shape is valid. (3 tests pass.)
- **Pilot metrics:** analyst time per audit, % of briefs used with minor edits, issue precision judged against manual audits of 20 pages.
- **LLM checks:** JSON validity rate, title/meta length compliance, human rating of brief usefulness.

## 6. Execution plan
| Phase | Deliverable | Effort |
|---|---|---|
| 1 | This PoC (single page) | done |
| 2 | Multi-page crawler, robots.txt, caching | ~1 week |
| 3 | Export to PDF/Google Docs, Search Console API | ~1 week |
| 4 | Public lead-gen widget + auth + rate limiting | ~1 week |
| 5 | Embedding-based keyword gap & competitor comparison | ~2 weeks |

## 7. Known limitations (honest)
- Plain HTTP fetch misses JS-rendered content.
- Score weights are heuristic, not calibrated to rankings.
- No Core Web Vitals / backlink data yet (needs PageSpeed + a backlink API).
- The AI path needs an API key; I tested the audit engine and fallback locally, but the live LLM call needs your key to verify.
