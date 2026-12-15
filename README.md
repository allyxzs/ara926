# ARA 926 — Interfaces Neurais

![Demonstração do Interfaces Neurais](assets/demo.gif)

<img src="assets/logo.svg" width="96" align="left" alt="Logo do ARA 926">

**O osciloscópio escuta um sinal inventado — e classifica o que ouve.**

O Interfaces Neurais é um laboratório local para estudar como um sinal do
tipo EEG seria **gerado, filtrado, medido por banda de frequência e
classificado**: soma de senoides com frequências e amplitudes declaradas,
ruído pseudoaleatório determinístico (seed), filtros de média móvel e
passa-baixa IIR, potência por banda (delta, teta, alfa, beta, gama) pelo
algoritmo de **Goertzel** e um classificador por **limiares explícitos**
sobre as potências relativas — cada veredito vem com a regra que o produziu.

> **⚠ Honestidade, sem letra miúda: este agente NÃO lê cérebro de verdade.**
> Não há eletrodo, headset nem sensor conectado — o capacete da interface é
> decorativo. O sinal é **100% sintético** (senoides + ruído com seed) e os
> estados classificados ("repouso relaxado", "foco/atenção" etc.) descrevem
> o **sinal simulado**, nunca uma pessoa. Nada aqui é diagnóstico, leitura
> mental ou interface cérebro-máquina real; é processamento de sinais
> clássico e reproduzível sobre uma forma de onda conhecida.

![Interface do Interfaces Neurais](assets/print.png)

## O que ele faz

- **Gera sinal sintético rotulado** em quatro perfis (`repouso`, `foco`,
  `sono`, `misto`), cada um uma soma declarada de senoides em
  2/6/10/20/38 Hz mais ruído gaussiano com seed — mesmos parâmetros, mesmo
  sinal, byte a byte. Amostragem padrão de 250 Hz por 4 s (1.000 amostras),
  amplitudes em µV *simulados*.
- **Filtra** com média móvel centrada (janela 5) ou passa-baixa IIR de
  1ª ordem com corte em 50 Hz (`y[i] = y[i-1] + alfa·(x[i] − y[i-1])`).
- **Mede a potência por banda** somando o algoritmo de Goertzel em cada Hz
  inteiro da banda: delta 1–3, teta 4–7, alfa 8–12, beta 13–29 e
  gama 30–45 Hz. Para uma senoide pura de amplitude A na frequência medida,
  o Goertzel devolve exatamente A²/2.
- **Classifica por limiares** sobre as potências relativas, nesta ordem:
  delta ≥ 0,45 → sono profundo (simulado); teta ≥ 0,40 →
  sonolência/meditação (simulado); beta ≥ 0,35 → foco/atenção (simulado);
  gama ≥ 0,25 → processamento intenso (simulado); alfa ≥ 0,35 e beta < 0,25
  → repouso relaxado (simulado); senão, misto/indefinido (simulado).
- **Analisa CSV seu** (`tempo_s,amplitude` ou coluna única de amplitudes),
  inferindo a taxa de amostragem da coluna de tempo — útil para exercitar o
  mesmo pipeline sobre qualquer série que você tenha.

## Exemplos reais (demo offline, valores conferidos)

A demo gera o perfil `repouso` com seed 926 (senoides de 0,6 µV em 2 Hz,
0,8 em 6 Hz, 2,0 em 10 Hz, 1,0 em 20 Hz e 0,4 em 38 Hz, ruído σ = 0,3 µV),
filtra com o passa-baixa IIR e mede:

| Banda | Faixa | Potência (µV² simulados) | Relativa |
|---|---|---:|---:|
| delta | 1–3 Hz | 0,1738 | 5,97% |
| teta | 4–7 Hz | 0,3052 | 10,48% |
| **alfa** | 8–12 Hz | **1,9414** | **66,67%** |
| beta | 13–29 Hz | 0,4368 | 15,00% |
| gama | 30–45 Hz | 0,0545 | 1,87% |

- Classificação: **repouso relaxado (simulado)** — regra aplicada:
  "alfa relativa 0.667 >= 0,35 e beta 0.150 < 0,25".
