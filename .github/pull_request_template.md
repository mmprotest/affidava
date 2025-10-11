## Summary

* Rename the project from **Lexbox** to **Affidava**.
* Update code, docs, packaging, and deployment assets to use the new name.
* Provide migration guidance and a compatibility shim for the legacy package.

## Testing

- [ ] `bash tools/rename_affidava.sh --apply`
- [ ] `python -m build`
- [ ] `pytest -q`
