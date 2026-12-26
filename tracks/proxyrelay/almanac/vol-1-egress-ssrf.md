# Volume 1: Controle de Egress e SSRF

Serviços que buscam URLs fornecidas por usuários precisam aplicar **negação por padrão** na saída (egress). Sem isso, o servidor pode ser usado como pivô para consultar portas locais (`127.0.0.1`) ou serviços de metadados internos.
