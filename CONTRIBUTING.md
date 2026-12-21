# Contributing to VANTAGE-RESEARCH-INTELLIGENCE

## Documentation standards

- Every document states scope, period, as-of date, sources, and limitations.
- Use precise financial terminology; define non-standard terms on first use.
- Keep figures traceable: data → script → stated result. No chat-only numbers.
- Update `VALIDATION/RESEARCH_PROGRESS_TRACKER.md` and
  `00_PROJECT_MANAGEMENT/GITHUB_SYNC_STATUS.md` at each milestone.

## Source verification

- Primary sources first (regulator/exchange/central-bank/statistics/company/
  index-provider). Record publisher, series, retrieval date, licence.
- Secondary sources only with stated limitations; never treat another AI
  model's agreement as verification. Never invent statistics, dates, or citations.
- Causal claims need sourced evidence or must be labelled as interpretation/hypothesis.
- State data-quality limits and look-ahead/survivorship handling explicitly.

## Research contributions

- One milestone = one reviewable commit with a meaningful message
  (`research: …`, `data: …`, `validation: …`, `docs: …`), pushed and verified
  on the remote (see README §14). Never commit secrets/`.env`/keys (`.gitignore`).
- Do not silently overwrite verified data: propose the correction, cite the
  primary source, and log before/after in the tracker change-log.
- Large/licensed datasets: do not commit copies; register external location,
  retrieval procedure, and permission instead.

## Licensing — read before adding content

No `LICENSE` file is committed at initiation, deliberately: applying an
open-source licence to third-party datasets or copyrighted material without an
ownership/rights review could misrepresent rights. Until the project owner
records a licence decision here (and in README §11), treat contents as
**all rights reserved by the owner** and do not reuse third-party material
beyond its own licence/permission. Adding a `LICENSE` requires owner approval.
