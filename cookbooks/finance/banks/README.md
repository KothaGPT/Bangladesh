# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Banks in Bangladesh

Cookbook recipe `bd.finance.banks` generates `datasets/finance/banks/`.

## Run

```bash
uv run bangladesh cookbook run bd.finance.banks
uv run bangladesh cookbook report bd.finance.banks
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
