# Customer Churn Intelligence V3

**Quantos clientes a equipe consegue contatar?** Na validação interna com 1.409 clientes, baixar o limiar de 0,50 para 0,24 reduziu os falsos negativos de 174 para 70 e dobrou os clientes sinalizados de 304 para 608. No cenário 3:1, o custo simulado caiu 17,89%. O ganho simulado exige o dobro da capacidade de contato; não é uma comparação sob o mesmo orçamento. O estudo não mediu cancelamentos evitados.

Previsão de cancelamento na FastAPI, com um laboratório de decisões em português. Três perfis fictícios permitem testar a API individualmente ou em lote. A simulação muda o **limiar de contato**, sem recalcular a probabilidade ou alterar a classificação original. Ao editar, restaurar ou trocar o perfil ou a seleção do lote, a interface limpa a previsão anterior e ignora respostas atrasadas.

**Quick overview (EN).** Customer churn risk scored by a scikit-learn pipeline and served by FastAPI. The Portuguese demo uses editable fictional profiles, batch inference and a threshold simulator fed by aggregate internal validation results. Cost-sensitive thresholds were chosen on development-only out-of-fold predictions and evaluated on a separate internal holdout. The legacy four API contracts and model remain unchanged. The demo does not estimate causal retention impact, production performance or ROI.

