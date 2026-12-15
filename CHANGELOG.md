# Changelog

## 1.0.0 — 2026-12-15

- Primeira versão do ARA 926 Interfaces Neurais: gerador de sinal 100%
  sintético e rotulado (senoides por perfil — repouso, foco, sono, misto —
  mais ruído gaussiano determinístico com seed), filtros de média móvel e
  passa-baixa IIR, potência por banda de frequência (delta, teta, alfa,
  beta, gama) pelo algoritmo de Goertzel e classificador por limiares
  explícitos sobre as potências relativas.
- Honestidade: nenhum cérebro, eletrodo ou sensor é lido; os estados
  classificados são do sinal simulado. Aviso explícito no README, na CLI
  e na interface.
- Interface de bancada de laboratório (capacete de eletrodos com fios e
  osciloscópio de fósforo verde) em 127.0.0.1:9260; CLI com demo, gerar,
  analisar (CSV), classificar, grafico e serve; demo determinística
  offline (perfil repouso, seed 926).
