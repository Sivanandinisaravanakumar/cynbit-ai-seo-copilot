from seo_engine import audit_html, fallback_brief

def test_bad_page_scores_low():
    a = audit_html(open("sample/bad_page.html").read(), "https://x.com")
    msgs = " ".join(i["issue"] for i in a["issues"])
    assert a["score"] < 40
    assert "meta description" in msgs and "2 H1" in msgs and "alt" in msgs

def test_good_page_scores_high():
    a = audit_html(open("sample/good_page.html").read(), "https://x.com")
    assert a["score"] >= 90, a["issues"]

def test_fallback_brief_shape():
    b = fallback_brief(audit_html(open("sample/bad_page.html").read()))
    assert b["priority_fixes"] and b["suggested_title"]

def test_ai_brief_parses_openai_style_response(monkeypatch):
    import seo_engine
    class R:
        def raise_for_status(self): pass
        def json(self): return {"choices": [{"message": {"content": '```json\n{"priority_fixes": ["x"]}\n```'}}]}
    monkeypatch.setattr(seo_engine.requests, "post", lambda *a, **k: R())
    out = seo_engine.ai_brief(seo_engine.audit_html(open("sample/bad_page.html").read()), "k")
    assert out["priority_fixes"] == ["x"] and out["mode"] == "AI-generated"
