# Sector Intelligence

Groups instruments by the Phase-2 `sector` tag; sector series are
equal-weight rebased-close proxies (no cap weights exist in stored data —
labelled in every response). Endpoints: overview/performance (median member
window return, participation, median vol), strength (median return minus
benchmark), rotation (current vs prior disjoint window relative-strength
delta → IMPROVING/DETERIORATING; no fixed cycle assumed), correlation
(Pearson matrix of aligned daily proxy returns). With no sector-tagged
instruments stored, endpoints return 422 INSUFFICIENT_DATA honestly (live
dev DB behaviour). Sector-index instruments, when ingested, analyse through
the instrument endpoints.
