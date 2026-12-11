# Prism Sprint 2.0 — Supporting Documentation

## Solution overview

The AI Market Sizing Tool is a reusable Streamlit dashboard for building
transparent, bottom-up total addressable market (TAM) estimates. This submission
is configured with a KSA real-estate example: residential property-management
services for residential landlords and property owners in Saudi Arabia.

The estimate measures potential **property-management service revenue**. It is
not the value of Saudi Arabia's real-estate assets, property sales, or rental
market.

## Methodology

The example uses a bottom-up formula:

```text
Eligible properties
× property-management adoption rate
× annual management fee per property
= annual service TAM
```

The unit check is:

```text
properties × fraction × SAR/property/year = SAR/year
```

Python performs the arithmetic in `engine.py`. AI is not used to calculate the
result. The app extracts common scope details locally from the user's sentence;
optional Gemini features can suggest research drivers or explain a result when
the user supplies an API key.

## Sample assessment

**Scope:** residential property-management services · Saudi Arabia (KSA) ·
residential landlords and property owners · 2025 · SAR.

| Input | Value | Classification | Evidence note |
|---|---:|---|---|
| Eligible residential properties | 10,000 properties | Assumption | Illustrative placeholder; not a sourced KSA property count. |
| Property-management adoption rate | 25% | Assumption | Illustrative placeholder; not a measured adoption rate. |
| Annual management fee per property | SAR 3,600/property/year | Assumption | Illustrative placeholder; SAR 300/month is used only to make the annual arithmetic easy to follow. |

No external market figures or citations were used to produce this sample. The
values above must not be presented as verified KSA market facts.

### Reproducible calculation

1. Eligible properties expected to use the service:
   `10,000 × 0.25 = 2,500 properties`.
2. Annual service revenue opportunity:
   `2,500 × SAR 3,600 = SAR 9,000,000/year`.
3. **Illustrative base TAM: SAR 9.0M/year.**

### Scenario range

The dashboard applies a 10% downside and a 20% upside adjustment to the base:

| Scenario | Calculation | Result |
|---|---|---:|
| Low | SAR 9.0M × 0.90 | SAR 8.1M/year |
| Base | SAR 9.0M | SAR 9.0M/year |
| High | SAR 9.0M × 1.20 | SAR 10.8M/year |

This is an illustrative scenario range, not a confidence interval or
probability-based forecast.

### Sensitivity

The dashboard changes one input at a time by ±10%, holding the other two fixed.
Because the formula is linear, each input independently moves this example from
SAR 8.1M to SAR 9.9M/year. This is not a combined scenario and does not measure
the probability that any input is correct.

## Evidence and assumptions

All three numerical inputs in the sample are classified as **Assumption** and
include explanatory notes in the sector pack. They have no source URL or source
date because they are not sourced values.

For a researched estimate:

- Mark an input **Sourced** or **Estimate** and record its source name, direct
  URL, and publication/access date.
- Mark an input **Assumption** when using a proxy or judgment, and explain its
  basis in the notes.
- Treat any **AI estimate - unverified** as uncertain until independently
  checked. Do not use an AI suggestion as a citation.

The dashboard flags missing source details, missing assumption rationales, and
unverified AI estimates. It does not retrieve or validate external sources.

## Reuse and operation

The KSA service selector includes residential and commercial property
management, residential and commercial brokerage, property valuation, facility
management, and a custom-service option. Scope fields remain editable. Selecting
a new service or market clears prior sizing assumptions so figures from one
segment are not silently reused for another.

Run the app from the extracted project folder:

```powershell
py -3.10 -m pip install -r requirements.txt
py -3.10 -m streamlit run app.py
```

Sentence parsing and deterministic calculations work without an API key.
Optional Gemini research suggestions and result explanations require a
user-provided `GEMINI_API_KEY`; this key is not included in the submission.

## Known limitations and next improvements

- The sample contains no verified KSA property counts, adoption data, or
  management-fee benchmarks. Replace the illustrative inputs with public,
  appropriately licensed, traceable data before making a market claim.
- Local sentence parsing uses rules and may miss or misclassify unfamiliar
  wording. Review the extracted scope before calculating.
- The generic customer × adoption × annual spend model assumes a consistent
  annual fee per serviceable property/customer. Brokerage and transaction-based
  services may require a transaction-volume or commission-based method.
- The low/base/high adjustments are fixed scenario assumptions, not statistical
  confidence bounds.
- Potential improvements include connecting approved public datasets, adding
  geography-specific source packs, and supporting alternative sizing methods
  for transaction-based real-estate services.
