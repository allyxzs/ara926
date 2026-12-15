import io
import json
import math
import sys
import threading
import unittest
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from neurais import cli, core
from neurais.server import fazer_handler

RAIZ = Path(__file__).resolve().parents[1]


class TestGeracao(unittest.TestCase):
    def test_deterministico_com_seed(self):
        a = core.gerar_sinal("repouso", seed=926)
        b = core.gerar_sinal("repouso", seed=926)
        self.assertEqual(a, b)
        self.assertEqual(len(a), 1000)  # 4 s a 250 Hz
        self.assertNotEqual(a, core.gerar_sinal("repouso", seed=927))

    def test_sem_ruido_e_soma_de_senoides(self):
        sinal = core.gerar_sinal("misto", seed=1, ruido=0.0, duracao=1.0)
        esperado = sum(math.sin(2 * math.pi * f * (37 / 250))
                       for f in (2, 6, 10, 20, 38))
        self.assertAlmostEqual(sinal[37], esperado, places=12)

    def test_perfil_desconhecido(self):
        with self.assertRaises(core.ErroSinal):
            core.gerar_sinal("telepatia")


class TestFiltros(unittest.TestCase):
    def test_media_movel_suaviza(self):
        sinal = [0.0, 0.0, 10.0, 0.0, 0.0]
        self.assertEqual(core.media_movel(sinal, 3),
                         [0.0, 10 / 3, 10 / 3, 10 / 3, 0.0])
        with self.assertRaises(core.ErroSinal):
            core.media_movel(sinal, 4)

    def test_iir_reduz_alta_frequencia_e_preserva_baixa(self):
        fs = 250
        alta = [math.sin(2 * math.pi * 100 * i / fs) for i in range(500)]
        baixa = [math.sin(2 * math.pi * 5 * i / fs) for i in range(500)]
        rms = lambda s: math.sqrt(sum(v * v for v in s[100:]) / len(s[100:]))
        self.assertLess(rms(core.passa_baixa_iir(alta, fs, corte_hz=20.0)), 0.5 * rms(alta))
        self.assertGreater(rms(core.passa_baixa_iir(baixa, fs)), 0.9 * rms(baixa))

    def test_filtro_desconhecido(self):
        with self.assertRaises(core.ErroSinal):
            core.aplicar_filtro([0.0] * 20, "magico")


class TestGoertzelEBandas(unittest.TestCase):
    def test_goertzel_senoide_pura(self):
        fs, n = 250, 1000
        sinal = [2.0 * math.sin(2 * math.pi * 10 * i / fs) for i in range(n)]
        # amplitude 2 -> potência média A²/2 = 2,0 µV² exatamente em 10 Hz
        self.assertAlmostEqual(core.goertzel_potencia(sinal, fs, 10), 2.0,
                               places=6)
        self.assertLess(core.goertzel_potencia(sinal, fs, 20), 1e-9)

    def test_potencias_por_banda_repouso(self):
        sinal = core.gerar_sinal("repouso", seed=926, ruido=0.0)
        pot = core.potencias_por_banda(sinal)
        # alfa: senoide de 2,0 µV em 10 Hz -> ~2,0 µV², a maior banda
        self.assertAlmostEqual(pot["alfa"], 2.0, delta=0.05)
        self.assertEqual(max(pot, key=pot.get), "alfa")
        self.assertGreater(pot["beta"], pot["gama"])


class TestClassificador(unittest.TestCase):
    def test_regras_por_limiar(self):
        casos = [
            ({"delta": .6, "teta": .1, "alfa": .1, "beta": .1, "gama": .1},
             "sono profundo (simulado)"),
            ({"delta": .1, "teta": .5, "alfa": .1, "beta": .2, "gama": .1},
             "sonolência/meditação (simulado)"),
            ({"delta": .05, "teta": .1, "alfa": .15, "beta": .6, "gama": .1},
             "foco/atenção (simulado)"),
            ({"delta": .1, "teta": .1, "alfa": .2, "beta": .3, "gama": .3},
             "processamento intenso (simulado)"),
            ({"delta": .1, "teta": .15, "alfa": .6, "beta": .1, "gama": .05},
             "repouso relaxado (simulado)"),
            ({"delta": .2, "teta": .2, "alfa": .2, "beta": .2, "gama": .2},
             "misto/indefinido (simulado)"),
        ]
        for relativas, esperado in casos:
            estado, regra = core.classificar(relativas)
            self.assertEqual(estado, esperado)
            self.assertTrue(regra)

    def test_perfis_classificam_como_o_nome(self):
        esperado = {"repouso": "repouso relaxado (simulado)",
                    "foco": "foco/atenção (simulado)",
                    "sono": "sono profundo (simulado)",
                    "misto": "misto/indefinido (simulado)"}
        for perfil, estado in esperado.items():
            r = core.analisar(core.gerar_sinal(perfil, seed=926))
            self.assertEqual(r["classificacao"], estado, perfil)
            self.assertAlmostEqual(sum(r["relativas"].values()), 1.0, places=3)


