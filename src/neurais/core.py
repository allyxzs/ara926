"""Núcleo do ARA 926 Interfaces Neurais.

HONESTIDADE: este agente NÃO lê cérebro nenhum. Não há eletrodo, headset
nem sensor conectado. O "sinal" é 100% sintético — soma de senoides com
frequências/amplitudes declaradas mais ruído pseudoaleatório determinístico
(seed fixa) — gerado para estudar, de forma reproduzível, como filtros,
potência por banda de frequência (algoritmo de Goertzel) e um classificador
por limiares explícitos se comportam sobre uma forma de onda conhecida.
Os "estados" classificados descrevem o sinal simulado, nunca uma pessoa.
"""
import csv
import io
import math
import random

AVISO = ("Sinal 100% sintético (senoides + ruído com seed): nenhum cérebro, "
         "eletrodo ou sensor está conectado. Os estados classificados são "
         "do sinal simulado, não de uma pessoa.")

FS_PADRAO = 250          # amostras por segundo do sinal sintético
DURACAO_PADRAO = 4.0     # segundos
SEED_PADRAO = 926
RUIDO_PADRAO = 0.3       # desvio-padrão do ruído gaussiano (µV simulados)

# Bandas clássicas de EEG (Hz), usadas aqui só como faixas de frequência
# do sinal sintético: (nome, mínimo inclusivo, máximo exclusivo).
BANDAS = (
    ("delta", 1, 4),
    ("teta", 4, 8),
    ("alfa", 8, 13),
    ("beta", 13, 30),
    ("gama", 30, 46),
)

# Perfis do gerador: componentes (frequência Hz, amplitude µV simulados).
PERFIS = {
    "repouso": [(2, 0.6), (6, 0.8), (10, 2.0), (20, 1.0), (38, 0.4)],
    "foco":    [(2, 0.3), (6, 0.5), (10, 0.7), (20, 2.2), (38, 0.8)],
    "sono":    [(2, 2.4), (6, 0.7), (10, 0.4), (20, 0.3), (38, 0.1)],
    "misto":   [(2, 1.0), (6, 1.0), (10, 1.0), (20, 1.0), (38, 1.0)],
}


class ErroSinal(ValueError):
    pass


# ------------------------------------------------------------------ geração
def gerar_sinal(perfil="repouso", seed=SEED_PADRAO, fs=FS_PADRAO,
                duracao=DURACAO_PADRAO, ruido=RUIDO_PADRAO):
    """Sinal sintético rotulado: senoides do perfil + ruído com seed.

    Determinístico: mesmos parâmetros, mesma lista de amostras, byte a byte.
    """
    if perfil not in PERFIS:
        raise ErroSinal(f"perfil desconhecido: {perfil!r} "
                        f"(use {', '.join(sorted(PERFIS))})")
    if fs <= 0 or duracao <= 0:
        raise ErroSinal("fs e duração precisam ser positivos")
    if ruido < 0:
        raise ErroSinal("ruído não pode ser negativo")
    n = int(round(fs * duracao))
    if n < 16:
        raise ErroSinal("sinal curto demais (mínimo de 16 amostras)")
    rng = random.Random(seed)
    componentes = PERFIS[perfil]
    sinal = []
    for i in range(n):
        t = i / fs
        valor = sum(amp * math.sin(2 * math.pi * freq * t)
                    for freq, amp in componentes)
        if ruido:
            valor += rng.gauss(0.0, ruido)
        sinal.append(valor)
    return sinal


# ------------------------------------------------------------------ filtros
def media_movel(sinal, janela=5):
    """Filtro de média móvel centrada (janela ímpar), bordas encurtadas."""
    if janela < 1 or janela % 2 == 0:
        raise ErroSinal("janela da média móvel precisa ser ímpar e >= 1")
    if janela == 1:
        return list(sinal)
    metade = janela // 2
    saida = []
    for i in range(len(sinal)):
        trecho = sinal[max(0, i - metade):i + metade + 1]
        saida.append(sum(trecho) / len(trecho))
    return saida


