# Market Overview

Endpoints: `/intelligence/market/overview|direction|breadth|conditions`
(optional `instrument_id`, `benchmark_id`, `window`, `as_of`).
Direction: OLS slope t-stats per horizon (short/window/long sessions;
|t|≥2 strong, ≥1 weak, else flat) + SMA position + horizon consistency share.
Breadth: advancing/declining/unchanged on latest stored bars, AD ratio
(null when decliners=0), % above SMA50, window new highs/lows — over the
STORED universe only, labelled as such (live dev DB: 1 instrument).
Conditions: regime labels + volatility classification + participation bands
(≥10 instruments required for strong/weak labels, else PARTICIPATION_UNKNOWN).
