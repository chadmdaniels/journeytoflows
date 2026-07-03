# Synthetic Engagement Data: BYOM vs. Salesforce Personalization Divergence

A deterministic synthetic dataset for a fictional outdoor retailer ("NTO Adventures")
designed to make two next-gen Salesforce Marketing Cloud / Customer 360 products
produce **different predictions and recommendations for the same customers**:

1. **BYOM (Bring Your Own Model) in Data Cloud** — a propensity model trained on
   longitudinal *purchase history* (RFM-style features aggregated from order data),
   connected via Einstein Studio / Model Builder (SageMaker, Databricks, Vertex AI, etc.).
2. **Salesforce Personalization (Customer 360 app)** — real-time *behavioral affinity*
   computed from recent web engagement, catalog interactions, and session context.

The divergence is engineered through personas whose long-term purchase signal and
recent engagement signal deliberately disagree.

## Personas and expected divergence

| Persona | % | Purchase history | Recent engagement (90d) | BYOM predicts | Personalization recommends | Agree? |
|---|---|---|---|---|---|---|
| `loyal_drifter` | 15% | 5–9 orders in **anchor** category over 2 yrs | Last 21 days browsing **drift** category, incl. carts | Next-best-product in anchor category | Drift-category products (real-time affinity) | ❌ |
| `window_shopper` | 15% | **None** | Heavy browsing + cart abandons in one category | Low propensity → excluded from scored audience | Strong recs in browsed category, abandon triggers | ❌ |
| `lapsed_vip` | 10% | High LTV, big orders 6–18 mo ago | **Dormant** — zero web events | High-value win-back in historical category | No signal → popularity/trending fallback | ❌ |
| `discount_hunter` | 10% | Promo-only purchases (`PromoLineShare = 1.0`) | Shallow browsing spiking around promo emails | Propensity keyed to discount depth, not category | Weak scattered affinity → trending | ❌ |
| `new_visitor` | 20% | None; tenure ≤ 14 days | 1–2 recent sessions in one category | Cold start → near base-rate score | Immediate session-based affinity | ❌ |
| `omni_consistent` | 30% | Recent orders in anchor category | Browsing the **same** anchor category | Anchor category | Anchor category | ✅ control |

Every customer's `AnchorCategory` (what purchases point to) and `DriftCategory`
(what recent engagement points to) are recorded on the profile so demos can assert
which system should surface which category.

## Files

| File | Rows | Maps to |
|---|---|---|
| `customers.csv` | 500 | **Individual** DMO (profile ingestion) |
| `product_catalog.csv` | 60 | Personalization **catalog** / Product DMO — 6 categories × 10 products |
| `orders.csv` | ~3.5k | **Sales Order / Order Line** DMOs (flattened order lines, 24 months) |
| `web_engagement.csv` | ~12.4k | **Website Engagement** DMO / Personalization events (`page_view`, `product_view`, `add_to_cart`, 90 days) |
| `email_engagement.csv` | ~7.6k | **Email Engagement** DMO (`Send`/`Open`/`Click`, 12 campaigns over 90 days) |
| `byom_training_features.csv` | 500 | BYOM feature/training table — one row per customer with RFM, per-category spend, 30-day browse features, email rates, and `Label_PurchaseNext30d` |
| `expected_outcomes.csv` | 500 | Per-customer expected BYOM prediction vs. expected Personalization recommendation, with rationale and `Systems = DIVERGE/AGREE` |

Join key across all files: `IndividualId` (e.g. `IND-100042`). Products join on
`ProductId`; email additionally carries `EmailAddress` for contact-point unification.

## How to use in a demo

1. **Ingest** `customers`, `orders`, `web_engagement`, `email_engagement`, and
   `product_catalog` into Data Cloud via the Ingestion API or S3/GCS connector and
   map to the standard DMOs noted above.
2. **BYOM path**: train a propensity model on `byom_training_features.csv`
   (`Label_PurchaseNext30d` as target — note the label follows *purchase* behavior
   only, which is exactly why it disagrees with behavioral affinity). Register the
   endpoint in Einstein Studio (Model Builder), run batch/streaming inference, and
   write predictions back to the profile.
3. **Personalization path**: load the catalog, stream `web_engagement.csv` events
   (or replay them through the Personalization sitemap/beacon), and let affinity-based
   recipes (e.g., "recently viewed category", "cart abandon") drive recommendations.
4. **Compare** each system's output for the same `IndividualId` against
   `expected_outcomes.csv`. ~70% of customers should show divergent next-best-actions;
   the `omni_consistent` 30% is the control group where both systems agree.

## Demo talking points the data supports

- **Recency vs. history**: `loyal_drifter` shows why a purchase-trained model keeps
  recommending hiking gear to someone who has spent three weeks researching kayaks.
- **The invisible shopper**: `window_shopper` is invisible to purchase-based BYOM
  scoring but is Personalization's highest-intent audience.
- **Win-back vs. cold-start**: `lapsed_vip` is BYOM's best audience and
  Personalization's worst (no behavioral signal at all).
- **Signal fusion**: the gap motivates feeding Personalization affinities *into*
  BYOM features (columns `TopBrowseCategory30d`, `AddToCarts30d` are already in the
  feature table — retrain including them and watch the systems converge).

## Regenerating

```bash
python3 generate_engagement_data.py
```

Pure standard library (Python 3.8+). Fixed seed (`20260703`) and fixed as-of date
(`2026-07-01`) make output byte-for-byte reproducible. Adjust `N_CUSTOMERS`,
persona mix, categories, or campaign calendar at the top of the script.

All data is fully synthetic — names, emails, and domains are fabricated and any
resemblance to real persons is coincidental.
