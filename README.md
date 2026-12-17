# Cynbit AI SEO Copilot (Proof of Concept)

Audit a page's on-page SEO and get an AI-written fix list and content brief.
Built for the Cynbit AI/ML Engineer Intern assessment.

- `docs/01_AI_Opportunity_Report.md`: opportunity analysis
- `docs/02_Technical_Approach_Report.md`: models, pipeline, prompts, plan
- `app.py` Streamlit UI · `seo_engine.py` audit + LLM logic · `tests/` pytest

## Run
```bash
pip install -r requirements.txt
export LLM_API_KEY=your-key        # optional; without it a rule-based brief is used
export LLM_BASE_URL=https://api.openai.com/v1   # any OpenAI-compatible endpoint
export LLM_MODEL=gpt-4o-mini
streamlit run app.py
pytest
```
Sample pages are in `sample/` (use "Paste HTML" mode to try them).

## Deploy free
Push to GitHub → share.streamlit.io → select repo → set `LLM_API_KEY` in Secrets.