- Banda dominante **alfa**; razão alfa/beta **4,4448**; razão beta/teta
  **1,4309**; RMS bruto 1,7770 µV → filtrado 1,7202 µV; pico 4,4076 µV
  (tudo simulado).
- Os outros perfis (mesma seed 926): `foco` → **foco/atenção (simulado)**
  (beta relativa 0,775); `sono` → **sono profundo (simulado)** (delta
  relativa 0,888); `misto` → **misto/indefinido (simulado)** (nenhum limiar
  atingido; relativas entre 0,151 e 0,219).
- O arquivo [`exemplo/sinal.csv`](exemplo/sinal.csv) é exatamente o sinal da
  demo (1.000 amostras + cabeçalho); analisá-lo reproduz os números acima.

![Gráfico do sinal de demonstração](assets/grafico.svg)

## Como rodar

Só Python 3.10+ da biblioteca padrão — nenhuma dependência.

```bash
./bin/ara926 demo                                   # demonstração offline (JSON)
./bin/ara926 gerar --perfil foco --seed 42          # gera e analisa um perfil
./bin/ara926 gerar --perfil sono --saida meu.csv    # grava o sinal sintético em CSV
./bin/ara926 analisar exemplo/sinal.csv             # Goertzel + classificação de um CSV
./bin/ara926 analisar meu.csv --fs 250 --filtro media
./bin/ara926 classificar --perfil misto             # só o estado e a regra aplicada
./bin/ara926 grafico                                # regenera assets/grafico.svg
./bin/ara926 serve                                  # interface web (abaixo)
./bin/ara926 --version
```

Opções do `gerar`: `--perfil repouso|foco|sono|misto`, `--seed N`,
`--duracao S`, `--fs HZ`, `--ruido SIGMA`, `--filtro nenhum|media|iir`,
`--saida ARQUIVO.csv`.

## Interface web

```bash
./bin/ara926 serve        # http://127.0.0.1:9260
```

Uma bancada de laboratório: à esquerda o capacete de eletrodos com fios
(decorativo — a placa amarela avisa que nenhum cérebro está conectado), à
direita o osciloscópio de fósforo verde desenhando a forma de onda real
devolvida pela API. Os botões de perfil, o seletor de filtro e a seed do
ruído chamam `POST /api/analisar`; abaixo, as barras de potência por banda
e a ficha do classificador com o estado, a regra aplicada e as razões
alfa/beta e beta/teta.

## API JSON (local)

| Rota | O que devolve |
|---|---|
| `GET /` | a interface (bancada com capacete e osciloscópio) |
| `GET /api/health` | `{"ok": true, "agente": "ARA 926 Interfaces Neurais", "aviso": …}` |
| `GET /api/demo` | análise da demo (repouso, seed 926) + `forma_de_onda` |
| `GET /api/analisar?perfil=foco&seed=926&filtro=iir` | análise do perfil pedido |
| `POST /api/analisar` | `{"perfil", "seed", "filtro", "duracao", "ruido"}` ou `{"amostras": [...], "fs": 250}` |

A resposta traz `potencias_uv2`, `relativas`, `banda_dominante`,
`razao_alfa_beta`, `razao_beta_teta`, `classificacao`, `regra_aplicada`,
`forma_de_onda` (para desenhar) e o `aviso` de que o sinal é sintético.

## Testes

```bash
make test        # ou: python3 -m unittest discover -s tests -v
make check       # testes + demo + gráfico conferido byte a byte
```

Os testes cobrem a geração determinística com seed, os dois filtros, o
Goertzel contra uma senoide pura de potência conhecida (A²/2), as regras do
classificador, a ida e volta do CSV, a demo, a CLI e o servidor
(`/api/health`, UI, `/api/demo` e `POST /api/analisar`).

## Privacidade

Tudo roda na sua máquina, só em `127.0.0.1:9260`, sem rede externa, sem CDN
e sem dependências além da biblioteca padrão do Python. Nenhum dado sai do
computador — e, reforçando, nenhum dado de cérebro entra nele: o sinal é
inventado pelo próprio código.

## Licença

MIT — Copyright (c) 2026 allyxzs. Veja [LICENSE](LICENSE).
