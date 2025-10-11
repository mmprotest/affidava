# Affidava Migration Guide

This document records the required manual steps and key breaking changes when
migrating the project from **Lexbox** to **Affidava**.

## Breaking Changes

* All library imports have moved from `lexbox` to `affidava`.
* Command line usage now relies on the `affidava` executable instead of `lexbox`.
* Environment variables adopt the `AFFIDAVA_` prefix.
* Docker images, compose services, and container labels use the `affidava`
  identifier.
* Office add-ins ship with a new manifest ID. Previously sideloaded add-ins
  must be reinstalled.

## CLI Updates

```bash
# old
lexbox --help

# new
affidava --help
```

Replace any downstream scripts referencing `lexbox` with `affidava`.

## Environment Variables

| Old Prefix | New Prefix |
|------------|------------|
| `LEXBOX_`  | `AFFIDAVA_` |

Update configuration files, deployment manifests, and secrets management to
use the new prefix.

## Python Imports

```python
# old
from lexbox.api import Client

# new
from affidava.api import Client
```

The deprecation shim (`pip install lexbox`) re-exports public symbols from
`affidava` but will be removed after the announced EOL date.

## Docker Images & Compose Services

Update image tags and container references:

* `mmprotest/lexbox` → `mmprotest/affidava`
* `container_name: lexbox` → `container_name: affidava`

Rebuild and redeploy containers after the rename:

```bash
docker compose pull
docker compose up -d --force-recreate
```

## Office Add-ins

New manifest GUIDs are generated during the migration. Any sideloaded add-ins
will need to be reinstalled after deployment of the Affidava manifests.

## Deprecation Shim

A compatibility package named `lexbox` is published to PyPI. It depends on
`affidava` and warns on import. Upgrade to `affidava` as soon as possible.

## Repo Rename Checklist

After merging the rename branch:

1. Rename the GitHub repository to `affidava` via the repository settings UI.
2. Update repository description and topics to reflect the new branding.
3. Confirm the default branch remains `main`.
4. Re-apply branch protection rules to `main` if required.
5. Create the GitHub release `vX.Y.0` titled "First Affidava release".
6. Publish the `affidava` package to PyPI.
7. Publish the final `lexbox` shim package to PyPI and communicate its EOL.
