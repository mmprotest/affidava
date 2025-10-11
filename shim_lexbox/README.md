# Lexbox Compatibility Shim

This package keeps the legacy `lexbox` import path working after the project was
renamed to **Affidava**.

## Usage

Install the new package directly whenever possible:

```bash
pip install affidava
```

If you cannot migrate immediately, installing `lexbox` will pull in `affidava`
and forward all public imports. A deprecation warning is emitted at import time
and printed to stderr to ensure visibility.

## Support window

The shim will receive only critical fixes and will be removed after
**2025-03-31**. Plan your upgrades accordingly.
