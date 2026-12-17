# Revisão independente de 16/12/2026

A cópia altera app/web/demo.js e scripts/browser_smoke.cjs. O original mantinha previsões do lote após editar um perfil. Agora a tela limpa resultados ao editar, restaurar ou trocar a seleção e descarta respostas anteriores. Alterar apenas o limiar preserva o risco.

## Evidências

- Linux, Python 3.12.16, dependências de execução fixadas, pytest 9.2.0 e httpx 0.28.1. Executados python scripts/download_data.py e python -m pytest -q. Antes e depois da correção, 67 testes passaram com dois avisos de depreciação (OpenTelemetry e TestClient). O CSV é necessário para sete testes e fica fora do pacote.
- python -m src.modeling.decision --output ../rerun reproduziu os quatro arquivos em reports/decision após normalizar quebras de linha. A curva é da validação interna com modelo treinado em 4.225 linhas. A API usa o artefato V2 treinado em 5.634 linhas.
- A nova verificação falhou na versão original com três previsões obsoletas. Após a correção, o roteiro passou no Chromium 158 com FastAPI local, desktop e viewport móvel. Inclui edição válida e inválida, restauração e resposta atrasada. Veja scripts/browser_smoke.cjs e browser-audit.json. O pacote de revisão trazia as capturas originais.
- Este relatório descreve o estado na revisão independente, antes de sua integração na branch. Confira o workflow para o estado posterior do build e smoke de contêiner.

## Repetição após integração na branch

Windows, Python 3.14.10: 67 testes passaram, com os mesmos dois avisos; pip check sem dependências quebradas. Chrome 159.0.8154.60: o fluxo local passou incluindo a troca de perfil, e o axe não apontou violações na amostra verificada. As capturas foram regravadas. O workflow foi preparado para testar Docker com limite de 512 MiB; consulte os logs do PR para o resultado desta execução.
