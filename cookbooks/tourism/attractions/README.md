# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Tourist Attractions in Bangladesh

Cookbook recipe `bd.tourism.attractions` generates `datasets/tourism/attractions/`.

## Run

```bash
uv run bangladesh cookbook run bd.tourism.attractions
uv run bangladesh cookbook report bd.tourism.attractions
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
