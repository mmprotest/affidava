# Lexbox → Affidava Migration Guide

This guide documents the rename of the project, packages, and deployment
artifacts from **Lexbox** to **Affidava**. Apply these steps when rolling the
rename into downstream environments.

## Breaking Changes

* The Python package has moved from `lexbox` to `affidava`. Update imports.
* All CLI entry points now use the `affidava` command instead of `lexbox`.
* Environment variables adopt the `AFFIDAVA_` prefix.
* Docker images, compose services, and container labels use `affidava`.
* Office add-ins ship with new manifest IDs; previously sideloaded instances
  must be reinstalled.

## CLI Updates

```bash
# old
lexbox --help

# new
affidava --help
```

## Environment Variables

| Old Prefix   | New Prefix    |
|--------------|---------------|
| `LEXBOX_`    | `AFFIDAVA_`   |

Update configuration files, deployment manifests, and secret stores to use the
new prefix.

## Python Imports

```python
# old
from lexbox.api import Client

# new
from affidava.api import Client
```

A temporary shim package named `lexbox` is published to PyPI. It depends on
`affidava` and issues a `DeprecationWarning` on import. Plan to migrate off the
shim before its announced end-of-life.

## Docker Images & Compose Services

Update image tags and container references:

* `mmprotest/lexbox` → `mmprotest/affidava`
* `container_name: lexbox` → `container_name: affidava`

Rebuild and redeploy containers after updating compose files:

```bash
docker compose pull
docker compose up -d --force-recreate
```

## Office Add-ins

Word and Outlook manifests have been updated to reference Affidava branding and
a newly generated GUID (`5eff1d2b-8d38-42d6-9907-681d0ff0a65e`). Any sideloaded
add-ins must be removed and reinstalled to pick up the new identifier.

## Repo Rename Checklist

After merging the rename branch:

1. Rename the GitHub repository to `affidava` via the repository settings UI.
2. Update repository description and topics to reflect the new branding.
3. Confirm the default branch remains `main`.
4. Re-apply branch protection rules to `main` if required.
5. Create the GitHub release `vX.Y.0` titled "First Affidava release".
6. Publish the `affidava` package to PyPI.
7. Publish the final `lexbox` shim package to PyPI and communicate its EOL.
