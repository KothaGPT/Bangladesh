# bangladesh-cookbook

Recipe-driven dataset generation engine for the Bangladesh open-data
ecosystem. It loads `cookbooks/**/recipe.yaml` definitions, acquires source
data through bounded fixtures or the allowlisted downloader, executes
recipe transformation modules, runs quality profiles, and stages validated
datasets with reproducibility manifests.

Generated datasets remain `unverified`/`development` until a human reviews
source licensing and data quality and explicitly promotes them into
`datasets/`.
