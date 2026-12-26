# Walkthrough — POSIX CGI Nivel 2

```mermaid
flowchart LR
    A[policy.txt] --> B[X-CGI-Policy]
    B --> C[/cgi-bin/policy]
    C --> D[Flag L2]
```

```sh
curl -H "X-CGI-Policy: openbsd-cgi-strict-01" http://127.0.0.1:8530/cgi-bin/policy
```
