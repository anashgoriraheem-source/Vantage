# data/ — local runtime data (Phase 1)

`raw/ processed/ analytical/ models/` hold local generated data only; contents are
not committed (see root `.gitignore`). This is distinct from the research corpus in
`22_DATA/` (registers, dictionaries, future curated datasets). Phase 1 creates no
market datasets and fabricates none. Never commit secrets, licensed raw exchange
data, or `.env` files here.
