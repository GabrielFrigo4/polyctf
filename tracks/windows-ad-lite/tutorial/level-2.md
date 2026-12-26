# Walkthrough — Windows AD Lite Nivel 2

```mermaid
flowchart LR
    A[ad_audit.ps1] --> B[SPN]
    B --> C[/api/ad/spn]
    C --> D[Flag L2]
```

```powershell
Invoke-RestMethod "http://127.0.0.1:8560/api/ad/spn?spn=SVC/audit-portal.lab.local"
```
