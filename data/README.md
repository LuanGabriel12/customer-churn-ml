# Dataset IBM Telco Customer Churn

Fonte: [IBM Telco Customer Churn](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/data/Telco-Customer-Churn.csv).

SHA-256 da fonte: `16320c9c1ec72448db59aa0a26a0b95401046bef5d02fd3aeb906448e3055e91`

SHA-256 do CSV canônico: `a0ea74c48c1063be89a73ce3fb868593604c0129f2bf581934f04983d728b3b5`

Na raiz do projeto, execute:

```bash
python scripts/download_data.py
```

## Licença e distribuição

A IBM publica uma [licença Apache-2.0 na raiz do repositório de origem](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/LICENSE) e descreve a licença do padrão de código em seu [README](https://github.com/IBM/telco-customer-churn-on-icp4d/blob/master/README.md). A [questão sobre a licença dos dados](https://github.com/IBM/telco-customer-churn-on-icp4d/issues/22) permanece sem resposta. Essas informações não esclarecem definitivamente os direitos de redistribuição do CSV; confirme as condições aplicáveis com o titular antes de redistribuí-lo.

O CSV não está incluído na árvore atual. Uma alternativa é distribuir apenas um arquivo ZIP gerado a partir da árvore atual, sem o histórico Git e sem adicionar o CSV do dataset, e manter as instruções para que cada pessoa obtenha os dados diretamente da IBM após verificar os termos aplicáveis. O script acima verifica o SHA-256 da fonte antes de gerar a cópia local normalizada. Essa alternativa não altera o histórico: uma cópia do CSV continua presente em commits antigos, que podem ser obtidos por um clone completo.

O snapshot atual contém CSVs de relatórios agregados em `reports/`; verifique separadamente as condições para compartilhar esses derivados. Um exemplo para gerar o ZIP é `git archive --format=zip --output ../customer-churn-snapshot.zip HEAD`.
