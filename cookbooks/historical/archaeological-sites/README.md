# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Archaeological Sites in Bangladesh

Cookbook recipe `bd.historical.archaeological-sites` generates `datasets/historical/archaeological-sites/`.

## Run

```bash
uv run bangladesh cookbook run bd.historical.archaeological-sites
uv run bangladesh cookbook report bd.historical.archaeological-sites
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
