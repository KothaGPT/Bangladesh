# Architecture

The workspace contains independently buildable packages: schemas, offline data,
SDK, catalog, search, CLI, and API. The dependency direction is from shared
contracts to data/SDK and then optional applications.
