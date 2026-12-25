# Tutorial Guiado: Padaria do Zé (Cardápio QR)

## Cenário realista

Um pequeno empreendedor pediu para uma ferramenta de IA gerar e subir um site de cardápio por QR Code em PaaS (`hosting = paas`, `craft = ai-vibe`, `lifecycle = cattle`). O servidor **não** tem SSH sem senha nem caricaturas: a plataforma gerencia TLS e isolamento do SO. O erro real está na camada de dados: a chave pública do frontend (`PUBLIC_ANON_KEY`) foi conectada a uma tabela sem Row-Level Security (RLS) restritiva.

## Passo a passo guiado (copie, cole e entenda)

1. **Inspecione a configuração pública do frontend:**
    ```sh
    curl -s http://127.0.0.1:8100/config.js
    ```
    _Por quê?_ Aplicações SPA/PaaS frequentemente embutem a URL da API e a chave anônima (`anon_key`) no JavaScript entregue ao navegador.
2. **Teste a tabela de pedidos usando a chave pública:**
    ```sh
    curl -s -H "X-Api-Key: <COLE_A_CHAVE_AQUI>" http://127.0.0.1:8100/rest/v1/orders
    ```
    _Por quê?_ Se o backend não validar o usuário autenticado e depender apenas da chave pública (RLS `USING (true)`), qualquer cliente lê registros restritos, incluindo a nota interna do caixa com a flag.
