# Validação local V2 × V3

**Adendo da Etapa 07.** A nota local abaixo é histórica: não houve Docker local naquela rodada. A [CI da revisão V3, commit `927afcf`](https://github.com/LuanGabriel12/customer-churn-ml/actions/runs/49883081758), depois passou nos cinco jobs, incluindo a construção e execução real da imagem com limite de 512 MiB e chamadas de saúde, demonstração, previsão individual e lote. A leitura de memória de 121 MiB foi uma amostra, não medição de pico ou teste de carga. Não houve deploy.

| Critério | V2 reproduzida | V3 validada |
|---|---|---|
| Árvore base | checkout local c263f324bfed1ffd752c15bab4ffa7e5e4ae677a | base pública 89f98f7fc5781794e0a12512c1dc0117abaa3855, diferença de quatro linhas no README; branch isolada |
| Predição | Logistic Regression, classe positiva Yes, quatro contratos | Mesmos artefato, pipeline, OpenAPI e contratos; demonstração em rotas separadas |
| Teste histórico (mesmo critério) | accuracy 80,55%, precisão 65,72%, recall 55,88%, F1 60,40% no retreino local sem gravar artefatos | Mesmo artefato, não retunado. Valores históricos são referência V2 e não uma métrica nova |
| Decisão | classificação original do modelo | simulação independente de custo com três custos FN:FP; dois conjuntos internos, resultados OOF separados dos de validação |
| Suíte no Windows | 60 passaram | 67 passaram, 2 avisos de depreciação já presentes |
| Interface | Swagger, exemplos de API | 3 perfis fictícios editáveis, individual/lote, ajuste de limiar, tabela e gráfico, evidência em desktop e móvel simulado |
| Observabilidade | health e metadados | contagem, erros e latência por rota; restrição de requisições no modo público; nenhum valor individual registrado |
| Container/CI | Workflow Ubuntu 3.12/3.14, teste e pip-audit; sem Dockerfile | Dockerfile preparado e smoke do container no workflow; Docker e execução remota não verificados nesta etapa |

## Evidência e comandos

- Estado original e entradas: [V2_BASELINE.md](V2_BASELINE.md), SHA do CSV canônico em arquivo ignorado, preservado na árvore local. Nenhuma métrica por registro ou CSV bruto entrou no commit.
- `python -m src.modeling.decision`: 4.225 desenvolvimento, 1.409 validação interna, 1.409 teste histórico excluído. Limiar por custo: 1:1 → 0,53, 3:1 → 0,24, 5:1 → 0,16. [Tabela CSV](decision/comparison.csv) · [curva CSV](decision/validation_curve.csv) · [gráfico](decision/validation_chart.svg).
- `python -m pytest -q`: **67/67**. Os sete novos testes cobrem custo, empate, igualdade de limiar, seleção da classe positiva, índices OOF, compatibilidade do OpenAPI, equivalência individual/lote, limites, ativos da demo e métricas.
- `python -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --no-access-log` + `node scripts/browser_smoke.cjs` (Playwright 1.66.0 e axe-core 4.14.1 instalados em diretório temporário). Informe `NODE_PATH` para os módulos instalados fora do repositório; `CHURN_CHROME` pode apontar para Chrome existente; sem ele instale o Chromium de Playwright. Chrome 159.0.8154.60: perfil e lote pela API real; probabilidade fixa ao mover limiar; foco e acionamento por teclado; campos inválidos; lote zero/acima de 100 via rotas reais; mensagens 503/429 exercitadas por resposta simulada; zero violações axe nas regras testadas (desktop 1440×1100 e viewport 390×844, **não dispositivo físico**). Isso não equivale a auditoria integral de acessibilidade.
- Capturas reais: [desktop](../docs/images/v3-desktop.png) · [móvel](../docs/images/v3-mobile.png).
- `docker`/Podman não encontrados no Windows. Workflow revisado, não executado remotamente nesta etapa. Nenhum destino de hospedagem autorizado foi fornecido, então não houve implantação pública, custo ou URL inventada.

## Arquivos alterados

- `src/modeling/decision.py`: experimento e geração dos agregados.
- `app/main.py`, `app/demo.py`, `app/web/*`: rotas e ativos da demo, limites e diagnóstico.
- `tests/test_decision_v3.py` e `scripts/browser_smoke.cjs`: testes Python e roteiro automatizado de navegador.
- `Dockerfile`, `.dockerignore`, `requirements-runtime.txt`, `requirements.txt`, `.github/workflows/ci.yml`: instalação, empacotamento e smoke.
- `README.md`, `docs/V3_DECISAO.md`, `docs/images/*`, `examples/*.json`, `reports/V2_BASELINE.md`, este relatório e `reports/decision/*`: instruções, exemplos fictícios e evidências.
