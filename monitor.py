"""Monitor de rede simples: faz ping em uma lista de hosts, mede a latência,
salva o histórico em CSV e avisa quando um host cai ou volta.

Uso:
    python monitor.py hosts.txt --intervalo 30 --vezes 10
"""

from __future__ import annotations

import argparse
import csv
import platform
import re
import subprocess
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

# Pega "tempo=12ms", "time=12.3 ms", "tempo<1ms" etc. (Windows em português,
# Windows em inglês e Linux/macOS).
_PADRAO_LATENCIA = re.compile(r"(?:tempo|time)\s*[=<]\s*([\d.,]+)\s*ms", re.IGNORECASE)


@dataclass
class Medicao:
    host: str
    online: bool
    latencia_ms: float | None
    horario: datetime


def ler_hosts(caminho: Path) -> list[str]:
    """Lê um host por linha, ignorando linhas vazias e comentários (#)."""
    hosts = []
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.split("#", 1)[0].strip()
        if linha:
            hosts.append(linha)
    return hosts


def extrair_latencia(saida_ping: str) -> float | None:
    """Extrai a latência em ms da saída do comando ping."""
    achado = _PADRAO_LATENCIA.search(saida_ping)
    if not achado:
        return None
    return float(achado.group(1).replace(",", "."))


def comando_ping(host: str, timeout_s: int = 2) -> list[str]:
    if platform.system().lower() == "windows":
        return ["ping", "-n", "1", "-w", str(timeout_s * 1000), host]
    return ["ping", "-c", "1", "-W", str(timeout_s), host]


def pingar(host: str, timeout_s: int = 2) -> Medicao:
    try:
        processo = subprocess.run(
            comando_ping(host, timeout_s),
            capture_output=True,
            text=True,
            errors="replace",
            timeout=timeout_s + 3,
        )
        latencia = extrair_latencia(processo.stdout)
        online = processo.returncode == 0 and latencia is not None
    except (subprocess.TimeoutExpired, FileNotFoundError):
        online, latencia = False, None
    return Medicao(host, online, latencia if online else None, datetime.now())


def salvar_csv(caminho: Path, medicoes: list[Medicao]) -> None:
    novo = not caminho.exists()
    with caminho.open("a", newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo, delimiter=";")
        if novo:
            escritor.writerow(["horario", "host", "status", "latencia_ms"])
        for m in medicoes:
            escritor.writerow([
                m.horario.strftime("%Y-%m-%d %H:%M:%S"),
                m.host,
                "ONLINE" if m.online else "OFFLINE",
                "" if m.latencia_ms is None else f"{m.latencia_ms:.1f}",
            ])


def mudancas_de_estado(anterior: dict[str, bool], medicoes: list[Medicao]) -> list[str]:
    """Gera os alertas de hosts que caíram ou voltaram desde a última rodada."""
    alertas = []
    for m in medicoes:
        antes = anterior.get(m.host)
        if antes is True and not m.online:
            alertas.append(f"ALERTA: {m.host} caiu")
        elif antes is False and m.online:
            alertas.append(f"OK: {m.host} voltou ({m.latencia_ms:.0f} ms)")
        anterior[m.host] = m.online
    return alertas


def resumo(medicoes: list[Medicao]) -> str:
    linhas = []
    for m in medicoes:
        if m.online:
            linhas.append(f"  [ONLINE ] {m.host:<25} {m.latencia_ms:7.1f} ms")
        else:
            linhas.append(f"  [OFFLINE] {m.host:<25}       --")
    return "\n".join(linhas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Monitor de disponibilidade e latência por ping.")
    parser.add_argument("hosts", type=Path, help="Arquivo com um host/IP por linha")
    parser.add_argument("--intervalo", type=int, default=30, help="Segundos entre rodadas")
    parser.add_argument("--vezes", type=int, default=1, help="Número de rodadas (0 = sem parar)")
    parser.add_argument("--csv", type=Path, default=Path("historico.csv"))
    args = parser.parse_args(argv)

    hosts = ler_hosts(args.hosts)
    if not hosts:
        print("Nenhum host no arquivo.")
        return 1

    estado: dict[str, bool] = {}
    rodada = 0
    try:
        while args.vezes == 0 or rodada < args.vezes:
            rodada += 1
            medicoes = [pingar(h) for h in hosts]
            salvar_csv(args.csv, medicoes)
            print(f"Rodada {rodada} - {datetime.now():%H:%M:%S}")
            print(resumo(medicoes))
            for alerta in mudancas_de_estado(estado, medicoes):
                print(alerta)
            if args.vezes == 0 or rodada < args.vezes:
                time.sleep(args.intervalo)
    except KeyboardInterrupt:
        print("\nMonitor encerrado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
