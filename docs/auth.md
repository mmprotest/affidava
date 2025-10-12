# Authentication & Authorisation

Affidava supports two authentication modes:

1. **OIDC (recommended)** – Validates JWT bearer tokens issued by your identity provider and enforces role-based access control.
2. **API key** – Legacy service-to-service access. Requests include `X-API-KEY`. When `AUTH_MODE=apikey`, responses include a `Deprecation` header pointing to this document and admin routes remain disabled when `ENVIRONMENT=prod`.

> ℹ️ **Production hardening** – Setting `ENVIRONMENT=prod` forces `AUTH_MODE=oidc` at boot. The process aborts if OIDC is not configured, preventing accidental deployment of API-key-only access in regulated environments.

## OIDC Configuration

Set the following environment variables (see `.env.example`):

```bash
OIDC_ISSUER=https://login.microsoftonline.com/<tenant_id>/v2.0
OIDC_AUDIENCE=api://affidava
OIDC_JWKS_URL=https://login.microsoftonline.com/<tenant_id>/discovery/v2.0/keys
OIDC_ALLOWED_GROUPS=Affidava-Admins,Affidava-Users
OIDC_ROLE_MAP={"Affidava-Admins": "admin", "Affidava-Users": "user"}
AUTH_MODE=oidc
```

`OIDC_ROLE_MAP` should be JSON mapping Azure AD / Entra groups to application roles (`admin`, `user`, `read_only`). The dependency `require_user()` maps claims from the `roles` or `groups` token field to the correct RBAC role. Requests lacking the required role receive `403 Forbidden`.

### Azure AD / Entra Setup

1. Register a new App in Entra ID and expose an API scope (e.g. `api://affidava/.default`).
2. Enable group claims in the token (`Security > Token configuration`).
3. Assign users or groups to the App with the appropriate app roles.
4. Copy the tenant-specific issuer and JWKS URL into the environment variables above.
5. Configure token lifetime and rotation policies: 60-minute access tokens and 24-hour refresh tokens are a good baseline. Ensure the issuer publishes fresh signing keys at least every 24 hours and subscribe to key rollover notifications.

### Example Request

```bash
TOKEN=$(az account get-access-token --resource api://affidava --query accessToken -o tsv)

curl -H "Authorization: Bearer $TOKEN" \
     -H "X-Request-Id: demo" \
     https://affidava.example.com/admin/config
```

Successful responses include `X-Authenticated-User` and `X-Request-Id` headers for correlation.

## RBAC Summary

| Role       | Capabilities |
|------------|--------------|
| `admin`    | Full access to `/admin` endpoints, prompt/model management, export logs |
| `user`     | Access to `/chat`, `/index`, `/office` routes |
| `read_only`| Authenticated but limited to read operations |

## API Key Migration

API keys remain available for backward compatibility but are slated for removal. Rotate services to OIDC by issuing client credentials tokens and set `AUTH_MODE=oidc`. Audit logs capture hashed principal IDs instead of raw API keys and redact preview text to avoid leaking client matter names.

## Token Handling in Office Add-ins

The Office task panes run inside an embedded browser. They acquire OIDC tokens via Office SSO APIs, store them in the add-in's memory (not `localStorage`), and silently renew tokens five minutes before expiry. When a refresh attempt fails (for example, the user is offline), the add-in surfaces a banner prompting the user to re-authenticate and gracefully degrades by disabling draft actions until a new token is issued.
