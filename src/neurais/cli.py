import argparse
import json
import sys
from pathlib import Path

from . import __version__, core
from .server import servir

AJUDA = """ARA 926 Interfaces Neurais — o osciloscópio escuta um sinal inventado.

AVISO: SINAL 100% SINTÉTICO (senoides + ruído com seed). Nenhum cérebro,
eletrodo ou sensor está conectado; os estados classificados são do sinal
simulado, não de uma pessoa.

Uso: ara926 <comando> [opções]

Comandos:
  demo                          demonstração offline (perfil repouso, seed 926)
  gerar [--perfil P] [--seed N] [--duracao S] [--fs HZ] [--ruido SIGMA]
        [--saida ARQUIVO.csv]   gera sinal sintético e resume a análise
                                (perfis: repouso, foco, sono, misto)
  analisar ARQUIVO.csv [--fs HZ] [--filtro nenhum|media|iir]
                                potência por banda (Goertzel) + classificação
                                de um CSV tempo_s,amplitude (ou coluna única)
  classificar [--perfil P] [--seed N] [--filtro F]
                                só o estado do sinal simulado e a regra aplicada
  grafico [ARQUIVO]             gera assets/grafico.svg (ou o caminho dado)
  serve [--porta N]             interface web em 127.0.0.1:9260
  --version                     versão
  help                          esta ajuda

Tudo local e privado: nada sai desta máquina.
"""


def _imprimir_analise(resultado):
    print(json.dumps(resultado, ensure_ascii=False, indent=2))


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] in ("help", "-h", "--help"):
        print(AJUDA)
        return 0
    if argv[0] in ("--version", "-V", "version"):
        print(f"ARA 926 Interfaces Neurais {__version__}")
        return 0
    comando, resto = argv[0], argv[1:]
    p = argparse.ArgumentParser(prog=f"ara926 {comando}")
    try:
        if comando == "demo":
            _imprimir_analise(core.demo())
        elif comando == "gerar":
            p.add_argument("--perfil", default="repouso")
            p.add_argument("--seed", type=int, default=core.SEED_PADRAO)
            p.add_argument("--duracao", type=float, default=core.DURACAO_PADRAO)
            p.add_argument("--fs", type=int, default=core.FS_PADRAO)
            p.add_argument("--ruido", type=float, default=core.RUIDO_PADRAO)
            p.add_argument("--filtro", default="iir")
            p.add_argument("--saida")
            a = p.parse_args(resto)
            sinal = core.gerar_sinal(a.perfil, seed=a.seed, fs=a.fs,
                                     duracao=a.duracao, ruido=a.ruido)
            if a.saida:
                destino = Path(a.saida)
                destino.parent.mkdir(parents=True, exist_ok=True)
                destino.write_text(core.sinal_para_csv(sinal, a.fs),
                                   encoding="utf-8")
                print(f"Sinal sintético gravado em {a.saida} "
                      f"({len(sinal)} amostras a {a.fs} Hz)", file=sys.stderr)
            resultado = core.analisar(
                sinal, fs=a.fs, filtro=a.filtro,
                rotulo=f"perfil {a.perfil}, seed {a.seed} (sintético)")
            resultado.update({"perfil": a.perfil, "seed": a.seed,
                              "ruido_sigma_uv": a.ruido})
            _imprimir_analise(resultado)
        elif comando == "analisar":
            p.add_argument("arquivo")
            p.add_argument("--fs", type=int, default=None)
            p.add_argument("--filtro", default="iir")
            a = p.parse_args(resto)
            texto = Path(a.arquivo).read_text(encoding="utf-8", errors="replace")
            amostras, fs = core.ler_csv(texto, fs=a.fs)
            _imprimir_analise(core.analisar(
                amostras, fs=fs, filtro=a.filtro,
                rotulo=f"arquivo {a.arquivo}"))
        elif comando == "classificar":
            p.add_argument("--perfil", default="repouso")
            p.add_argument("--seed", type=int, default=core.SEED_PADRAO)
            p.add_argument("--filtro", default="iir")
            a = p.parse_args(resto)
            sinal = core.gerar_sinal(a.perfil, seed=a.seed)
            r = core.analisar(sinal, filtro=a.filtro)
            print(f"Perfil {a.perfil} (seed {a.seed}, sinal sintético): "
                  f"{r['classificacao']}")
            print(f"Regra aplicada: {r['regra_aplicada']}")
            print(f"Banda dominante: {r['banda_dominante']} · "
                  f"relativas: " + ", ".join(
                      f"{n} {v:.3f}" for n, v in r["relativas"].items()))
        elif comando == "grafico":
            p.add_argument("arquivo", nargs="?", default="assets/grafico.svg")
            a = p.parse_args(resto)
            Path(a.arquivo).parent.mkdir(parents=True, exist_ok=True)
            Path(a.arquivo).write_text(core.grafico_svg(), encoding="utf-8")
            print(f"Gráfico gerado em {a.arquivo}")
        elif comando == "serve":
            p.add_argument("--porta", type=int, default=9260)
            a = p.parse_args(resto)
            servir(a.porta)
        else:
            print(f"Comando desconhecido: {comando}\n\n{AJUDA}", file=sys.stderr)
            return 2
    except (core.ErroSinal, OSError) as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
