# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Heritage Sites in Bangladesh

Cookbook recipe `bd.culture.heritage-sites` generates `datasets/culture/heritage-sites/`.

## Run

```bash
uv run bangladesh cookbook run bd.culture.heritage-sites
uv run bangladesh cookbook report bd.culture.heritage-sites
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
