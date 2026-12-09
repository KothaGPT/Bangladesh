# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Government Ministries of Bangladesh

Cookbook recipe `bd.government.ministries` generates `datasets/government/ministries/`.

## Run

```bash
uv run bangladesh cookbook run bd.government.ministries
uv run bangladesh cookbook report bd.government.ministries
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
