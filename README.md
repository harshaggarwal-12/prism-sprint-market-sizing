# AI Market Sizing Tool

A reusable, bottom-up TAM prototype. Python performs all calculations; optional
local parsing extracts market details from a sentence without a key. Optional
Gemini features suggest unverified research drivers and explain a completed
result.

## Run locally

From this folder, install the packages and start the app:

```powershell
py -3.10 -m pip install -r requirements.txt
py -3.10 -m streamlit run app.py
```

AI features are optional. The calculator works without an API key. To enable
Gemini, set `GEMINI_API_KEY` in a local `.env` file; never commit that file.

## Use the dashboard

1. Type a sentence such as “What is the annual TAM for residential property
   management services for landlords in KSA in 2025?” and select **Use this
   sentence**. Common fields are parsed locally; no API key is needed.
2. Choose a KSA real-estate service preset or **Other / custom service**. Presets
   include residential and commercial property management, residential and
   commercial brokerage, valuation, and facility management. The service,
   geography, segment, year, and currency fields remain editable.
3. Answer the three visible sizing questions: eligible properties/customers,
   expected adoption rate, and annual spend per adopting property/customer.
   Choosing a new service or market clears prior assumptions to prevent
   reusing figures from a different segment. The TAM recalculates when all
   three inputs are provided.
4. In the sidebar, expand **Sources and confidence**. Sourced estimates need a
   source name, URL, and date; assumptions need a written rationale.
5. Review the TAM cards, sensitivity chart, calculation steps, and input
   evidence in the dashboard.

The formula is:

```text
Target customers × adoption rate × annual spend per customer = annual TAM
```

See [SUPPORTING_DOCUMENTATION.md](./SUPPORTING_DOCUMENTATION.md) for the worked
KSA example, evidence classifications, sensitivity details, and limitations.

## Sample output: KSA residential property management

| Scope / input | Value | Evidence type |
|---|---:|---|
| Geography and base year | Saudi Arabia, 2025 | Scope |
| Service / customer segment | Residential property management / landlords and property owners | Scope |
| Eligible properties | 10,000 properties | Illustrative assumption |
| Property-management adoption | 25% | Illustrative assumption |
| Annual fee per property | SAR 3,600/property/year (SAR 300/month for demonstration) | Illustrative assumption |

Calculation: `10,000 properties × 25% × SAR 3,600/property/year = SAR 9,000,000/year`.

The dashboard displays SAR 8.1M / SAR 9.0M / SAR 10.8M as low / base / high,
using a 10% downside and 20% upside scenario adjustment. Its one-at-a-time
sensitivity view changes each input by ±10% independently.

**Important:** these are demonstration assumptions, not sourced KSA statistics
or a defensible estimate of the actual market. No external market figures or
citations are used for this sample. Replace the assumptions with public,
traceable inputs before presenting a market estimate. For sourced inputs, enter
the source name, URL, and date in **Sources and confidence**; for assumptions,
write the rationale there.

## Known limitations

- The default KSA values are placeholders; the app does not contain verified
  property counts, management fees, or adoption data.
- Sentence parsing is local, rule-based, and limited to common wording. Review
  and correct the editable scope fields.
- The app does not fetch or verify market sources. Optional Gemini suggestions
  require an API key and are unverified until independently checked.
- The bottom-up formula assumes a consistent annual spend per customer/property.
  Brokerage or transaction-based services may need a different input definition.
- Low/base/high values are scenario adjustments, not confidence intervals.

## Share

The source code is public on
[GitHub](https://github.com/harshaggarwal-12/prism-sprint-market-sizing).
The interactive app is not hosted as a public web page. To share the tool as a
ZIP, recipients can extract it, install `requirements.txt`, and run:

```powershell
py -3.10 -m pip install -r requirements.txt
py -3.10 -m streamlit run app.py
```

The calculator works without an API key. Keep `.env` and
`.streamlit/secrets.toml` out of shared source bundles.
