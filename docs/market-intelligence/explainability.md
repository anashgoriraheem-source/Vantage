# Explainability

Every intelligence response is the Part-13 envelope: analysis_type,
instrument_id, benchmark, observation_window, result{…calculated fields},
interpretation (template generated FROM those fields in
`intelligence/explainability.py` — signs/thresholds quoted, never
contradicting numbers), data_quality, limitations[] (adjustment status,
provider mix, coverage caveats from stored flags), methodology_version,
calculated_at (UTC), config_hash, and for POST /analyze: analysis_id+cached.
`GET /intelligence/methodologies` lists formula/inputs/limitations per type.
No causal language is generated anywhere.
