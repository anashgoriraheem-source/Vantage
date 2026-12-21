# Intelligence API Reference

Base `/api/v1/intelligence`. Common optional query params: `window`
(sessions, default 60), `benchmark_id`, `as_of` (ISO date), `instrument_id`
where shown. Errors: 404 unknown instrument/analysis, 422
INSUFFICIENT_DATA/BENCHMARK_MISSING with details — never fabricated values.

- Market: GET market/overview, market/direction, market/breadth, market/conditions
- Instruments: GET instruments/{id}/overview|performance|trend|momentum|volatility|relative-strength|volume
- Sectors: GET sectors/overview|performance|rotation|strength|correlation
- Regimes: GET regimes/current|history?limit=|transitions
- Anomalies: GET anomalies|anomalies/price|anomalies/volume|anomalies/volatility (?instrument_id= required)
- Relationships: GET relationships/correlation?instrument_id=&other_id= ; relationships/relative-performance?instrument_id=&benchmark_id=
- Analysis: POST analyze {analysis_type,instrument_id?,benchmark_instrument_id?,observation_window,as_of?,provider_id?,min_observations?} → persists + caches by config_hash+data fingerprint; GET analysis/{id}; GET methodologies

Full Phase-3 endpoint list implemented; sector/regime-history endpoints
return honest insufficient-data when stored coverage cannot support them.
