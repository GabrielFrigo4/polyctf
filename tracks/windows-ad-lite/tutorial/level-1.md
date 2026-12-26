# Walkthrough — Windows AD Lite Nivel 1

```mermaid
flowchart LR
    A[smb_shares.ps1] --> B[AuditPublic]
    B --> C[/api/smb/share]
    C --> D[Flag L1]
```

```powershell
Invoke-RestMethod "http://127.0.0.1:8560/api/smb/share?name=AuditPublic"
```
