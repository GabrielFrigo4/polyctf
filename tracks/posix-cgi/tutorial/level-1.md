# Walkthrough — POSIX CGI Nivel 1

```mermaid
flowchart LR
    A[cgi.conf] --> B[mode=audit]
    B --> C[/cgi-bin/status]
    C --> D[Flag L1]
```

```sh
curl "http://127.0.0.1:8530/cgi-bin/status?mode=audit"
```
