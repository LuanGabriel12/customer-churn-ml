from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.demo import MAX_BODY, RouteTelemetry
from app.main import app
from src.modeling.decision import (
    choose_threshold, costs, decision, metrics, oof_probability, positive_probability, split_datasets,
)


def test_cost_and_equality():
    assert costs(2, 3, 5) == 17
    assert decision([.499, .5, .501], .5).tolist() == [False, True, True]
    row = metrics(["Yes", "No", "Yes", "No"], [.5, .51, .49, .48], .5, 3)
    assert (row["tp"], row["fp"], row["fn"], row["tn"], row["flagged"]) == (1, 1, 1, 1, 2)
    assert (row["precision"], row["recall"], row["f1"], row["cost_per_1000"]) == (.5,.5,.5,1000.)


def test_cost_tie_favors_highest_threshold():
    assert choose_threshold(["Yes", "No"], [.8, .2], 1, [.3,.5,.7]) == .7
    assert choose_threshold(["Yes", "No", "Yes"], [.3,.4,.5], 5, [.3,.5]) == .3


def test_positive_class_index_not_fixed():
    model = SimpleNamespace(classes_=["Yes","No"], predict_proba=lambda _: np.array([[.8,.2]]))
    assert positive_probability(model, None)[0] == .8
    model.classes_ = ["No", "Yes"]
    assert positive_probability(model, None)[0] == .2


def test_oof_indices_and_partition_isolation():
    X = pd.DataFrame({"example": range(400)})
    y = pd.Series(["Yes","No"]*200)
    dev, holdout, historical, y_dev, y_holdout, y_historical = split_datasets(X,y)
    assert set(dev.index).isdisjoint(holdout.index)
    assert set(historical.index).isdisjoint(dev.index) and set(historical.index).isdisjoint(holdout.index)
    assert len(dev)+len(holdout)+len(historical) == len(X)
    predicted = []

    class MockModel:
        classes_ = ["No","Yes"]

        def fit(self, X, y):
            assert X.index.equals(y.index)
            assert set(X.index) < set(dev.index)
            self.rows = set(X.index)

        def predict_proba(self, X):
            assert self.rows.isdisjoint(X.index)
            assert set(X.index).isdisjoint(holdout.index)
            assert set(X.index).isdisjoint(historical.index)
            predicted.extend(X.index)
            return np.tile([.7,.3],(len(X),1))

    out = oof_probability(dev,y_dev,factory=MockModel)
    assert np.all(out == .3)
    assert sorted(predicted) == sorted(dev.index)


def test_same_api_paths_and_response_contract(client, dados_cliente, dados_cliente_baixo_risco):
    assert set(app.openapi()["paths"]) == {"/health","/model-info","/predict","/predict/batch"}
    assert client.get("/health").status_code == 200
    assert client.get("/model-info").json()["classe_positiva"] == "Yes"
    examples = [dados_cliente, dados_cliente_baixo_risco]
    batch = client.post("/predict/batch", json={"clientes":examples}).json()
    assert set(batch) == {"total_clientes","previsoes"}
    assert batch["total_clientes"] == 2
    for actual, sample in zip(batch["previsoes"], examples, strict=True):
        one = client.post("/predict", json=sample).json()
        assert set(one) == {"previsao","probabilidade_churn","probabilidade_nao_churn"}
        assert actual["previsao"] == one["previsao"]
        for key in ("probabilidade_churn","probabilidade_nao_churn"):
            assert actual[key] == pytest.approx(one[key])
    assert client.post("/predict/batch",json={"clientes":[]}).status_code == 422
    assert client.post("/predict/batch",json={"clientes":[dados_cliente]*101}).status_code == 422


def test_demo_assets_and_aggregate_telemetry(client):
    result = client.get("/demo")
    assert result.status_code == 200 and "pt-BR" in result.text
    assert "default-src 'self'" in result.headers["content-security-policy"]
    assert client.get("/demo/assets/demo.js").status_code == 200
    assert client.get("/demo/assets/private.txt").status_code == 404
    report = client.get("/demo/validation.json").json()
    n = report["validation_n"]
    assert n == 1409 and report["historical_excluded_n"] == 1409
    assert all(len(rows) == 101 and all(row["n"]==n for row in rows)
               for rows in report["curves"].values())
    assert client.post("/predict", json={"example":"never record this"}).status_code == 422
    stats = client.get("/demo/metrics")
    data = stats.json()["routes"]["/predict"]
    assert set(data) == {"requests","errors","mean_ms","max_ms"}
    assert data["errors"] >= 1 and data["max_ms"] >= data["mean_ms"] >= 0
    assert "never record" not in stats.text


def test_public_guard_rate_body_and_time_window():
    mini = FastAPI()

    @mini.post("/predict")
    async def gated():
        return {"ok":True}

    now = [0.]
    limited = TestClient(RouteTelemetry(mini, public=True, rate=2, clock=lambda: now[0]))
    assert limited.post("/predict",content=b"x"*(MAX_BODY+1)).status_code == 413
    assert limited.post("/predict",content=b"[]").status_code == 200
    response = limited.post("/predict",content=b"[]")
    assert response.status_code == 429 and response.headers["retry-after"] == "60"
    now[0] += 61
    assert limited.post("/predict",content=b"[]").status_code == 200
