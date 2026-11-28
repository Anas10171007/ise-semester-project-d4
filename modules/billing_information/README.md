# Billing Information

**Status:** Slice 02 + Slice 11 implemented.

## Responsibility (architecture.md §5, ADR-002, ADR-005)
Selected electricity provider information and verified tariff information; billing explanations.

## Slice 02
Provider catalog + optional selection + `tariff_verification`; EC-45 clears on provider change. See prior.

## Slice 11 implemented
- `billing_tariff` table (owned). **Local curated dataset structure**; verified residential slab/tariff + **explicit verified_at + source_reference + scope_caveat + applicable + eligibility_verified**. 
- **NO shipped invented verified provider tariff facts; no official applicable source; PRD OQ-01/OQ-02/OQ-08/OQ-13 remain open; nothing invented.** verified tariff only added explicitly with provenance (`add_verified_tariff` requires source + verified_at). 
- **`get_billing_explanation`.** **FR-08/BR-11:** explain billing ONLY when selected provider has **verified + applicable** tariff + eligibility; **disclose missing/unverified/outdated/unavailable + no universal coverage; no guaranteed bill amount/protected-status/recovery/savings; no unverified protected-status/6-month recovery; no provider facts invented;** 
- **EC-45 provider change clears old-provider verification (slice-2); re-check applicability; old provider not applied to new; history not rewritten.** `profile_verified` + selected match. 
- **`protected_status_claimed` only if verified;** not inferred. 
- **No external tariff service / provider API; no smart-meter (ADR-005); no verified provider list shipped.** 
- **Forecasting must NOT depend on tariff availability (FR-08.3).** app-workflows `get_billing_explanation`. 
- verified providers (e.g. IESCO/LESCO) NOT claimed verified without official source; marked unverified. (checklist example vs AGENTS/ADR-009 OQ-01/13 open; flagged.) 
