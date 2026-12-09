# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Tropical Cyclones Affecting Bangladesh

Cookbook recipe `bd.weather.tropical-cyclones` generates `datasets/weather/tropical-cyclones/`.

## Run

```bash
uv run bangladesh cookbook run bd.weather.tropical-cyclones
uv run bangladesh cookbook report bd.weather.tropical-cyclones
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
