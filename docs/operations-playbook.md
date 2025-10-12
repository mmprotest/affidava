# Operations Playbook

This playbook covers day-2 operations for Affidava deployments in regulated environments.

## 1. Credential Rotation

1. Rotate IdP client secrets (OIDC) every 90 days.
   - Update secrets in your secret manager.
   - Trigger a rolling restart of the API deployment.
   - Run `make smoke` to ensure `/chat` continues to return citations.
2. Rotate OpenAI/Ollama API keys on the same cadence.
   - Update Helm values or Kubernetes secrets.
   - Clear the runtime cache via `/admin/switch-model` (if admin routes enabled) or redeploy.
3. Revoke API keys immediately when a service account is decommissioned.

## 2. Database Maintenance

- **Backups** – Nightly logical dumps (`pg_dump`) plus WAL archiving for point-in-time recovery. Verify restore by provisioning a temporary database weekly and running the smoke test suite against it.
- **Vacuuming** – Enable autovacuum and schedule manual `VACUUM ANALYZE` during low-traffic windows to keep `document_chunks` performant.
- **Retention** – When a client requests erasure, delete rows by `metadata->>'doc_id'` and re-run the indexer on remaining documents.

## 3. Vector Index Rebuild

1. Export the canonical source documents from your DMS.
2. Run `python scripts/load_sample_docs.py <path>` (or your customised loader) in a maintenance window.
3. Monitor `indexed_documents` log events to confirm chunk counts.
4. Run `make eval` and `make smoke` after ingesting to confirm retrieval/grounding metrics.

## 4. Incident Response Checklist

- Contain: revoke compromised tokens, disable admin routes (`ENABLE_ADMIN_ROUTES=false`), and block suspicious IPs at the ingress.
- Eradicate: patch vulnerable dependencies, rotate secrets, and clear cached LLM providers with `POST /admin/switch-model` (if enabled).
- Recover: redeploy clean images (verify Cosign signatures), restore from backups if data corruption occurred, and rebuild the index.
- Post-Incident: file PIR within five business days and update this playbook with lessons learned.

## 5. Monitoring & Alerts

- Alert on:
  - 5xx rate above 1% over 5 minutes
  - `/readyz` failures lasting more than 60 seconds
  - Rate limit 429 spikes (potential abuse)
  - Audit stream gaps greater than 5 minutes
- Use the OTLP collector to forward traces to your SIEM with DLP scans enabled.
- Enable Prometheus `ServiceMonitor` and wire dashboards showing latency, token usage, and retrieval hit-rate.

## 6. Compliance Tasks

- Review audit exports monthly; archive to immutable storage and confirm retention policies align with OAIC/ACSC guidance.
- Maintain DPAs with any external LLM vendors; review data residency commitments annually.
- Document client data location (region, cloud provider) and include in engagement letters.

## 7. Testing & Release

- Pre-release checklist:
  1. `make lint && make type`
  2. `make test`
  3. `make eval`
  4. `make smoke`
- Tag releases after all checks pass, generate SBOM (`syft`) and push Cosign signatures.
- Update the change log and notify stakeholders of significant prompt/model changes with evaluation deltas.

## 8. Disaster Recovery Drill (Quarterly)

1. Simulate loss of primary database.
2. Restore from the latest backup to a staging environment.
3. Rebuild the vector index using the restore.
4. Run `make smoke` against the staging environment.
5. Record time-to-recover and gaps; adjust runbooks accordingly.

## 9. Support Escalation

- Primary contact: security@affidava.example (24/7 on-call rotation).
- Escalate via phone (see contract) for Severity 1 incidents.
- Provide request ID (`X-Request-Id`) and audit event hashes when opening tickets to expedite triage.

Maintain this playbook alongside your firm's internal IR and change-management procedures.