def passa_baixa_iir(sinal, fs=FS_PADRAO, corte_hz=50.0):
    """Passa-baixa IIR de 1ª ordem: y[i] = y[i-1] + alfa·(x[i] − y[i-1])."""
    if fs <= 0 or not (0 < corte_hz < fs / 2):
        raise ErroSinal("corte precisa estar entre 0 e fs/2")
    alfa = 1.0 - math.exp(-2 * math.pi * corte_hz / fs)
    saida = []
    anterior = sinal[0] if sinal else 0.0
    for valor in sinal:
        anterior = anterior + alfa * (valor - anterior)
        saida.append(anterior)
    return saida


def aplicar_filtro(sinal, filtro="iir", fs=FS_PADRAO):
    if filtro in (None, "", "nenhum"):
        return list(sinal)
    if filtro == "media":
        return media_movel(sinal, 5)
    if filtro == "iir":
        return passa_baixa_iir(sinal, fs)
    raise ErroSinal(f"filtro desconhecido: {filtro!r} (use nenhum, media ou iir)")


# ------------------------------------------------------- potência por banda
def goertzel_potencia(sinal, fs, freq_hz):
    """Potência (µV² simulados) numa frequência, pelo algoritmo de Goertzel.

    Para uma senoide de amplitude A exatamente em freq_hz, devolve A²/2
    (a potência média da senoide). A média do sinal é removida antes.
    """
    n = len(sinal)
    if n == 0:
        raise ErroSinal("sinal vazio")
    media = sum(sinal) / n
    omega = 2 * math.pi * freq_hz / fs
    coeficiente = 2 * math.cos(omega)
    s1 = s2 = 0.0
    for valor in sinal:
        s0 = (valor - media) + coeficiente * s1 - s2
        s2, s1 = s1, s0
    potencia_bruta = s1 * s1 + s2 * s2 - coeficiente * s1 * s2
    return max(0.0, 2.0 * potencia_bruta / (n * n))


def potencias_por_banda(sinal, fs=FS_PADRAO):
    """Soma a potência de Goertzel em cada Hz inteiro de cada banda."""
    resultado = {}
    for nome, minimo, maximo in BANDAS:
        resultado[nome] = sum(
            goertzel_potencia(sinal, fs, freq)
            for freq in range(minimo, maximo))
    return resultado


# ------------------------------------------------------------- classificador
def classificar(relativas):
    """Classificador por limiares sobre as potências relativas das bandas.

    Regra explícita, aplicada nesta ordem (relativas somam ~1):
      delta >= 0,45            -> sono profundo (simulado)
      teta  >= 0,40            -> sonolência/meditação (simulado)
      beta  >= 0,35            -> foco/atenção (simulado)
      gama  >= 0,25            -> processamento intenso (simulado)
      alfa  >= 0,35 e beta < 0,25 -> repouso relaxado (simulado)
      caso contrário           -> misto/indefinido (simulado)
    """
    d = relativas.get("delta", 0.0)
    t = relativas.get("teta", 0.0)
    a = relativas.get("alfa", 0.0)
    b = relativas.get("beta", 0.0)
    g = relativas.get("gama", 0.0)
    if d >= 0.45:
        return "sono profundo (simulado)", f"delta relativa {d:.3f} >= 0,45"
    if t >= 0.40:
        return "sonolência/meditação (simulado)", f"teta relativa {t:.3f} >= 0,40"
    if b >= 0.35:
        return "foco/atenção (simulado)", f"beta relativa {b:.3f} >= 0,35"
    if g >= 0.25:
        return ("processamento intenso (simulado)",
                f"gama relativa {g:.3f} >= 0,25")
    if a >= 0.35 and b < 0.25:
        return ("repouso relaxado (simulado)",
                f"alfa relativa {a:.3f} >= 0,35 e beta {b:.3f} < 0,25")
    return ("misto/indefinido (simulado)",
            "nenhum limiar de banda foi atingido")


# ------------------------------------------------------------------ análise
def _rms(sinal):
    return math.sqrt(sum(v * v for v in sinal) / len(sinal)) if sinal else 0.0


