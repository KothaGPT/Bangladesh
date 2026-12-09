# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Agricultural Research Institutes of Bangladesh

Cookbook recipe `bd.agriculture.research-institutes` generates `datasets/agriculture/research-institutes/`.

## Run

```bash
uv run bangladesh cookbook run bd.agriculture.research-institutes
uv run bangladesh cookbook report bd.agriculture.research-institutes
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
