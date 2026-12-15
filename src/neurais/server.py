import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import core
from .web import PAGINA

LIMITE_BYTES = 2_000_000


def _analise_com_onda(sinal, fs, filtro, rotulo, extras=None):
    resultado = core.analisar(sinal, fs=fs, filtro=filtro, rotulo=rotulo)
    filtrado = core.aplicar_filtro(sinal, filtro, fs)
    resultado["forma_de_onda"] = core.forma_de_onda(filtrado)
    if extras:
        resultado.update(extras)
    return resultado


def fazer_handler():
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
            dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.end_headers()
            self.wfile.write(dados)

        def _json(self, codigo, obj):
            self._enviar(codigo, json.dumps(obj, ensure_ascii=False))

        def _erro(self, codigo, msg):
            self._json(codigo, {"erro": msg})

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            try:
                if u.path == "/":
                    self._enviar(200, PAGINA, "text/html; charset=utf-8")
                elif u.path == "/api/health":
                    self._json(200, {"ok": True,
                                     "agente": "ARA 926 Interfaces Neurais",
                                     "aviso": core.AVISO})
                elif u.path == "/api/demo":
                    sinal = core.gerar_sinal("repouso", seed=core.SEED_PADRAO)
                    self._json(200, _analise_com_onda(
                        sinal, core.FS_PADRAO, "iir",
                        "demo: perfil repouso, seed 926 (sintético)",
                        {"perfil": "repouso", "seed": core.SEED_PADRAO}))
                elif u.path == "/api/analisar":
                    perfil = q.get("perfil", ["repouso"])[0]
                    seed = int(q.get("seed", [str(core.SEED_PADRAO)])[0])
                    filtro = q.get("filtro", ["iir"])[0]
                    sinal = core.gerar_sinal(perfil, seed=seed)
                    self._json(200, _analise_com_onda(
                        sinal, core.FS_PADRAO, filtro,
                        f"perfil {perfil}, seed {seed} (sintético)",
                        {"perfil": perfil, "seed": seed}))
                else:
                    self._erro(404, "rota não encontrada")
            except (ValueError, core.ErroSinal) as e:
                self._erro(400, str(e))

        def do_POST(self):
            u = urlparse(self.path)
            if u.path != "/api/analisar":
                return self._erro(404, "rota não encontrada")
            try:
                tamanho = int(self.headers.get("Content-Length") or 0)
                if tamanho > LIMITE_BYTES:
                    raise core.ErroSinal("corpo grande demais")
                corpo = json.loads(self.rfile.read(tamanho) or b"{}")
                filtro = corpo.get("filtro", "iir")
                if corpo.get("amostras") is not None:
                    sinal = [float(v) for v in corpo["amostras"]]
                    fs = int(corpo.get("fs", core.FS_PADRAO))
                    self._json(200, _analise_com_onda(
                        sinal, fs, filtro, "amostras enviadas pelo cliente"))
                else:
                    perfil = corpo.get("perfil", "repouso")
                    seed = int(corpo.get("seed", core.SEED_PADRAO))
                    duracao = float(corpo.get("duracao", core.DURACAO_PADRAO))
                    ruido = float(corpo.get("ruido", core.RUIDO_PADRAO))
                    if not (0.5 <= duracao <= 30):
                        raise core.ErroSinal("duração precisa estar entre 0,5 e 30 s")
                    sinal = core.gerar_sinal(perfil, seed=seed,
                                             duracao=duracao, ruido=ruido)
                    self._json(200, _analise_com_onda(
                        sinal, core.FS_PADRAO, filtro,
                        f"perfil {perfil}, seed {seed} (sintético)",
                        {"perfil": perfil, "seed": seed}))
            except (ValueError, TypeError, core.ErroSinal) as e:
                self._erro(400, str(e))

        def do_PUT(self):
            self._erro(405, "método não permitido")

        do_DELETE = do_PUT
        do_PATCH = do_PUT

    return Handler


def servir(porta=9260):
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), fazer_handler())
    print(f"ARA 926 Interfaces Neurais em http://127.0.0.1:{porta} "
          f"(Ctrl+C para parar)")
    print(core.AVISO)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