def analisar(sinal, fs=FS_PADRAO, filtro="iir", rotulo="sinal sintético"):
    """Filtra, mede potência por banda (Goertzel) e classifica por limiar."""
    if not sinal or len(sinal) < 16:
        raise ErroSinal("sinal curto demais (mínimo de 16 amostras)")
    if fs <= 92:  # precisa cobrir a banda gama (até 45 Hz) sem aliasing
        raise ErroSinal("fs precisa ser maior que 92 Hz para cobrir a banda gama")
    filtrado = aplicar_filtro(sinal, filtro, fs)
    potencias = potencias_por_banda(filtrado, fs)
    total = sum(potencias.values())
    relativas = {nome: (pot / total if total > 0 else 0.0)
                 for nome, pot in potencias.items()}
    estado, regra = classificar(relativas)
    dominante = max(potencias, key=potencias.get)
    return {
        "rotulo": rotulo,
        "aviso": AVISO,
        "amostras": len(sinal),
        "fs_hz": fs,
        "duracao_s": round(len(sinal) / fs, 3),
        "filtro": filtro or "nenhum",
        "rms_bruto_uv": round(_rms(sinal), 4),
        "rms_filtrado_uv": round(_rms(filtrado), 4),
        "pico_uv": round(max(abs(v) for v in sinal), 4),
        "potencias_uv2": {nome: round(pot, 4)
                          for nome, pot in potencias.items()},
        "relativas": {nome: round(rel, 4) for nome, rel in relativas.items()},
        "banda_dominante": dominante,
        "razao_alfa_beta": round(
            potencias["alfa"] / potencias["beta"], 4)
        if potencias["beta"] > 0 else None,
        "razao_beta_teta": round(
            potencias["beta"] / potencias["teta"], 4)
        if potencias["teta"] > 0 else None,
        "classificacao": estado,
        "regra_aplicada": regra,
    }


def forma_de_onda(sinal, max_pontos=500):
    """Amostras arredondadas (decimadas se preciso) para desenhar na UI."""
    passo = max(1, math.ceil(len(sinal) / max_pontos))
    return [round(v, 3) for v in sinal[::passo]]


# ---------------------------------------------------------------------- CSV
def sinal_para_csv(sinal, fs=FS_PADRAO):
    linhas = ["tempo_s,amplitude_uv_simulada"]
    for i, valor in enumerate(sinal):
        linhas.append(f"{i / fs:.4f},{valor:.6f}")
    return "\n".join(linhas) + "\n"


