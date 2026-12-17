# Cynbit AI SEO Copilot

An AI-powered SEO auditing assistant that analyzes web pages and generates actionable SEO recommendations and content briefs.

## Problem Statement

Businesses and website owners need to identify SEO issues and improve search visibility. Manual SEO audits can be time-consuming and require technical knowledge.

## Solution

Cynbit AI SEO Copilot automates basic SEO analysis and uses a Large Language Model (LLM) to generate practical optimization recommendations.

## Key Features

- Analyze web pages using a URL or pasted HTML.
- Calculate an SEO score.
- Extract important keywords.
- Detect SEO issues such as missing viewport tags, weak meta descriptions, thin content, missing headings, and structured data.
- Generate AI-powered SEO recommendations and content briefs.
- Suggest page titles, meta descriptions, headings, FAQs, and internal links.
- Download the audit report as JSON.
- Provide rule-based fallback recommendations when an API key is unavailable.

## Technology Stack

- Python
- Streamlit
- BeautifulSoup
- Requests
- Groq API
- Large Language Model (LLM)

## Run Locally

1. Clone the repository:

   `git clone https://github.com/Sivanandinisaravanakumar/cynbit-ai-seo-copilot.git`

2. Install dependencies:

   `pip install -r requirements.txt`

3. Start the application:

   `streamlit run app.py`

4. Enter your Groq API key in the application sidebar to enable AI-generated content briefs.

## Testing

The following functional tests were performed:

- URL-based SEO analysis.
- HTML-based SEO analysis.
- SEO issue detection and scoring.
- AI-generated content brief generation.
- JSON report download.

## Security

API keys are entered at runtime and should never be committed to GitHub. The `.env` file is excluded through `.gitignore`.

## Repository

https://github.com/Sivanandinisaravanakumar/cynbit-ai-seo-copilot

## Future Improvements

- Competitor SEO analysis.
- Sitemap crawling.
- Google Search Console integration.
- Historical SEO score tracking.
- Multi-page website auditing.