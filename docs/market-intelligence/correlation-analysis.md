# Correlation & Relationships

`GET /intelligence/relationships/correlation?instrument_id=&other_id=` and
`/relative-performance`. Returns are inner-joined on common trading dates —
mismatched dates are excluded, never filled (aligned count + first/last
dates reported). Pearson, Spearman (average-rank Pearson), daily covariance,
rolling-20 Pearson. <3 aligned pairs or zero variance → nulls with limitation
notes. Relative performance reports own-window returns AND the aligned-date
cumulative difference (preferred when calendars differ). Association only.
