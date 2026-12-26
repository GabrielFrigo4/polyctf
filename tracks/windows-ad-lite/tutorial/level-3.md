# Walkthrough — Windows AD Lite Nivel 3

```mermaid
flowchart LR
    A[Get-ScheduledTask.ps1] --> B[X-Task-Name]
    B --> C[/api/tasks/acl]
    C --> D[Flag L3]
```

```powershell
Invoke-RestMethod -Headers @{"X-Task-Name"="PolyCTF-AuditSync"} "http://127.0.0.1:8560/api/tasks/acl"
```
