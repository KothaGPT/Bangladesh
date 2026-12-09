# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# District Population History of Bangladesh

Cookbook recipe `bd.census.district-population-history` generates `datasets/census/district-population-history/`.

## Run

```bash
uv run bangladesh cookbook run bd.census.district-population-history
uv run bangladesh cookbook report bd.census.district-population-history
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
