# Office Add-ins: Enterprise Deployment

Affidava ships an Office Add-in for Word and Outlook. Enterprises typically deploy via the Microsoft 365 admin center.

## Centralized Deployment

1. Sign in to the Microsoft 365 admin center with global admin privileges.
2. Navigate to **Settings > Integrated apps > Add-ins** and choose **Deploy Add-in**.
3. Upload the production manifest (`office/manifest.prod.xml`) and assign it to the desired users or groups.
4. Review permissions (SAML/OAuth endpoints, external domains) before final confirmation.

Deployment propagates within a few hours. Users will see Affidava listed in the Office ribbon.

## Manifest Highlights

The production manifest enforces a locked-down Content Security Policy:

```
Content-Security-Policy: default-src 'self';
  connect-src 'self' https://login.microsoftonline.com https://affidava.example.com;
  frame-ancestors 'self' https://*.officeapps.live.com;
  script-src 'self' 'sha256-<hash-of-bundle>';
  img-src 'self' data:;
```

Endpoints must use HTTPS. Update the `<SourceLocation>` URLs to match your deployment domain and regenerate the script hash whenever the bundled JavaScript changes.

## Telemetry Toggle

Set `OFFICE_TELEMETRY_ENABLED=false` in the environment to disable optional telemetry features exposed to the add-in. The web application respects this flag when rendering Office-specific routes and omits telemetry JavaScript entirely under this setting.

## Sideloading for Testing

1. Enable developer mode in Office (Word > Options > Trust Center > Trust Center Settings > Trusted Add-in Catalogs).
2. Place the development manifest in a shared folder and add the share to the Trusted Catalog list.
3. Restart Word/Outlook and use **Insert > Add-ins > My Add-ins** to sideload.

## Production Readiness Checklist

- ✅ Manifest references HTTPS endpoints only
- ✅ Domains whitelisted in CSP align with deployment environment
- ✅ OIDC configuration matches production tenants
- ✅ Telemetry settings reviewed (`OFFICE_TELEMETRY_ENABLED`)
- ✅ Health endpoints (`/livez`, `/readyz`) reachable from load balancers
- ✅ Task pane caches tokens in memory only; refresh flow triggers five minutes pre-expiry
- ✅ Offline banner tested—add-in must prompt to re-authenticate when tokens expire mid-draft