def ler_csv(texto, fs=None):
    """Lê CSV 'tempo_s,amplitude' ou coluna única de amplitudes.

    Devolve (amostras, fs). Com coluna de tempo, o fs é inferido do passo
    mediano entre tempos consecutivos; sem tempo, usa o fs informado
    (ou o padrão de 250 Hz).
    """
    tempos, amostras = [], []
    leitor = csv.reader(io.StringIO(texto))
    for linha in leitor:
        celulas = [c.strip() for c in linha if c.strip() != ""]
        if not celulas:
            continue
        try:
            numeros = [float(c.replace(",", ".")) if c.count(",") == 1
                       and "." not in c else float(c) for c in celulas]
        except ValueError:
            continue  # cabeçalho ou comentário
        if len(numeros) >= 2:
            tempos.append(numeros[0])
            amostras.append(numeros[1])
        else:
            amostras.append(numeros[0])
    if len(amostras) < 16:
        raise ErroSinal("CSV com amostras de menos (mínimo de 16 linhas numéricas)")
    if fs is None and len(tempos) == len(amostras) and len(tempos) > 1:
        passos = sorted(tempos[i + 1] - tempos[i]
                        for i in range(len(tempos) - 1)
                        if tempos[i + 1] > tempos[i])
        if passos:
            fs = round(1.0 / passos[len(passos) // 2])
    return amostras, (fs or FS_PADRAO)


# ---------------------------------------------------------------------- demo
def demo():
    """Demonstração determinística e offline: perfil repouso, seed 926."""
    sinal = gerar_sinal("repouso", seed=SEED_PADRAO)
    resultado = analisar(sinal, filtro="iir",
                         rotulo="demo: perfil repouso, seed 926 (sintético)")
    resultado["perfil"] = "repouso"
    resultado["seed"] = SEED_PADRAO
    resultado["componentes_hz_uv"] = [
        {"freq_hz": f, "amplitude_uv": a} for f, a in PERFIS["repouso"]]
    resultado["ruido_sigma_uv"] = RUIDO_PADRAO
    return resultado


# ------------------------------------------------------------------- gráfico
_CORES_BANDA = {"delta": "#5b7fb8", "teta": "#7a9e7e", "alfa": "#3fae6a",
                "beta": "#e0a83c", "gama": "#c8543f"}


def grafico_svg():
    """SVG determinístico: forma de onda da demo + barras de potência."""
    sinal = gerar_sinal("repouso", seed=SEED_PADRAO)
    filtrado = aplicar_filtro(sinal, "iir")
    resultado = analisar(sinal, filtro="iir")
    largura, altura = 820, 460
    # painel da forma de onda
    x0, y0, w, h = 56, 64, 708, 180
    pico = max(abs(v) for v in filtrado) or 1.0
    pontos = []
    passo = max(1, len(filtrado) // 708)
    amostras = filtrado[::passo]
    for i, valor in enumerate(amostras):
        px = x0 + w * i / max(1, len(amostras) - 1)
        py = y0 + h / 2 - (valor / pico) * (h / 2 - 8)
        pontos.append(f"{px:.1f},{py:.1f}")
    grade = "".join(
        f'<line x1="{x0 + w * i / 8:.1f}" y1="{y0}" x2="{x0 + w * i / 8:.1f}" '
        f'y2="{y0 + h}" stroke="#1d3a2f" stroke-width="1"/>'
        for i in range(9))
    grade += "".join(
        f'<line x1="{x0}" y1="{y0 + h * i / 4:.1f}" x2="{x0 + w}" '
        f'y2="{y0 + h * i / 4:.1f}" stroke="#1d3a2f" stroke-width="1"/>'
        for i in range(5))
    # barras de potência por banda
    potencias = resultado["potencias_uv2"]
    relativas = resultado["relativas"]
    maior = max(potencias.values()) or 1.0
    barras = []
    bx, by, bw, bh = 56, 300, 708, 96
    largura_barra = bw / len(BANDAS)
    for i, (nome, minimo, maximo) in enumerate(BANDAS):
        pot = potencias[nome]
        altura_barra = bh * pot / maior
        cx = bx + largura_barra * i + largura_barra / 2
        barras.append(
            f'<rect x="{cx - 42:.1f}" y="{by + bh - altura_barra:.1f}" '
            f'width="84" height="{altura_barra:.1f}" rx="4" '
            f'fill="{_CORES_BANDA[nome]}"/>'
            f'<text x="{cx:.1f}" y="{by + bh - altura_barra - 8:.1f}" '
            f'text-anchor="middle" font-size="13" fill="#d8e6dc">'
            f'{pot:.3f} µV² ({relativas[nome] * 100:.1f}%)</text>'
            f'<text x="{cx:.1f}" y="{by + bh + 22:.1f}" text-anchor="middle" '
            f'font-size="14" fill="#d8e6dc">{nome} {minimo}–{maximo - 1} Hz</text>')
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{largura}" height="{altura}" viewBox="0 0 {largura} {altura}">
<rect width="{largura}" height="{altura}" fill="#0c1a14"/>
<text x="56" y="36" font-family="monospace" font-size="19" fill="#9fe8b8">ARA 926 Interfaces Neurais — sinal sintético (perfil repouso, seed 926)</text>
<text x="56" y="56" font-family="monospace" font-size="12" fill="#e0a83c">100% sintético: nenhum cérebro conectado · classificação: {resultado["classificacao"]}</text>
<rect x="{x0}" y="{y0}" width="{w}" height="{h}" fill="#07120c" stroke="#2c5a44"/>
{grade}
<polyline points="{' '.join(pontos)}" fill="none" stroke="#57ff8a" stroke-width="1.6"/>
<text x="{x0}" y="{y0 + h + 22}" font-family="monospace" font-size="12" fill="#8fb8a2">forma de onda filtrada (passa-baixa IIR 50 Hz) · {resultado["amostras"]} amostras a {resultado["fs_hz"]} Hz · pico {resultado["pico_uv"]} µV simulados</text>
{''.join(barras)}
</svg>
'''
