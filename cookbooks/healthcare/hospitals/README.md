# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Hospitals in Bangladesh

Cookbook recipe `bd.healthcare.hospitals` generates `datasets/healthcare/hospitals/`.

## Run

```bash
uv run bangladesh cookbook run bd.healthcare.hospitals
uv run bangladesh cookbook report bd.healthcare.hospitals
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
