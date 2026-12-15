#!/usr/bin/env python3
"""Gera assets/print.png e assets/demo.gif (820x460) com PIL.

Cena: bancada de laboratório — capacete de eletrodos com fios à esquerda,
osciloscópio de fósforo verde à direita desenhando a forma de onda REAL da
demo (perfil repouso, seed 926) e as barras de potência por banda.
O GIF anima o traço do osciloscópio e os eletrodos acendendo em sequência.
"""
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from neurais import core  # noqa: E402

L, A = 820, 460
FONTES = "/usr/share/fonts/truetype/dejavu/"


def fonte(nome, tamanho):
    try:
        return ImageFont.truetype(FONTES + nome, tamanho)
    except OSError:
        return ImageFont.load_default()


F_TITULO = fonte("DejaVuSerif-Bold.ttf", 27)
F_SUB = fonte("DejaVuSerif-Italic.ttf", 15)
F_MONO = fonte("DejaVuSansMono.ttf", 13)
F_MONO_P = fonte("DejaVuSansMono.ttf", 11)
F_MONO_B = fonte("DejaVuSansMono-Bold.ttf", 13)

CORES_BANDA = {"delta": (91, 127, 184), "teta": (122, 158, 126),
               "alfa": (63, 174, 106), "beta": (224, 168, 60),
               "gama": (200, 84, 63)}


def curva(p0, p1, p2, passos=40):
    pontos = []
    for i in range(passos + 1):
        t = i / passos
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t ** 2 * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t ** 2 * p2[1]
        pontos.append((x, y))
    return pontos


def desenhar_capacete(d, eletrodo_aceso=-1):
    # painel
    d.rounded_rectangle([28, 118, 268, 382], 12, fill=(34, 53, 43),
                        outline=(16, 29, 22), width=2)
    eletrodos = [(72, 196), (108, 152), (148, 138), (188, 152), (224, 196),
                 (94, 228), (202, 228), (148, 190)]
    fios = [((72, 196), (28, 170), (52, 330), (200, 84, 63)),
            ((108, 152), (58, 112), (82, 340), (224, 168, 60)),
            ((188, 152), (240, 112), (216, 340), (91, 127, 184)),
            ((224, 196), (268, 170), (246, 330), (122, 158, 126)),
            ((148, 138), (148, 104), (232, 116), (185, 207, 192))]
    for p0, p1, p2, cor in fios:
        d.line(curva(p0, p1, p2), fill=cor, width=3)
    # cabeça de perfil
    d.polygon([(112, 356), (112, 300), (92, 288), (84, 250), (92, 214),
               (118, 196), (152, 194), (182, 210), (196, 238), (204, 254),
               (196, 264), (186, 270), (190, 284), (178, 290), (178, 356)],
              fill=(217, 180, 143), outline=(138, 103, 66))
    d.ellipse([176, 240, 184, 248], fill=(51, 36, 26))
    # capacete (domo + tiras)
    d.pieslice([64, 128, 232, 268], 180, 360, fill=(74, 102, 86),
               outline=(13, 23, 17), width=3)
    d.rectangle([64, 196, 232, 202], fill=(74, 102, 86))
    d.arc([78, 142, 218, 262], 190, 350, fill=(13, 23, 17), width=6)
    d.line([(148, 128), (148, 150)], fill=(13, 23, 17), width=6)
    d.line([(64, 202), (232, 202)], fill=(232, 199, 102), width=4)
    for i, (x, y) in enumerate(eletrodos):
        cor = (87, 255, 138) if i == eletrodo_aceso else (232, 199, 102)
        d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=cor,
                  outline=(122, 92, 0), width=2)
    for x, y in [(42, 330), (72, 340), (206, 340), (236, 330)]:
        d.rounded_rectangle([x, y, x + 20, y + 28], 3, fill=(34, 53, 43),
                            outline=(13, 23, 17), width=2)
    d.text((148, 372), "sinal do código, não da cabeça",
           font=F_MONO_P, fill=(169, 198, 179), anchor="mm")


