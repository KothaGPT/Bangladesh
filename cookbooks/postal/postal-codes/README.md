# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Postal Codes of Bangladesh

Cookbook recipe `bd.postal.postal-codes` generates `datasets/postal/postal-codes/`.

## Run

```bash
uv run bangladesh cookbook run bd.postal.postal-codes
uv run bangladesh cookbook report bd.postal.postal-codes
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
