import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from monitor import Medicao, extrair_latencia, ler_hosts, mudancas_de_estado, salvar_csv


class TestMonitor(unittest.TestCase):
    def test_latencia_windows_portugues(self):
        saida = "Resposta de 8.8.8.8: bytes=32 tempo=14ms TTL=117"
        self.assertEqual(extrair_latencia(saida), 14.0)

    def test_latencia_windows_menor_que_1ms(self):
        saida = "Resposta de 192.168.0.1: bytes=32 tempo<1ms TTL=64"
        self.assertEqual(extrair_latencia(saida), 1.0)

    def test_latencia_linux(self):
        saida = "64 bytes from 1.1.1.1: icmp_seq=1 ttl=57 time=12.3 ms"
        self.assertEqual(extrair_latencia(saida), 12.3)

    def test_sem_resposta(self):
        self.assertIsNone(extrair_latencia("Esgotado o tempo limite do pedido."))

    def test_ler_hosts_ignora_comentarios(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "hosts.txt"
            arquivo.write_text("# roteador\n192.168.0.1\n\n8.8.8.8  # google\n", encoding="utf-8")
            self.assertEqual(ler_hosts(arquivo), ["192.168.0.1", "8.8.8.8"])

    def test_alertas_de_queda_e_retorno(self):
        agora = datetime.now()
        estado: dict[str, bool] = {}
        self.assertEqual(mudancas_de_estado(estado, [Medicao("a", True, 10, agora)]), [])
        self.assertEqual(mudancas_de_estado(estado, [Medicao("a", False, None, agora)]), ["ALERTA: a caiu"])
        self.assertEqual(mudancas_de_estado(estado, [Medicao("a", True, 9, agora)]), ["OK: a voltou (9 ms)"])

    def test_csv_tem_cabecalho_uma_vez(self):
        with tempfile.TemporaryDirectory() as pasta:
            arquivo = Path(pasta) / "historico.csv"
            m = Medicao("8.8.8.8", True, 14.0, datetime(2026, 1, 1, 10, 0, 0))
            salvar_csv(arquivo, [m])
            salvar_csv(arquivo, [m])
            linhas = arquivo.read_text(encoding="utf-8").splitlines()
            self.assertEqual(linhas[0], "horario;host;status;latencia_ms")
            self.assertEqual(len(linhas), 3)


if __name__ == "__main__":
    unittest.main()
