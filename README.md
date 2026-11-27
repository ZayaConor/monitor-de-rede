# Monitor de rede por ping

Script em Python que verifica de tempos em tempos se uma lista de hosts (roteadores, servidores, sites) está respondendo, mede a latência, guarda o histórico em CSV e avisa quando algum host **cai** ou **volta**. É uma versão bem simples do que um NOC faz para acompanhar a disponibilidade da rede.

## Como usar

Precisa só do Python 3.10 ou mais novo, sem bibliotecas extras. Funciona no Windows (em português ou inglês) e no Linux.

1. Coloque os hosts no `hosts.txt`, um por linha (linhas com `#` são comentários):

   ```
   192.168.0.1    # roteador
   8.8.8.8        # DNS do Google
   github.com
   ```

2. Rode:

   ```bash
   python monitor.py hosts.txt --intervalo 30 --vezes 0
   ```

   `--vezes 0` roda sem parar (Ctrl+C encerra). `--vezes 5` faz 5 rodadas.

Exemplo de saída:

```
Rodada 1 - 13:41:23
  [ONLINE ] 8.8.8.8                      36.0 ms
  [ONLINE ] 1.1.1.1                      32.0 ms
  [ONLINE ] github.com                   68.0 ms
```

Quando o estado muda, aparecem linhas como `ALERTA: 192.168.0.1 caiu` e `OK: 192.168.0.1 voltou (3 ms)`.

Cada medição vai para o `historico.csv` (separado por `;`, abre direto no Excel):

```
horario;host;status;latencia_ms
2026-11-27 13:41:23;8.8.8.8;ONLINE;36.0
```

## Testes

```bash
python -m unittest -v
```

Os testes cobrem a leitura da latência nos formatos de saída do ping do Windows e do Linux, a leitura do arquivo de hosts, os alertas de queda e retorno e a gravação do CSV.

## O que pratiquei

- Diagnóstico de rede com ICMP (ping), latência e disponibilidade
- `subprocess`, expressões regulares e arquivos CSV em Python
- Código que funciona em mais de um sistema operacional
- Testes automatizados com `unittest`
