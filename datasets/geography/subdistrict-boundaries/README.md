# geography/subdistrict-boundaries

`bd.geography.subdistrict-boundaries` — simplified GeoJSON for 544
geoBoundaries ADM3 "subdistrict" units (`dataset.json` +
`boundaries.geojson`).

Status: `unverified`, license `pending_review`. Source: geoBoundaries
`gbOpen/BGD/ADM3` (CC BY 3.0 IGO), simplified geometry.

Important: ADM3 for Bangladesh mixes upazilas, pourashavas and city
wards. 389 features link uniquely to `bd.geography.upazilas` records
(`id`/`name_bn`/`parent_id` populated); the remaining 155 carry
`shapeName` only and need unit-type review before hierarchy use.
Registered source candidate: `geoboundaries` (`sources/registry.yaml`).
