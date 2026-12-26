# Mitigações de Memória em Binários

- **ASLR / PIE**: randomiza endereços em memória a cada execução.
- **RELRO completo**: torna a tabela de relocação somente leitura após o carregamento.
- **NX / W^X**: impede páginas de memória graváveis e executáveis ao mesmo tempo.
