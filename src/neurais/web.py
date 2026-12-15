"""UI-objeto do ARA 926: bancada de laboratório com capacete de eletrodos
(com fios) ligado a um osciloscópio de fósforo verde. HTML/CSS/JS inline,
sem CDN nem fonte externa; os controles chamam a API local."""

PAGINA = r"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>ARA 926 — Interfaces Neurais (sinal sintético)</title>
<style>
  * { box-sizing: border-box; }
  body { margin:0; min-height:100vh; font-family: Georgia, 'Times New Roman', serif;
    background: radial-gradient(1100px 600px at 50% -10%, #23473a 0%, #10231b 55%, #08130e 100%);
    color:#e6f0e8; padding:22px 14px 34px; }
  .bancada { max-width:1060px; margin:0 auto; background:linear-gradient(180deg,#2b3a33,#1c2923 70%,#16211b);
    border:2px solid #0a120d; border-radius:14px; box-shadow:0 24px 60px rgba(0,0,0,.65), inset 0 1px 0 #4a6355;
    padding:20px 22px 22px; position:relative; }
  .parafuso { position:absolute; width:13px; height:13px; border-radius:50%;
    background:radial-gradient(circle at 35% 30%, #cfd8d2, #6b7a70 60%, #39463e);
    box-shadow:inset 0 -2px 3px rgba(0,0,0,.6); }
  .parafuso::after { content:""; position:absolute; left:1px; right:1px; top:5px; height:2px;
    background:#2c3831; transform:rotate(38deg); }
  .p1{top:10px;left:10px}.p2{top:10px;right:10px}.p3{bottom:10px;left:10px}.p4{bottom:10px;right:10px}
  header { text-align:center; margin:2px 30px 6px; }
  h1 { margin:0; font-size:30px; letter-spacing:.14em; font-variant:small-caps; color:#f2e8c9;
    text-shadow:0 2px 0 #000; }
  .sub { font-style:italic; color:#b9cfc0; margin-top:2px; }
  .placa-aviso { margin:12px auto 16px; max-width:860px; text-align:center;
    background:linear-gradient(180deg,#f4d35e,#dfae2e); color:#3a2b00; border:2px solid #7a5c00;
    border-radius:6px; padding:8px 14px; font-family:'Courier New',monospace; font-weight:bold;
    font-size:14px; box-shadow:0 3px 0 #7a5c00; }
  .palco { display:flex; gap:18px; flex-wrap:wrap; align-items:stretch; }
  .capacete { flex:0 1 330px; background:linear-gradient(180deg,#31463b,#22352b);
    border:1px solid #101d16; border-radius:12px; padding:12px 10px 8px; text-align:center;
    box-shadow:inset 0 1px 0 #4d6a58; }
  .capacete figcaption { font-family:'Courier New',monospace; font-size:12px; color:#a9c6b3; margin-top:4px; }
  .eletrodo { fill:#e8c766; stroke:#7a5c00; stroke-width:1.4; }
  .eletrodo.aceso { fill:#57ff8a; }
  .osciloscopio { flex:1 1 520px; background:linear-gradient(180deg,#3d4a43,#28352e 60%,#1f2b24);
    border:2px solid #0d1711; border-radius:16px; padding:16px 18px 14px;
    box-shadow:inset 0 2px 0 #5c7163, 0 10px 24px rgba(0,0,0,.5); }
  .tela-moldura { background:#10160f; border-radius:26px; padding:14px;
    box-shadow:inset 0 0 0 3px #050805, inset 0 6px 18px #000; }
  canvas#tela { display:block; width:100%; height:250px; background:#07120c; border-radius:16px; }
  .rotulo-tela { display:flex; justify-content:space-between; font-family:'Courier New',monospace;
    font-size:12px; color:#9fb8a8; margin-top:8px; }
  .lampada { display:inline-block; width:11px; height:11px; border-radius:50%;
    background:#57ff8a; box-shadow:0 0 10px #57ff8a; vertical-align:-1px; margin-right:6px; }
  .controles { display:flex; gap:10px; flex-wrap:wrap; align-items:flex-end; margin-top:16px; }
  .grupo { display:flex; flex-direction:column; gap:5px; }
  .grupo span { font-family:'Courier New',monospace; font-size:11px; letter-spacing:.12em;
    text-transform:uppercase; color:#a9c6b3; }
  .botoes-perfil { display:flex; gap:6px; flex-wrap:wrap; }
  button.perfil { font-family:'Courier New',monospace; font-size:13px; cursor:pointer;
    background:linear-gradient(180deg,#46584c,#2c3d33); color:#e6f0e8; border:1px solid #0d1711;
    border-bottom:3px solid #0d1711; border-radius:8px; padding:8px 12px; }
  button.perfil.ativo { background:linear-gradient(180deg,#57b87a,#2e7d4f); color:#06130b; font-weight:bold; }
  select, input[type=number] { font-family:'Courier New',monospace; font-size:14px;
    background:#0e1a13; color:#9fe8b8; border:1px solid #3c5a48; border-radius:6px; padding:7px 8px; }
  input[type=number] { width:96px; }
  button#capturar { margin-left:auto; font-family:'Courier New',monospace; font-weight:bold;
    font-size:15px; cursor:pointer; color:#2a1d00; padding:12px 20px; border-radius:10px;
    background:linear-gradient(180deg,#ffd968,#e0a83c); border:1px solid #7a5c00;
    border-bottom:4px solid #7a5c00; box-shadow:0 6px 14px rgba(0,0,0,.45); }
  button#capturar:active { transform:translateY(2px); border-bottom-width:2px; }
  .leitura { display:flex; gap:18px; flex-wrap:wrap; margin-top:18px; }
  .bandas { flex:1 1 460px; background:#14231a; border:1px solid #2c4a38; border-radius:10px; padding:14px 16px; }
  .bandas h2, .veredito h2 { margin:0 0 10px; font-size:15px; letter-spacing:.14em;
    font-variant:small-caps; color:#f2e8c9; }
  .barra-linha { display:grid; grid-template-columns:118px 1fr 128px; gap:10px; align-items:center;
    font-family:'Courier New',monospace; font-size:13px; margin:7px 0; }
  .trilho { height:16px; background:#08130d; border:1px solid #2c4a38; border-radius:4px; overflow:hidden; }
  .preenchimento { height:100%; width:0; transition:width .45s ease; }
  .veredito { flex:0 1 330px; background:linear-gradient(180deg,#f6efdb,#e9dfc4); color:#33290f;
    border-radius:4px; padding:14px 18px 16px; box-shadow:0 8px 18px rgba(0,0,0,.45);
    transform:rotate(-.6deg); }
  .veredito h2 { color:#6b5510; }
  .estado { font-size:23px; font-weight:bold; line-height:1.15; }
  .regra, .numeros { font-family:'Courier New',monospace; font-size:13px; margin-top:8px; line-height:1.55; }
  footer { text-align:center; margin-top:18px; font-family:'Courier New',monospace;
    font-size:12px; color:#87a893; }
  .erro { color:#ff9d8a; font-family:'Courier New',monospace; min-height:18px; margin-top:8px; }
</style>
</head>
<body>
<main class="bancada">
  <span class="parafuso p1"></span><span class="parafuso p2"></span>
  <span class="parafuso p3"></span><span class="parafuso p4"></span>
  <header>
    <h1>ARA 926 · Interfaces Neurais</h1>
    <div class="sub">o osciloscópio escuta um sinal inventado — e classifica o que ouve</div>
  </header>
  <div class="placa-aviso">⚠ SINAL 100% SINTÉTICO — nenhum cérebro, eletrodo ou sensor conectado.
    Os estados são do sinal simulado, não de uma pessoa.</div>

  <div class="palco">
    <figure class="capacete" style="margin:0">
      <svg viewBox="0 0 300 300" width="100%" role="img" aria-label="Capacete de eletrodos de laboratório com fios">
        <!-- fios saindo do capacete -->
        <path d="M70 96 C 20 70, 14 150, 40 236" fill="none" stroke="#c8543f" stroke-width="3"/>
        <path d="M110 62 C 60 26, 30 120, 66 244" fill="none" stroke="#e0a83c" stroke-width="3"/>
        <path d="M190 62 C 244 26, 272 120, 238 244" fill="none" stroke="#5b7fb8" stroke-width="3"/>
        <path d="M232 96 C 282 70, 288 150, 262 236" fill="none" stroke="#7a9e7e" stroke-width="3"/>
        <path d="M150 48 C 150 14, 210 8, 252 30" fill="none" stroke="#b9cfc0" stroke-width="3"/>
        <!-- cabeça de perfil -->
        <path d="M108 262 L108 208 C84 196 74 168 80 140 C88 104 118 88 150 88
                 C186 88 212 112 214 146 C215 162 222 172 216 182 L206 190
                 C210 202 204 212 194 214 L194 262 Z"
              fill="#d9b48f" stroke="#8a6742" stroke-width="2"/>
        <circle cx="188" cy="152" r="4" fill="#33241a"/>
        <path d="M196 196 q8 4 16 0" fill="none" stroke="#8a6742" stroke-width="2"/>
        <!-- capacete (domo de tiras) -->
        <path d="M72 138 C76 76 112 44 150 44 C188 44 224 76 228 138 L206 138
                 C202 94 180 66 150 66 C120 66 98 94 94 138 Z"
              fill="#31463b" stroke="#16241b" stroke-width="2"/>
        <path d="M86 104 C116 84 184 84 214 104" fill="none" stroke="#16241b" stroke-width="5"/>
        <path d="M150 44 L150 66" stroke="#16241b" stroke-width="5"/>
        <path d="M72 138 L228 138" stroke="#e8c766" stroke-width="4"/>
        <!-- eletrodos -->
        <g id="eletrodos">
          <circle class="eletrodo" cx="70" cy="96" r="8"/><circle class="eletrodo" cx="110" cy="62" r="8"/>
          <circle class="eletrodo" cx="150" cy="50" r="8"/><circle class="eletrodo" cx="190" cy="62" r="8"/>
          <circle class="eletrodo" cx="232" cy="96" r="8"/><circle class="eletrodo" cx="94" cy="122" r="7"/>
          <circle class="eletrodo" cx="206" cy="122" r="7"/><circle class="eletrodo" cx="150" cy="96" r="7"/>
        </g>
        <!-- plugues na base -->
        <g fill="#22352b" stroke="#0d1711"><rect x="30" y="236" width="20" height="26" rx="3"/>
        <rect x="56" y="244" width="20" height="26" rx="3"/><rect x="228" y="244" width="20" height="26" rx="3"/>
        <rect x="252" y="236" width="20" height="26" rx="3"/></g>
      </svg>
      <figcaption>capacete de eletrodos — decorativo: o sinal nasce no código, não numa cabeça</figcaption>
    </figure>

    <section class="osciloscopio">
      <div class="tela-moldura"><canvas id="tela" width="760" height="250"></canvas></div>
      <div class="rotulo-tela">
        <span><span class="lampada"></span>OSCILOSCÓPIO · canal único sintético</span>
        <span id="rotulo-sinal">aguardando captura…</span>
      </div>
      <div class="controles">
        <div class="grupo"><span>Perfil do sinal</span>
          <div class="botoes-perfil" id="perfis">
            <button class="perfil ativo" data-perfil="repouso">repouso</button>
            <button class="perfil" data-perfil="foco">foco</button>
            <button class="perfil" data-perfil="sono">sono</button>
            <button class="perfil" data-perfil="misto">misto</button>
          </div>
        </div>
        <div class="grupo"><span>Filtro</span>
          <select id="filtro">
            <option value="iir" selected>passa-baixa IIR 50 Hz</option>
            <option value="media">média móvel (5)</option>
            <option value="nenhum">nenhum</option>
          </select>
        </div>
        <div class="grupo"><span>Seed do ruído</span>
          <input type="number" id="seed" value="926" min="0" step="1">
        </div>
        <button id="capturar">▶ Capturar sinal sintético</button>
      </div>
      <div class="erro" id="erro"></div>
    </section>
  </div>

  <div class="leitura">
    <section class="bandas">
      <h2>Potência por banda (Goertzel)</h2>
      <div id="barras"></div>
    </section>
    <section class="veredito">
      <h2>Ficha do classificador</h2>
      <div class="estado" id="estado">—</div>
      <div class="regra" id="regra">capture um sinal para classificar (por limiares explícitos).</div>
      <div class="numeros" id="numeros"></div>
    </section>
  </div>

  <footer>ARA 926 · local e privado em 127.0.0.1:9260 · senoides + ruído com seed, filtros,
    Goertzel e limiares — nada sai desta máquina</footer>
</main>
<script>
const CORES = {delta:"#5b7fb8", teta:"#7a9e7e", alfa:"#3fae6a", beta:"#e0a83c", gama:"#c8543f"};
const FAIXAS = {delta:"1–3 Hz", teta:"4–7 Hz", alfa:"8–12 Hz", beta:"13–29 Hz", gama:"30–45 Hz"};
let perfil = "repouso", onda = [], animacao = null;

document.querySelectorAll("button.perfil").forEach(b => b.addEventListener("click", () => {
  document.querySelectorAll("button.perfil").forEach(x => x.classList.remove("ativo"));
  b.classList.add("ativo"); perfil = b.dataset.perfil; capturar();
}));
document.getElementById("capturar").addEventListener("click", capturar);
document.getElementById("filtro").addEventListener("change", capturar);

function desenharTela(progresso) {
  const c = document.getElementById("tela"), ctx = c.getContext("2d");
  const W = c.width, H = c.height;
  ctx.fillStyle = "#07120c"; ctx.fillRect(0, 0, W, H);
  ctx.strokeStyle = "#1d3a2f"; ctx.lineWidth = 1;
  for (let i = 0; i <= 10; i++) { ctx.beginPath(); ctx.moveTo(W*i/10, 0); ctx.lineTo(W*i/10, H); ctx.stroke(); }
  for (let i = 0; i <= 4; i++) { ctx.beginPath(); ctx.moveTo(0, H*i/4); ctx.lineTo(W, H*i/4); ctx.stroke(); }
  if (!onda.length) return;
  const pico = Math.max(...onda.map(Math.abs), 0.001);
  const ate = Math.max(2, Math.floor(onda.length * progresso));
  ctx.strokeStyle = "#57ff8a"; ctx.lineWidth = 2.2;
  ctx.shadowColor = "#57ff8a"; ctx.shadowBlur = 7;
  ctx.beginPath();
  for (let i = 0; i < ate; i++) {
    const x = W * i / (onda.length - 1), y = H/2 - (onda[i]/pico) * (H/2 - 14);
    i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
  }
  ctx.stroke(); ctx.shadowBlur = 0;
  const i = ate - 1, x = W * i / (onda.length - 1), y = H/2 - (onda[i]/pico) * (H/2 - 14);
  ctx.fillStyle = "#d6ffe2"; ctx.beginPath(); ctx.arc(x, y, 4, 0, 7); ctx.fill();
}

function animar() {
  cancelAnimationFrame(animacao);
  const inicio = performance.now();
  const passo = agora => {
    const p = Math.min(1, (agora - inicio) / 1100);
    desenharTela(p);
    document.querySelectorAll(".eletrodo").forEach((e, i) =>
      e.classList.toggle("aceso", Math.floor(p * 16) % 8 === i));
    if (p < 1) animacao = requestAnimationFrame(passo);
  };
  animacao = requestAnimationFrame(passo);
}

async function capturar() {
  const erro = document.getElementById("erro"); erro.textContent = "";
  try {
    const resp = await fetch("/api/analisar", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({perfil, filtro: document.getElementById("filtro").value,
                            seed: Number(document.getElementById("seed").value || 926)})
    });
    const dados = await resp.json();
    if (!resp.ok) throw new Error(dados.erro || resp.status);
    onda = dados.forma_de_onda; animar();
    document.getElementById("rotulo-sinal").textContent =
      `${dados.perfil} · seed ${dados.seed} · ${dados.amostras} amostras a ${dados.fs_hz} Hz · pico ${dados.pico_uv} µV simulados`;
    const maior = Math.max(...Object.values(dados.potencias_uv2));
    document.getElementById("barras").innerHTML = Object.keys(CORES).map(nome => `
      <div class="barra-linha"><span>${nome} ${FAIXAS[nome]}</span>
        <div class="trilho"><div class="preenchimento" style="background:${CORES[nome]};
          width:${(100 * dados.potencias_uv2[nome] / maior).toFixed(1)}%"></div></div>
        <span>${dados.potencias_uv2[nome].toFixed(3)} µV² · ${(100*dados.relativas[nome]).toFixed(1)}%</span></div>`).join("");
    document.getElementById("estado").textContent = dados.classificacao;
    document.getElementById("regra").textContent = "regra: " + dados.regra_aplicada;
    document.getElementById("numeros").innerHTML =
      `banda dominante: ${dados.banda_dominante}<br>razão alfa/beta: ${dados.razao_alfa_beta}` +
      `<br>razão beta/teta: ${dados.razao_beta_teta}<br>RMS bruto ${dados.rms_bruto_uv} → ` +
      `filtrado ${dados.rms_filtrado_uv} µV<br>filtro: ${dados.filtro}`;
  } catch (e) { erro.textContent = "Erro ao capturar: " + e.message; }
}
desenharTela(0); capturar();
</script>
</body>
</html>
"""