def desenhar_osciloscopio(d, onda, progresso, resultado):
    d.rounded_rectangle([288, 118, 792, 382], 16, fill=(40, 53, 46),
                        outline=(13, 23, 17), width=2)
    d.rounded_rectangle([306, 134, 774, 316], 24, fill=(16, 22, 15),
                        outline=(5, 8, 5), width=3)
    x0, y0, x1, y1 = 322, 148, 758, 302
    d.rounded_rectangle([x0, y0, x1, y1], 14, fill=(7, 18, 12))
    for i in range(11):
        x = x0 + (x1 - x0) * i / 10
        d.line([(x, y0), (x, y1)], fill=(29, 58, 47))
    for i in range(5):
        y = y0 + (y1 - y0) * i / 4
        d.line([(x0, y), (x1, y)], fill=(29, 58, 47))
    pico = max(abs(v) for v in onda) or 1.0
    ate = max(2, int(len(onda) * progresso))
    pontos = []
    for i in range(ate):
        x = x0 + (x1 - x0) * i / (len(onda) - 1)
        y = (y0 + y1) / 2 - (onda[i] / pico) * ((y1 - y0) / 2 - 10)
        pontos.append((x, y))
    if len(pontos) > 1:
        d.line(pontos, fill=(30, 110, 60), width=5)
        d.line(pontos, fill=(87, 255, 138), width=2)
        px, py = pontos[-1]
        d.ellipse([px - 4, py - 4, px + 4, py + 4], fill=(214, 255, 226))
    d.ellipse([316, 328, 328, 340], fill=(87, 255, 138))
    d.text((336, 334), "OSCILOSCÓPIO · sintético",
           font=F_MONO, fill=(159, 184, 168), anchor="lm")
    d.text((774, 334), resultado["classificacao"], font=F_MONO_B,
           fill=(242, 232, 201), anchor="rm")
    # botões do painel
    for i, rotulo in enumerate(["repouso", "foco", "sono", "misto"]):
        bx = 316 + i * 104
        ativo = rotulo == "repouso"
        d.rounded_rectangle([bx, 348, bx + 94, 372], 7,
                            fill=(87, 184, 122) if ativo else (44, 61, 51),
                            outline=(13, 23, 17), width=2)
        d.text((bx + 47, 360), rotulo, font=F_MONO_B,
               fill=(6, 19, 11) if ativo else (230, 240, 232), anchor="mm")


def desenhar_bandas(d, resultado):
    pot = resultado["potencias_uv2"]
    rel = resultado["relativas"]
    maior = max(pot.values()) or 1.0
    x = 28
    for nome in ("delta", "teta", "alfa", "beta", "gama"):
        largura = 764 / 5
        d.text((x, 402), f"{nome} {pot[nome]:.3f} µV² ({rel[nome] * 100:.1f}%)",
               font=F_MONO_P, fill=(216, 230, 220))
        d.rounded_rectangle([x, 424, x + largura - 16, 440], 4,
                            fill=(8, 19, 13), outline=(44, 74, 56))
        preenchido = (largura - 16) * pot[nome] / maior
        if preenchido > 4:
            d.rounded_rectangle([x, 424, x + preenchido, 440], 4,
                                fill=CORES_BANDA[nome])
        x += largura


def quadro(progresso, eletrodo_aceso, onda, resultado):
    img = Image.new("RGB", (L, A), (16, 35, 27))
    d = ImageDraw.Draw(img)
    for y in range(A):  # vinheta simples da bancada
        tom = int(26 - 14 * y / A)
        d.line([(0, y), (L, y)], fill=(tom - 10, tom + 14, tom + 2))
    d.rounded_rectangle([14, 12, L - 14, A - 12], 14, outline=(10, 18, 13),
                        width=2)
    for cx, cy in [(26, 24), (L - 26, 24), (26, A - 24), (L - 26, A - 24)]:
        d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(140, 155, 145),
                  outline=(44, 56, 49), width=2)
        d.line([(cx - 4, cy + 3), (cx + 4, cy - 3)], fill=(44, 56, 49),
               width=2)
    d.text((L / 2, 36), "ARA 926 · Interfaces Neurais", font=F_TITULO,
           fill=(242, 232, 201), anchor="mm")
    d.text((L / 2, 62), "o osciloscópio escuta um sinal inventado — e classifica o que ouve",
           font=F_SUB, fill=(185, 207, 192), anchor="mm")
    d.rounded_rectangle([110, 78, L - 110, 106], 6, fill=(244, 211, 94),
                        outline=(122, 92, 0), width=2)
    d.text((L / 2, 92), "⚠ SINAL 100% SINTÉTICO — nenhum cérebro conectado",
           font=F_MONO_B, fill=(58, 43, 0), anchor="mm")
    desenhar_capacete(d, eletrodo_aceso)
    desenhar_osciloscopio(d, onda, progresso, resultado)
    desenhar_bandas(d, resultado)
    return img


def main():
    sinal = core.gerar_sinal("repouso", seed=core.SEED_PADRAO)
    onda = core.forma_de_onda(core.aplicar_filtro(sinal, "iir"), 436)
    resultado = core.demo()
    assets = RAIZ / "assets"
    assets.mkdir(exist_ok=True)
    quadro(1.0, 2, onda, resultado).save(assets / "print.png")
    quadros = [quadro((i + 1) / 12, i % 8, onda, resultado) for i in range(12)]
    quadros[0].save(assets / "demo.gif", save_all=True,
                    append_images=quadros[1:], duration=140, loop=0)
    print("assets/print.png e assets/demo.gif gerados (820x460, 12 quadros)")


if __name__ == "__main__":
    main()
