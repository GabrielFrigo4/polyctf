# Almanaque — POSIX CGI

- Evite interpolacao de shell; prefira `execve` com lista explicita de argumentos.
- Separe arquivos de configuracao e segredos para fora do `DocumentRoot` / `cgi-bin`.