**Evidências rápidas:** [tabela da validação interna](#resultado-na-validação-interna) · [teste de API: entrada inválida retorna HTTP 422](tests/test_api.py#L137-L146) · [Playwright: descarta resposta atrasada após editar o perfil](scripts/browser_smoke.cjs#L62-L70).

[Metodologia e roteiro de 90 s](docs/V3_DECISAO.md) · [Comparação e validação V2 × V3](reports/V3_VALIDACAO.md) · [Auditoria independente](reports/AUDITORIA_V3.md) · [CSV de comparação](reports/decision/comparison.csv) · [Curvas por limiar](reports/decision/validation_curve.csv) · [Contrato da API](docs/API_REFERENCE.md)

[![Demonstração real em desktop, com lote e simulação 3:1](docs/images/v3-desktop.png)](docs/images/v3-desktop.png)

[Captura em viewport móvel de 390 px](docs/images/v3-mobile.png). As imagens são de uma execução real no Chrome, com perfis fictícios.

## Testar localmente

Em Python 3.12 ou 3.14, com o ambiente virtual ativado:

```console
python -m pip install -r requirements-runtime.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --no-access-log
```

Abra **http://127.0.0.1:8000/demo**. **http://127.0.0.1:8000/docs** mostra o contrato original. A demonstração não precisa do CSV para iniciar: lê o artefato V2 confiável já versionado e os indicadores agregados da V3. Não forneça dados pessoais.

```console
curl -fsS http://127.0.0.1:8000/health
curl -fsS http://127.0.0.1:8000/model-info
curl -fsS -H "Content-Type: application/json" --data-binary @examples/profile-a.json http://127.0.0.1:8000/predict
curl -fsS -H "Content-Type: application/json" --data-binary @examples/batch.json http://127.0.0.1:8000/predict/batch
curl -fsS http://127.0.0.1:8000/demo/metrics
```

No PowerShell, use `curl.exe` e, se necessário, passe os argumentos de arquivo como `'@examples/profile-a.json'`. `/demo/metrics` é diagnóstico local. As quatro rotas de negócio seguem o [contrato V2](docs/API_REFERENCE.md), com lote entre 1 e 100, HTTP 422 para dados inválidos e 503 quando falta o modelo. A classificação original continua vindo de `model.predict`. A decisão da interface usa `probabilidade_churn >= limiar` e pode divergir intencionalmente.

### Arquitetura

```text
HTML / CSS / JavaScript ── JSON → FastAPI → Pydantic → pipeline V2 (joblib)
        │                                    ↳ previsão e classe positiva Yes
        └── agregado de validação ← scripts offline ← desenvolvimento + validação interna
                    ↳ simulação do limiar / custo, sem um segundo modelo no navegador
```

A rotina experimental usa 5.634 linhas do treino original, subdivididas em **4.225 desenvolvimento** e **1.409 validação independente**, de forma estratificada (semente 42). As 1.409 linhas do teste histórico não selecionam nem avaliam os limiares da V3. Cada uma das cinco divisões do desenvolvimento ajusta a pipeline completa só nas linhas do próprio treino, incluindo imputação, escala e one-hot. A avaliação usa o mesmo algoritmo ajustado no desenvolvimento, não a mesma instância do modelo V2 servido pela API.

### Resultado na validação interna

Custo simulado = FP × 1 + FN × razão; custo por mil = custo × 1.000 / 1.409. Contatos = TP + FP; nenhum custo ou efeito de intervenção foi medido.

| FN:FP | Política | Limiar | Precisão | Recall | F1 | FP | FN | Contatos | Custo por mil |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1:1 | Referência | 0,50 | 65,79% | 53,48% | 59,00% | 104 | 174 | 304 | 197,30 |
| 1:1 | Por custo | 0,53 | 67,99% | 50,53% | 57,98% | 89 | 185 | 278 | 194,46 |
| 3:1 | Referência | 0,50 | 65,79% | 53,48% | 59,00% | 104 | 174 | 304 | 444,29 |
| 3:1 | Por custo | 0,24 | 50,00% | 81,28% | 61,91% | 304 | 70 | 608 | 364,80 |
| 5:1 | Referência | 0,50 | 65,79% | 53,48% | 59,00% | 104 | 174 | 304 | 691,27 |
| 5:1 | Por custo | 0,16 | 43,34% | 88,77% | 58,25% | 434 | 42 | 766 | 457,06 |

![Curvas de validação com limiares e métricas por cenário](reports/decision/validation_chart.svg)

O limiar maior vence empate de custo na grade 0,00–1,00 (passo 0,01), favorecendo menos contatos. A curva de validação descreve o comportamento observado, não serve para selecionar outro limiar e ainda declarar avaliação independente. Uma oferta também custa em um verdadeiro positivo; para medir efeito e benefício líquido, é preciso comparar grupos com e sem tratamento e observar custos efetivos.

Se o limite de atendimento for 304 clientes, o ponto de referência a 0,50 cabe nesse limite; 0,24 não. Para avaliar uma política nova com orçamento fixo (por exemplo, os maiores scores), defina-a no desenvolvimento e avalie-a em dados separados. Para saber se o contato evita cancelamentos, compare a intervenção com um grupo de controle.

### Reproduzir análise, testes e pacote de implantação

```console
python -m pip install -r requirements.txt
python scripts/download_data.py
python -m src.modeling.decision
python -m pytest -q
docker build -t churn-intelligence:v3 .
docker run --rm -p 127.0.0.1:8000:8000 churn-intelligence:v3
```

O Dockerfile não instala notebook nem copia o dataset. Configure o host autorizado antes de qualquer exposição pública; estes comandos vinculam a porta do **host** somente a loopback. A imagem habilita o modo de demonstração (45 requisições/minuto por processo, corpo máximo de 128 KiB e lote máximo de 100) e desativa o access log. Em execução direta, defina `CHURN_PUBLIC_DEMO=1` se for usar esse modo. Veja limites de implantação e monitoramento em [V3_DECISAO](docs/V3_DECISAO.md). Nenhum endereço hospedado foi publicado. A V3 tem **68 testes Python**; há também cenários no navegador e um smoke test real da imagem na [CI de referência da V3](https://github.com/LuanGabriel12/customer-churn-ml/actions/runs/49939706245). O smoke test do contêiner não equivale a hospedagem nem a teste de carga. A raiz redireciona para `/demo` (HTTP 307), sem mudar os quatro endpoints da API. A [Etapa 08](docs/ETAPA08_RENDER.md) documenta o teste local do modo público e a configuração [Render Free](render.yaml); nenhum serviço foi criado.

### Verificação separada da interface

O [smoke test Playwright](scripts/browser_smoke.cjs) não faz parte dos 68 testes do pytest. Com a demo local rodando como acima, instale Playwright e axe-core em uma pasta de ferramentas separada; aponte `NODE_PATH` para o `node_modules` dela e rode:

```console
# Bash; substitua /caminho/das/ferramentas e /caminho/do/chromium.
NODE_PATH=/caminho/das/ferramentas/node_modules CHURN_CHROME=/caminho/do/chromium CHURN_DEMO_URL=http://127.0.0.1:8000 CHURN_SCREENSHOTS="$(mktemp -d)" node scripts/browser_smoke.cjs
```

No navegador, o script simula respostas 429/503 para checar as mensagens da interface. Para verificar 413/429 reais no modo público em loopback, use `python scripts/check_public_local.py`.

### Demonstração com recrutador em 90 segundos

1. **0–20 s:** abra `/demo`, mantenha o perfil A e preveja. Mostre a probabilidade retornada pela API.
2. **20–45 s:** com 3:1, aplique o limiar recomendado. A probabilidade não muda; na validação, FN cai de 174 para 70 e contatos sobem de 304 para 608.
3. **45–65 s:** rode o lote e compare os três perfis. Explique por que uma intervenção pode custar mesmo em acertos.
4. **65–90 s:** abra os CSVs e os testes. Explique as três partições e que o teste histórico da V2 não foi usado na decisão da V3.

---

## Referência histórica da V2

O bloco a seguir, até “Fim da referência histórica da V2”, preserva o contexto anterior. As contagens e métricas deste bloco não são resultados da V3.

**V2 historical reference (EN).** Customer churn risk analysis on the public IBM Telco dataset. A scikit-learn pipeline and four FastAPI endpoints are backed by 60 documented pytest tests. On the historical test split, logistic regression reached 80.55% accuracy and 55.88% recall; these are not production results.

[API contract and local examples](docs/API_REFERENCE.md) · [Model comparison](reports/model_comparison.csv) · [Data setup](data/README.md)

Solução modular de **Machine Learning**, **Inteligência Comercial** e **API REST em FastAPI** para análise e priorização de risco de cancelamento de clientes (*customer churn*) usando o dataset público **IBM Telco Customer Churn**.


---

## 1. Problema Empresarial e Objetivo

Reter clientes em serviços recorrentes exige saber onde concentrar esforços limitados de atendimento. Este projeto busca responder, de forma auditável e reproduzível:

- Quais clientes apresentam **maior risco estimado** de cancelamento?
- Quais características contratuais, de serviços e de cobrança estão **associadas** ao churn?
- Como organizar clientes em uma **fila de priorização** ordenada por score de risco?
- Quais são as consequências práticas de **falsos positivos** e **falsos negativos**?
- O modelo supera uma **baseline simples** (`DummyClassifier`)?
- Como servir previsões individuais e em lote por meio de uma **API FastAPI** garantindo compatibilidade estrita com o treinamento?

**Objetivo da V2:** Evoluir meu estudo inicial em notebook e meu protótipo local de API para uma arquitetura única, limpa, sem *data leakage*, com auditoria reproduzível de dados, relatórios comerciais em Python/Pandas, 4 endpoints FastAPI validados por Pydantic e 60 testes automatizados em Pytest.

---

## 2. Principais Resultados Verificados

| Frente | Resultado Verificado |
| --- | --- |
| **Qualidade dos Dados** | `7.043` clientes × `21` colunas, `0` duplicatas, `0` `customerID` repetidos, SHA-256 verificado e `11` valores `" "` em `TotalCharges` (todos com `tenure = 0`) tratados dentro da `Pipeline`. |
| **Baseline vs. Modelo Final (Teste)** | `Logistic Regression` atinge **80,55%** Accuracy, **55,88%** Recall, **65,72%** Precision e **60,40%** F1-score — superando `DummyClassifier` (`73,46%` Acc / `0,00%` Recall / `0,00%` F1) e reproduzindo exatamente a baseline histórica V1. |
| **Associações Comerciais (Base Total)** | Taxa geral de churn de **26,54%** (`1.869 / 7.043`); maiores taxas associadas em `Month-to-month` (**42,71%**), `Fiber optic` (**41,89%**), `Electronic check` (**45,29%**), `0–12 meses` (**47,44%**) e no cruzamento `Month-to-month + Fiber optic` (**54,61%**). |
| **Fila de Priorização (Teste — 1.409 clientes)** | `318` clientes sinalizados (`previsao = Yes`), com receita mensal associada de **US$ 25.211,65/mês**. Na faixa operacional **Alto (`>= 0,60`)** (`209` clientes), a taxa histórica real de churn foi **71,77%**, frente a **11,90%** na faixa **Baixo (`< 0,35`)**. |
| **API e Testes Automatizados** | 4 endpoints (`GET /health`, `GET /model-info`, `POST /predict`, `POST /predict/batch`) com validação estrita nas 19 features, verificação de `modelo_sha256` e **60/60 testes passando** em Pytest. |

---

## 3. Arquitetura da Solução e Fluxo dos Dados

```mermaid
flowchart TD
    CSV[("data/WA_Fn-UseC_-Telco-Customer-Churn.csv\n7.043 clientes · 21 colunas")]
    CFG["src/config.py\nCaminhos · 19 Features · Categorias"]

    subgraph DADOS["1. Dados & Auditoria"]
        LOAD["src/data/loader.py\nLeitura · SHA-256 · Split 80/20"]
        VAL["src/data/validation.py\nRelatório de Qualidade"]
    end

    subgraph ML["2. Treinamento & Avaliação"]
        PREP["src/modeling/preprocessing.py\nFunctionTransformer + ColumnTransformer"]
        TRAIN["src/modeling/train.py + evaluate.py\nCV 5-fold (Treino) · 4 Modelos · Teste"]
        ART[("models/\nchurn_pipeline.joblib\nmodel_metadata.json")]
    end

    subgraph COM["3. Inteligência Comercial"]
        ANA["src/analytics/customer_analysis.py\nSegmentos & Tabelas"]
        RISK["src/analytics/risk_ranking.py\nFila de Risco (Teste)"]
    end

    subgraph API["4. Serviço FastAPI"]
        PRED["src/modeling/predict.py\nClasse Positiva Dinâmica"]
        APP["app/main.py + app/schemas.py\n/health · /model-info · /predict · /predict/batch"]
    end

    CFG -.-> LOAD
    CFG -.-> PREP
    CFG -.-> APP
    CSV --> LOAD --> VAL
    LOAD --> TRAIN
    PREP --> TRAIN --> ART
    LOAD --> ANA
    ART --> PRED
    LOAD --> RISK
    PRED --> RISK
    PRED --> APP
```

**Fluxo dos dados:**
1. **Auditoria (`src/data/validation.py`):** lê o CSV bruto intacto, valida SHA-256, tipos, duplicidades, `TotalCharges` inválidos, consistência de serviços e alinhamento com o schema Pydantic, exportando [`reports/data_quality_report.md`](reports/data_quality_report.md).
2. **Treinamento (`src/modeling/train.py`):** remove `customerID`, separa `80%` treino (`5.634`) / `20%` teste (`1.409`) com `random_state=42` e `stratify=y`, executa validação cruzada 5-fold **somente no treino** e salva `models/churn_pipeline.joblib` + `models/model_metadata.json` + [`reports/model_comparison.csv`](reports/model_comparison.csv).
3. **Inteligência Comercial e Fila de Risco (`src/analytics/`):** gera tabelas por segmento ([`reports/commercial_analysis_report.md`](reports/commercial_analysis_report.md)) e pontua os `1.409` clientes de teste fora da amostra de treino ([`reports/priority_risk_report.md`](reports/priority_risk_report.md)).
4. **Inferência via API (`app/main.py`):** valida JSON com Pydantic (`Literal` em todas as 15 categóricas, limites numéricos e limite máximo de `100` clientes em lote), reutiliza `src/modeling/predict.py` e identifica dinamicamente o índice de `"Yes"` em `modelo.classes_`.

---

## 4. Metodologia de Machine Learning e Comparação de Modelos

Preservo integralmente o desenho experimental da V1 (`test_size=0.20`, `random_state=42`, `stratify=y`) e adiciono a baseline `DummyClassifier(strategy="most_frequent")`. Todo o pré-processamento (`FunctionTransformer` para `TotalCharges`, `SimpleImputer(strategy="median")`, `StandardScaler` e `OneHotEncoder(handle_unknown="ignore")`) ocorre dentro da `Pipeline`, evitando *data leakage*.

> **Nota sobre o conjunto de teste histórico:** Como o split de teste (`random_state=42`) já havia sido analisado na V1, ele não é apresentado como uma avaliação inédita e **não** foi utilizado para escolher hiperparâmetros ou ajustar threshold na V2.

### 4.1 Comparação de Modelos (Validação Cruzada no Treino e Avaliação no Teste)

**Validação cruzada no treino**

| Modelo | CV Treino Acc | CV Val Acc | CV Val Recall | CV Val Precision | CV Val F1 |
| --- | ---: | ---: | ---: | ---: | ---: |
| **DummyClassifier (`most_frequent`)** | 73,46% | 73,46% | 0,00% | 0,00% | 0,00% |
| **Logistic Regression (Modelo Final)** | 80,56% | **80,42%** | **54,85%** | **65,77%** | **59,80%** |
| **Decision Tree (sem limite)** | 99,84% | 72,01% | 48,49% | 47,37% | 47,89% |
| **Decision Tree (`max_depth=4`)** | 79,80% | 78,72% | 47,76% | 64,23% | 54,20% |

**Conjunto de teste**

| Modelo | Teste Acc | Teste Recall | Teste Precision | Teste F1 |
| --- | ---: | ---: | ---: | ---: |
| **DummyClassifier (`most_frequent`)** | 73,46% | 0,00% | 0,00% | 0,00% |
| **Logistic Regression (Modelo Final)** | **80,55%** | **55,88%** | 65,72% | **60,40%** |
| **Decision Tree (sem limite)** | 72,75% | 50,53% | 48,71% | 49,61% |
| **Decision Tree (`max_depth=4`)** | 79,21% | 45,19% | **65,76%** | 53,57% |

- A árvore sem limite apresenta forte **overfitting** (`99,84%` no treino vs. `72,01%` na validação), ficando abaixo da própria baseline `DummyClassifier` em accuracy.
- A árvore com `max_depth=4` controla o overfitting, mas entrega Recall e F1 inferiores aos da `Logistic Regression`.
- A `Logistic Regression` é mantida como modelo final, reproduzindo exatamente os resultados históricos da V1.

### 4.2 Matriz de Confusão (`Logistic Regression` no Teste — 1.409 clientes)

|  | Previsto: `No` (não churn) | Previsto: `Yes` (churn) |
| --- | ---: | ---: |
| **Real: `No` (não churn)** | **TN = 926** | **FP = 109** |
| **Real: `Yes` (churn)** | **FN = 165** | **TP = 209** |

- **Falsos Positivos (`FP = 109`):** clientes sinalizados sem cancelamento real (risco de custo operacional e oferta desnecessária).
- **Falsos Negativos (`FN = 165`):** clientes que cancelaram e ficaram abaixo do corte padrão `0,50` — principal limitação do modelo atual.

---

## 5. Inteligência Comercial e Fila de Priorização

Os relatórios completos em [`reports/commercial_analysis_report.md`](reports/commercial_analysis_report.md) e [`reports/priority_risk_report.md`](reports/priority_risk_report.md) foram construídos com Python e Pandas.

### Principais Associações Observadas (Base Completa — 7.043 clientes)

| Dimensão | Maior Taxa Associada | Menor Taxa Associada |
| --- | --- | --- |
| **Tipo de Contrato** | `Month-to-month`: **42,71%** (`1.655 / 3.875`) | `Two year`: **2,83%** (`48 / 1.695`) |
| **Serviço de Internet** | `Fiber optic`: **41,89%** (`1.297 / 3.096`) | `No`: **7,40%** (`113 / 1.526`) |
| **Permanência (`tenure`)** | `0 a 12 meses`: **47,44%** (`1.037 / 2.186`) | `49 a 72 meses`: **9,51%** (`213 / 2.239`) |
| **Cobrança Mensal** | `US$ 70,01 a US$ 90,00`: **37,80%** (`697 / 1.844`) | `Até US$ 35,00`: **10,89%** (`189 / 1.735`) |
| **Pagamento** | `Electronic check`: **45,29%** (`1.071 / 2.365`) | `Credit card (automatic)`: **15,24%** (`232 / 1.522`) |
| **Contrato + Internet** | `Month-to-month + Fiber optic`: **54,61%** (`1.162 / 2.128`) | `Two year + No`: **0,78%** (`5 / 638`) |

### Faixas Operacionais na Fila de Risco (Conjunto de Teste — 1.409 clientes)

| Faixa Operacional | Critério (`probabilidade_churn`) | Clientes | Prob. Estimada Média | Taxa Real Histórica no Grupo | Receita Mensal Associada (US$) |
| --- | --- | ---: | ---: | ---: | ---: |
| **Alto** | `>= 0,60` | 209 (14,83%) | 69,40% | 71,77% | 17.051,85 |
| **Moderado** | `0,35` a `0,5999` | 276 (19,59%) | 47,72% | 41,30% | 20.537,75 |
| **Baixo** | `< 0,35` | 924 (65,58%) | 10,89% | 11,90% | 52.711,60 |


---

## 6. API FastAPI — Exemplos Reais e Documentação Interativa

Documentação completa dos contratos e erros em [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md).

### Exemplo Real · `POST /predict`

**Requisição:**

```json
{
  "tenure": 12,
  "MonthlyCharges": 70.5,
  "TotalCharges": 846.0,
  "gender": "Female",
  "SeniorCitizen": 0,
  "Partner": "No",
  "Dependents": "No",
  "PhoneService": "Yes",
  "MultipleLines": "No",
  "InternetService": "Fiber optic",
  "OnlineSecurity": "No",
  "OnlineBackup": "Yes",
  "DeviceProtection": "No",
  "TechSupport": "No",
  "StreamingTV": "No",
  "StreamingMovies": "No",
  "Contract": "Month-to-month",
  "PaperlessBilling": "Yes",
  "PaymentMethod": "Electronic check"
}
```

**Resposta real (`200 OK`):**

```json
{
  "previsao": "Yes",
  "probabilidade_churn": 0.5945508161523542,
  "probabilidade_nao_churn": 0.40544918384764583
}
```

### Exemplo Real · `POST /predict/batch` (2 clientes)

**Resposta real (`200 OK`):**

```json
{
  "total_clientes": 2,
  "previsoes": [
    {
      "previsao": "Yes",
      "probabilidade_churn": 0.5945508161523542,
      "probabilidade_nao_churn": 0.40544918384764583
    },
    {
      "previsao": "No",
      "probabilidade_churn": 0.0029748883561160184,
      "probabilidade_nao_churn": 0.997025111643884
    }
  ]
}
```

A API inclui documentação interativa local em `/docs`.

---

## 7. Como Instalar, Treinar, Executar e Testar

Recomenda-se **Python 3.12**.

```powershell
# 1. Criar e ativar o ambiente virtual (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instalar dependências exatas
python -m pip install -r requirements.txt

# 3. Baixar o dataset e executar auditoria de qualidade
python scripts/download_data.py
python -m src.data.validation

# 4. Treinar os modelos, validar e gerar artefatos em models/ e reports/
python -m src.modeling.train

# 5. Gerar relatórios comerciais e fila de priorização de risco
python -m src.analytics.customer_analysis
python -m src.analytics.risk_ranking

# 6. Rodar a suíte (a revisão V2 documentava 60 testes)
python -m pytest -v

# 7. Subir a API local e abrir a documentação interativa
python -m uvicorn app.main:app --reload
# Acesse no navegador: http://127.0.0.1:8000/docs
```

*(No Linux/macOS, ative o ambiente com `source .venv/bin/activate`.)*

> **Segurança e integridade de artefatos:** Arquivos `.joblib` utilizam serialização `pickle` do Python internamente e podem executar código arbitrário se forem adulterados. Carregue exclusivamente o artefato gerado por `python -m src.modeling.train` ou proveniente de fonte explicitamente confiável. A API confere a correspondência com os metadados **após** desserializar o modelo. Esse SHA-256 não autentica o arquivo nem torna um artefato desconhecido seguro. As respostas HTTP de erro não expõem caminhos locais.

> **Dataset:** amostra atribuída à IBM. O CSV não integra a árvore atual; instruções de obtenção, verificação e condições estão em [`data/README.md`](data/README.md).

---

## 8. Estrutura do Repositório

```text
customer-churn-ml/
├── app/
│   ├── __init__.py
│   ├── main.py                      # FastAPI: /health, /model-info, /predict, /predict/batch
│   └── schemas.py                   # Contratos Pydantic (15 Literal + limites numéricos e de lote)
├── src/
│   ├── config.py                    # Fonte única de caminhos, features, categorias e parâmetros
│   ├── data/
│   │   ├── loader.py                # Carregamento validado, SHA-256 e split estratificado
│   │   └── validation.py            # Auditoria reproduzível e relatório de qualidade
│   ├── modeling/
│   │   ├── preprocessing.py         # FunctionTransformer + ColumnTransformer + Pipeline
│   │   ├── evaluate.py              # CV no treino, métricas no teste e exportação
│   │   ├── train.py                 # Treinamento dos 4 modelos e salvamento do artefato final
│   │   └── predict.py               # Carregamento seguro e inferência com classe positiva dinâmica
│   └── analytics/
│       ├── customer_analysis.py     # Análises comerciais por segmento
│       └── risk_ranking.py          # Fila de priorização no conjunto de teste
├── data/                            # instruções para obtenção local do CSV e atribuição IBM
├── models/                          # churn_pipeline.joblib + model_metadata.json
├── notebooks/                       # customer_churn_analysis.ipynb (V1 preservado integralmente)
├── reports/                         # Relatórios agregados Markdown/CSV/JSON
├── tests/                           # 60 testes em Pytest (dados, ML, analytics, schemas e API)
├── docs/                            # Arquitetura, dicionário, metodologia e API
├── scripts/download_data.py          # Download e verificação do dataset
├── README.md
├── requirements.txt
├── .gitattributes                   # Preservação canônica de fim de linha LF do dataset e textos
└── .gitignore
```

---

## 9. Documentação e Material de Aprendizagem

- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Arquitetura ponta a ponta e decisões de engenharia
- [`docs/DATA_DICTIONARY.md`](docs/DATA_DICTIONARY.md) — Dicionário completo das 21 colunas e auditoria de qualidade
- [`docs/METHODOLOGY.md`](docs/METHODOLOGY.md) — Metodologia de ML, anti-leakage e interpretação das métricas
- [`docs/API_REFERENCE.md`](docs/API_REFERENCE.md) — Referência completa dos endpoints, schemas e códigos HTTP

---

## 10. Limitações

- **Recall limitado (`55,88%`):** `165` clientes que cancelaram no conjunto de teste não foram classificados como `"Yes"` no threshold padrão `0,50`.
- **Avaliação em split histórico único:** o conjunto de teste já era conhecido na V1; estudos futuros exigem validação temporal ou dados inéditos.
- **Infraestrutura:** sem banco de dados, autenticação ou monitoramento de drift.

---

**Fim da referência histórica da V2.**

## Autor

**Luan Gabriel** · Estudante de Inteligência Artificial e Machine Learning na UNIASSELVI · [GitHub](https://github.com/LuanGabriel12)

## Licença do código

O código-fonte original de titularidade de Luan Gabriel é disponibilizado sob a [licença MIT](LICENSE). A MIT não abrange o dataset, o modelo treinado ou outros materiais de terceiros. O CSV bruto não está na árvore atual, mas continua em commits históricos; consulte o [escopo da licença](LICENSE-SCOPE.md) e as [notas sobre os dados](data/README.md).
