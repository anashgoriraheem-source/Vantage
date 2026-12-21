# Corporate Actions (Phase 2 infrastructure)

`corporate_actions` table: SPLIT/BONUS/DIVIDEND/RIGHTS/MERGER/DEMERGER/DELISTING/
SYMBOL_CHANGE etc stored as typed rows (ex_date, record_date, ratio, amount,
currency, details_json) unique per provider+instrument+type+ex_date; read via
`GET /instruments/{id}/corporate-actions`. Adjustment policy: original provider
values are preserved RAW; `adj_close` is stored ONLY when the provider supplies
it, with `adjustment_status=PROVIDER_ADJUSTED` (else UNADJUSTED). VANTAGE does
NOT compute its own split/dividend adjustments in Phase 2 and never invents
factors — reconciliation against provider-adjusted series is therefore
provider-methodology-dependent and labelled as such. Phase 4 (quant) owns
adjustment-factor engineering using these stored actions.
