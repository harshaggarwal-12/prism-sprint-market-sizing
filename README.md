# AI Market Sizing Tool

A reusable, bottom-up TAM prototype. Python performs all calculations; optional
local parsing extracts market details from a sentence without a key. Optional
Gemini features suggest unverified research drivers and explain a completed
result.

## Run locally

From this folder, install the packages in `requirements.txt` if needed, then run:

```powershell
py -3.10 -m streamlit run app.py
```

AI features are optional. The calculator works without an API key. To enable
Gemini, set `GEMINI_API_KEY` in a local `.env` file; never commit that file.

## Use the dashboard

1. Type a sentence such as “What is the annual TAM for commercial cleaning
   services for offices in the USA in 2025?” and select **Extract market
   details**. Common fields are parsed locally; no API key is needed.
2. Review and edit the service industry, geography, segment, base year, and
   currency directly below the sentence.
3. Open the sidebar to change the target customer count, adoption rate, and
   annual spend. Results recalculate as you edit.
4. In the sidebar, expand **Sources and confidence**. Sourced estimates need a
   source name, URL, and date; assumptions need a written rationale.
5. Review the TAM cards, sensitivity chart, calculation steps, and input
   evidence in the dashboard.

The formula is:

```text
Target customers × adoption rate × annual spend per customer = annual TAM
```

The sample sector pack opens with editable example assumptions (10,000 target
customers, 25% adoption, and USD 12,000 annual spend per customer). These values
are illustrative only—not verified market facts or sourced estimates. Replace
them with researched values before presenting the resulting TAM. Sourced inputs
need a source name, URL, and date; assumptions need a written rationale.

The displayed range applies a 10% downside and 20% upside adjustment to the
base TAM. It is a scenario range, not a statistically derived confidence
interval. Sensitivity changes each input by ±10% independently.

## Share or deploy

The app is currently local and is not published on GitHub; `localhost` links
work only on your computer. To get a shareable web link:

1. Create a GitHub repository and upload the contents of the submission bundle.
2. Connect that repository to Streamlit Community Cloud and select `app.py`.
3. Deploy, then share the generated `streamlit.app` URL.

This publishing step requires your own GitHub/hosting account. Do not upload
`.env`; configure any optional `GEMINI_API_KEY` in the hosting provider's secret
settings instead.
