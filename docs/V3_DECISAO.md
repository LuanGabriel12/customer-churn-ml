# V3: do score à decisão

## Experimento e separação

1. Obtenha o CSV conforme [dados](../data/README.md). A execução verifica SHA-256, ignora customerID e preserva o split estratificado histórico 80/20 da V2 (semente 42).
2. Separe os 5.634 registros de treino original: 4.225 para desenvolvimento e 1.409 para validação interna, estratificados com semente 42. Desconsidere o teste histórico de 1.409 nesta análise. O teste histórico é usado apenas para reproduzir a V2 e não é inédito.
3. Faça cinco divisões estratificadas, com embaralhamento e semente 42, apenas no desenvolvimento. Ajuste uma nova pipeline inteira em cada fold (conversão, imputação, escala, codificação e regressão logística). Assim, a probabilidade OOF de cada linha vem de um modelo sem aquela linha no ajuste. A coluna candidata a churn é a posição de `Yes` em `classes_`, não uma posição fixa.
4. A partir desses scores OOF, avalie limiares de 0,00 a 1,00 em passos de 0,01 para custos FN de 1, 3 e 5, sempre com FP = 1. Minimize FP × FP_custo + FN × FN_custo. Em empate, prefira o maior limiar; a regra usa `score >= limiar`. Não selecione limiares a partir da validação.
5. Ajuste uma nova pipeline da mesma família aos 4.225 exemplos de desenvolvimento e faça uma única passagem na validação interna. Aplique os três limiares selecionados e a referência 0,50 às mesmas probabilidades independentes.

```console
python -m src.modeling.decision
```

Para comparar versões sem sobrescrever resultados, use `--output caminho/para/saida`. Os arquivos são [comparison.csv](../reports/decision/comparison.csv), [validation_curve.csv](../reports/decision/validation_curve.csv), [validation.json](../reports/decision/validation.json) e [validation_chart.svg](../reports/decision/validation_chart.svg). O CSV de comparação identifica explicitamente seleção OOF e avaliação interna. A curva de avaliação tem 101 pontos por cenário, apenas agregados. Não há dataset ou previsões por cliente na V3.

Esta validação independe da seleção nesta execução; não é validação prospectiva. O dataset é educacional, já conhecido e não representa clientes futuros. Usar o gráfico para selecionar um novo limiar exigiria nova avaliação independente. Não foi feito ajuste de calibração ou análise de incerteza. Para implantação real, reavalie calibração, capacidade de contato e custo com dados representativos e avalie impactos por subgrupo, inclusive para variáveis demográficas, antes de uso operacional.

## Como defender em entrevista

**Escolha de limiar.** “Separei o problema em estimar risco e decidir quem contatar. Quando perder um cancelamento custa três vezes mais do que um contato desnecessário, 0,24 foi o ponto de menor custo em OOF. Na validação, reduziu os falsos negativos de 174 para 70, mas dobrou os contatos de 304 para 608. Uma equipe com capacidade menor pode preferir outra política, que também deve ser reavaliada.”

**Vazamento.** “Não ajustei nem a imputação ou a escala no conjunto de validação. Cada fold se ajustou no próprio treino. Escolhi os limiares apenas no desenvolvimento e apliquei na validação reservada. O teste histórico apareceu só na referência V2. O score exibido no site usa o artefato original, ajustado em todo o treino original; as métricas ao lado vêm da pipeline ajustada só no desenvolvimento.”

**Prever versus evitar.** “Churn alto não significa que um contato evite churn. Ligar ou dar desconto tem custo inclusive para um verdadeiro positivo, e o cliente pode sair de qualquer jeito. Eu mediria custo por tratamento, retenção incremental e efeitos indesejados com grupos de comparação, antes de falar em receita recuperada.”

## Implantação e observabilidade

- Rode localmente no loopback; dentro do contêiner o Uvicorn escuta a interface interna e a porta do host deve ser vinculada explicitamente a 127.0.0.1. Não há provisionamento automático nem publicação nesta branch.
- No modo `CHURN_PUBLIC_DEMO=1`, existe um limite compartilhado de 45 previsões/min por processo (individual e lote somadas), 128 KiB de corpo e lote de 1–100 nas rotas da API. O painel só envia seus três perfis. `/demo/metrics` fica oculto no modo público. Escalar para mais processos multiplica a cota; adicione no destino autorizado um limite global do proxy, limitação por cliente, timeout, TLS, controle de concorrência e observabilidade própria. Este controle em memória não substitui o controle de borda.
- Por caminho de rota pré-definido, o diagnóstico local expõe quantidade, erros HTTP ≥400, latência média e máxima em ms. Não registra payloads, classes individuais, IPs ou identificadores. O servidor é iniciado com `--no-access-log`. Não use o endpoint como métrica persistente ou como monitoramento distribuído.
- Drift exigiria distribuição de tráfego representativo coletada com base e retenção adequadas; desempenho exigiria desfechos de churn observados. O diagnóstico de rotas não mede qualidade do modelo, drift ou efeitos de intervenção.
- O Dockerfile evita notebook, dados brutos e segredos na imagem. Use somente o joblib confiável do projeto: pickle/joblib pode executar código e a comparação de hash posterior à desserialização não torna um artefato desconhecido seguro. As dependências diretas são fixadas; Python base e dependências transitivas não estão pinados por digest/hash para reprodução bit a bit.
