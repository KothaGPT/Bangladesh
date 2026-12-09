# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Businesses in Bangladesh

Cookbook recipe `bd.economy.businesses` generates `datasets/economy/businesses/`.

## Run

```bash
uv run bangladesh cookbook run bd.economy.businesses
uv run bangladesh cookbook report bd.economy.businesses
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
