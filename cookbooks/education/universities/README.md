# Copyright (c) KhulnaSoft, Ltd. All rights reserved.
# SPDX-FileCopyrightText: 2026 KhulnaSoft, Ltd.
# SPDX-License-Identifier: MIT

# Universities of Bangladesh

Cookbook recipe `bd.education.universities` generates `datasets/education/universities/`.

## Run

```bash
uv run bangladesh cookbook run bd.education.universities
uv run bangladesh cookbook report bd.education.universities
```

The fixture under `fixtures/` is a Wikidata SPARQL extract used for offline,
deterministic tests. Replace `source.access` with `download` or `manual` and an
approved source before publishing verified data.
