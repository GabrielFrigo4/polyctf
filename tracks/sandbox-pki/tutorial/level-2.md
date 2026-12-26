# Nivel 2: Isolamento com Containers Efemeros

## Conceito de Seguranca

Ambientes efemeros devem operar em modo `rootless` com montagens somente leitura (`:ro`) para certificados e configuracoes, reduzindo o impacto caso o processo do servico seja comprometido.

```mermaid
flowchart LR
    H[Host] --> M["Volume :ro"]
    M --> C[Container Rootless]
```

## Exemplo Defensivo

```sh
podman run --read-only -v /etc/pki/service:/certs:ro app-image
```

Parametro de referencia: `<conceptual_placeholder>`.
