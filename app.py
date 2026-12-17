
import os
from dotenv import load_dotenv

import streamlit as st

from seo_engine import (
    fetch_html,
    audit_html,
    ai_brief,
    fallback_brief
)

# Load environment variables
load_dotenv()

# Streamlit page configuration
st.set_page_config(
    page_title="Cynbit AI SEO Copilot",
    page_icon="🔎",
    layout="wide"
)

# App title
st.title("🔎 Cynbit AI SEO Copilot")

st.caption(
    "Audit any page, then get an AI-powered SEO fix list "
    "and content brief in seconds."
)

# Sidebar configuration
with st.sidebar:
    st.header("⚙️ AI Configuration")

    user_key = st.text_input(
        "Groq API key (optional)",
        type="password",
        help="Enter your Groq API key. Your key is not displayed."
    )

    # Prefer sidebar key, otherwise use environment variable
    api_key = user_key.strip() or os.getenv("LLM_API_KEY", "").strip()

    st.info(
        "Without an API key, the rule-based SEO audit "
        "and fallback content brief will still work."
    )

    if api_key:
        st.success("API key detected")
    else:
        st.warning("No API key entered. Using fallback mode.")

    st.divider()

    st.caption("Powered by Cynbit AI")

# Input selection
mode = st.radio(
    "Choose input method",
    ["URL", "Paste HTML"],
    horizontal=True
)

url = ""
html = ""

if mode == "URL":
    url = st.text_input(
        "Website URL",
        placeholder="https://example.com"
    )
else:
    html = st.text_area(
        "Paste your HTML code",
        height=250,
        placeholder="<html>\n<head>\n<title>My Website</title>\n</head>\n<body>\n<h1>Hello</h1>\n</body>\n</html>"
    )

# Analyze button
if st.button("🔍 Analyze Website", type="primary"):

    if mode == "URL" and not url.strip():
        st.error("Please enter a website URL.")

    elif mode == "Paste HTML" and not html.strip():
        st.error("Please paste your HTML code.")

    else:
        try:
            with st.spinner("Analyzing website SEO..."):

                if mode == "URL":
                    html_content = fetch_html(url.strip())
                else:
                    html_content = html

                audit = audit_html(html_content, url)

            st.success("SEO audit completed!")

            # SEO metrics
            st.subheader("📊 SEO Overview")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric(
                "SEO Score",
                f"{audit['score']}/100"
            )

            col2.metric(
                "Total Words",
                audit["word_count"]
            )

            col3.metric(
                "Images Missing Alt",
                f"{audit['images_missing_alt']}/{audit['images']}"
            )

            col4.metric(
                "Internal Links",
                audit["internal_links"]
            )

            # SEO score interpretation
            if audit["score"] >= 80:
                st.success("Good SEO health!")
            elif audit["score"] >= 50:
                st.warning("Some SEO improvements are needed.")
            else:
                st.error("Your page needs significant SEO improvements.")

            # Issues
            st.subheader("🚨 Issues Found")

            if audit["issues"]:
                for issue in audit["issues"]:

                    severity_icon = {
                        "high": "🔴",
                        "medium": "🟠",
                        "low": "🟡"
                    }.get(issue["severity"], "⚪")

                    st.write(
                        f"{severity_icon} **{issue['severity'].upper()}** — "
                        f"{issue['issue']}"
                    )
            else:
                st.success("No SEO issues detected.")

            # Keywords
            st.subheader("🔑 Top Keywords")

            if audit["keywords"]:
                st.write(
                    ", ".join(
                        f"{keyword} ({count})"
                        for keyword, count in audit["keywords"]
                    )
                )
            else:
                st.write("No keywords found.")

            # AI content brief
            st.subheader("🤖 AI Content Brief")

            with st.spinner("Generating SEO content brief..."):

                if api_key:
                    brief = ai_brief(audit, api_key)
                else:
                    brief = fallback_brief(audit)

            mode_text = brief.get("mode", "Unknown")

            st.caption(f"Generation mode: {mode_text}")

            if mode_text == "AI-generated":
                st.success("AI-generated content brief is ready!")
            else:
                st.warning(
                    "Using rule-based fallback. "
                    "Check the API key and connection if you expected AI output."
                )

            st.json(brief)

            # Download report
            report = {
                "seo_audit": audit,
                "content_brief": brief
            }

            st.download_button(
                label="⬇️ Download SEO Report (JSON)",
                data=__import__("json").dumps(
                    report,
                    indent=4,
                    ensure_ascii=False
                ),
                file_name="cynbit_seo_report.json",
                mime="application/json"
            )

        except Exception as error:
            st.error(f"Analysis failed: {error}")
            st.info(
                "Check the website URL, HTML input, "
                "internet connection, and application logs."
            )
