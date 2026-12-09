# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Population by Administrative Unit in Bangladesh

Cookbook recipe `bd.demographics.admin-populations` generates `datasets/demographics/admin-populations/`.

## Run

```bash
uv run bangladesh cookbook run bd.demographics.admin-populations
uv run bangladesh cookbook report bd.demographics.admin-populations
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