class TestCsvEDemo(unittest.TestCase):
    def test_csv_ida_e_volta_e_fs_inferido(self):
        sinal = core.gerar_sinal("foco", seed=7, duracao=2.0)
        amostras, fs = core.ler_csv(core.sinal_para_csv(sinal, 250))
        self.assertEqual(fs, 250)
        self.assertEqual(len(amostras), 500)
        self.assertAlmostEqual(amostras[10], sinal[10], places=6)

    def test_csv_coluna_unica_e_curto(self):
        amostras, fs = core.ler_csv("\n".join(["amplitude"] + ["0.5"] * 20),
                                    fs=200)
        self.assertEqual((len(amostras), fs), (20, 200))
        with self.assertRaises(core.ErroSinal):
            core.ler_csv("tempo_s,amplitude\n0.0,1.0\n")

    def test_exemplo_do_repo_analisa_como_a_demo(self):
        texto = (RAIZ / "exemplo" / "sinal.csv").read_text(encoding="utf-8")
        amostras, fs = core.ler_csv(texto)
        r = core.analisar(amostras, fs=fs)
        self.assertEqual(r["classificacao"], core.demo()["classificacao"])
        self.assertEqual(r["amostras"], 1000)

    def test_demo_deterministica_e_honesta(self):
        d1, d2 = core.demo(), core.demo()
        self.assertEqual(d1, d2)
        self.assertIn("sintético", d1["aviso"])
        self.assertIn("nenhum cérebro", d1["aviso"])
        self.assertEqual(d1["banda_dominante"], "alfa")

    def test_grafico_svg_deterministico(self):
        svg = core.grafico_svg()
        self.assertEqual(svg, core.grafico_svg())
        self.assertIn("sintético", svg)
        self.assertIn("alfa 8–12 Hz", svg)
        gravado = (RAIZ / "assets" / "grafico.svg").read_text(encoding="utf-8")
        self.assertEqual(svg, gravado)


class TestCli(unittest.TestCase):
    def rodar(self, *args):
        saida, erro = io.StringIO(), io.StringIO()
        with redirect_stdout(saida), redirect_stderr(erro):
            codigo = cli.main(list(args))
        return codigo, saida.getvalue(), erro.getvalue()

    def test_demo_json(self):
        codigo, saida, _ = self.rodar("demo")
        self.assertEqual(codigo, 0)
        dados = json.loads(saida)
        self.assertEqual(dados["seed"], 926)
        self.assertEqual(dados["classificacao"], "repouso relaxado (simulado)")

    def test_classificar_e_gerar(self):
        codigo, saida, _ = self.rodar("classificar", "--perfil", "foco")
        self.assertEqual(codigo, 0)
        self.assertIn("foco/atenção (simulado)", saida)
        codigo, saida, _ = self.rodar("gerar", "--perfil", "sono",
                                      "--seed", "42", "--duracao", "2")
        dados = json.loads(saida)
        self.assertEqual(dados["amostras"], 500)
        self.assertEqual(dados["classificacao"], "sono profundo (simulado)")

    def test_analisar_exemplo(self):
        codigo, saida, _ = self.rodar(
            "analisar", str(RAIZ / "exemplo" / "sinal.csv"))
        self.assertEqual(codigo, 0)
        self.assertEqual(json.loads(saida)["banda_dominante"], "alfa")

    def test_versao_ajuda_e_comando_ruim(self):
        self.assertIn("926", self.rodar("--version")[1])
        self.assertIn("SINAL 100% SINTÉTICO", self.rodar("--help")[1])
        self.assertEqual(self.rodar("telepatia")[0], 2)
        self.assertEqual(self.rodar("gerar", "--perfil", "x")[0], 1)


class TestServidor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.servidor = ThreadingHTTPServer(("127.0.0.1", 0), fazer_handler())
        cls.porta = cls.servidor.server_address[1]
        cls.fio = threading.Thread(target=cls.servidor.serve_forever,
                                   daemon=True)
        cls.fio.start()

    @classmethod
    def tearDownClass(cls):
        cls.servidor.shutdown()

    def buscar(self, caminho):
        with urllib.request.urlopen(
                f"http://127.0.0.1:{self.porta}{caminho}", timeout=5) as r:
            return r.status, r.read().decode("utf-8")

    def test_health_e_ui(self):
        codigo, corpo = self.buscar("/api/health")
        self.assertEqual(codigo, 200)
        self.assertTrue(json.loads(corpo)["ok"])
        codigo, pagina = self.buscar("/")
        self.assertEqual(codigo, 200)
        self.assertIn("SINAL 100% SINTÉTICO", pagina)
        self.assertIn("osciloscopio", pagina.lower())

    def test_demo_e_analisar_post(self):
        _, corpo = self.buscar("/api/demo")
        dados = json.loads(corpo)
        self.assertEqual(dados["classificacao"], "repouso relaxado (simulado)")
        self.assertTrue(dados["forma_de_onda"])
        pedido = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}/api/analisar",
            data=json.dumps({"perfil": "foco", "seed": 926}).encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(pedido, timeout=5) as r:
            dados = json.loads(r.read().decode("utf-8"))
        self.assertEqual(dados["classificacao"], "foco/atenção (simulado)")
        self.assertEqual(dados["banda_dominante"], "beta")


if __name__ == "__main__":
    unittest.main()
