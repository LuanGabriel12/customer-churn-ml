# Referência V2 antes de editar

- Commit: `c263f324bfed1ffd752c15bab4ffa7e5e4ae677a`; checkout e worktree limpos (CSV local ignorado).
- Windows, Python 3.14.10; pandas 3.0.3, scikit-learn 1.9.0, joblib 1.6.0, FastAPI 0.165.0, Pydantic 2.14.4, pytest 9.2.0.
- CSV IBM local: SHA-256 `a0ea74c48c1063be89a73ce3fb868593604c0129f2bf581934f04983d728b3b5`.
- `python -m pytest -q`: **60 passed, 2 warnings in 5.56s** (depreciações de telemetria FastAPI e TestClient).
- `python -c "from src.modeling.train import treinar_e_avaliar_modelos; print(treinar_e_avaliar_modelos(salvar_artefatos=False)['metadados']['metricas_teste_historico'])"`: accuracy **0.8055358410**, recall **0.5588235294**, precision **0.6572327044**, F1 **0.6040462428**; TN 926, FP 109, FN 165, TP 209. Reproduz os números arredondados documentados. Execução não sobrescreveu o artefato. Esse teste histórico não é inédito.
- Quatro rotas de negócio da API: GET /health, GET /model-info, POST /predict, POST /predict/batch. A classe positiva é `Yes`, localizada pelo valor em `classes_`. Conversão de TotalCharges, imputação mediana, padronização e one-hot ficam na pipeline ajustada no treino, que também é clonada em validação cruzada. Este artefato é mantido na V3.
