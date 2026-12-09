# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Power Stations in Bangladesh

Cookbook recipe `bd.energy.power-plants` generates `datasets/energy/power-plants/`.

## Run

```bash
uv run bangladesh cookbook run bd.energy.power-plants
uv run bangladesh cookbook report bd.energy.power-plants
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
