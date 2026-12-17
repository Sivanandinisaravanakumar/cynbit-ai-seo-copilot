import os
import streamlit as st
from seo_engine import fetch_html, audit_html, ai_brief, fallback_brief

st.set_page_config(page_title="Cynbit AI SEO Copilot", page_icon="🔎", layout="wide")
st.title("🔎 Cynbit AI SEO Copilot")
st.caption("Audit any page, then get an AI-written fix list + content brief in seconds.")

with st.sidebar:
        user_key = st.text_input("AI API key (optional)", type="password")
        key = user_key or os.getenv("LLM_API_KEY", "")
        st.info("No key? You still get the full rule-based audit + fallback brief.")

mode = st.radio("Input", ["URL", "Paste HTML"], horizontal=True)
url, html = "", ""
if mode == "URL":
    url = st.text_input("Page URL", "https://example.com")
else:
    html = st.text_area("HTML", height=200)

if st.button("Analyze", type="primary"):
    try:
        html = html or fetch_html(url)
        a = audit_html(html, url)
    except Exception as e:
        st.error(f"Could not analyze: {e}")
        st.stop()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("SEO score", f"{a['score']}/100")
    c2.metric("Words", a["word_count"])
    c3.metric("Images missing alt", f"{a['images_missing_alt']}/{a['images']}")
    c4.metric("Internal links", a["internal_links"])
    st.subheader("Issues found")
    for i in a["issues"]:
        st.write({"high": "🔴", "medium": "🟠", "low": "🟡"}[i["severity"]], i["issue"])
    if not a["issues"]:
        st.success("No issues detected.")
    st.subheader("Top keywords")
    st.write(", ".join(f"{k} ({c})" for k, c in a["keywords"]) or "n/a")
    with st.spinner("Generating brief..."):
        try:
            brief = ai_brief(a, key) if key else fallback_brief(a)
        except Exception as e:
            brief = fallback_brief(a); brief["mode"] = f"fallback (AI error: {e})"
    st.subheader("AI content brief")
    st.caption(brief.get("mode", ""))
    st.json(brief)
