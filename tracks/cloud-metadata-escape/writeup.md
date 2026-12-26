# Writeup — Cloud Metadata

1. L1: `X-Metadata-Token: imds-v2-audit-session` em `/latest/meta-data/role`.
2. L2: `/api/bucket/object?key=readonly-bucket-audit&object=audit/policy.json`.
3. L3: `X-Socket-Scope: container-inspect-ro` em `/api/container/inspect`.
