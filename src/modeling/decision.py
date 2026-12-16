"""Decision simulation; never changes the prediction API or its artifact."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

from src.config import (
    ARQUIVO_DADOS_BRUTOS, CLASSE_POSITIVA, MAX_ITER_LOGISTICA, RAIZ_PROJETO,
    SHA256_DATASET_ESPERADO,
)
from src.data.loader import (
    calcular_sha256_arquivo, carregar_dataset, dividir_treino_e_teste, separar_features_e_alvo,
)
from src.modeling.predict import obter_indices_classes
from src.modeling.preprocessing import criar_pipeline_modelo

SEED = 42
GRID = tuple(i / 100 for i in range(101))
RATIOS = (1, 3, 5)
OUTPUT = RAIZ_PROJETO / "reports" / "decision"


def costs(fp, fn, fn_cost, fp_cost=1):
    return fp * fp_cost + fn * fn_cost


def decision(probability, threshold):
    return np.asarray(probability) >= threshold


def metrics(y, probability, threshold, fn_cost):
    actual = np.asarray(y) == CLASSE_POSITIVA
    flagged = decision(probability, threshold)
    if actual.shape != flagged.shape or not len(actual):
        raise ValueError("Resultados e probabilidades devem corresponder.")
    tp = int(np.sum(flagged & actual))
    fp = int(np.sum(flagged & ~actual))
    fn = int(np.sum(~flagged & actual))
    tn = int(np.sum(~flagged & ~actual))
    n = len(actual)
    cost = costs(fp, fn, fn_cost)
    return dict(threshold=threshold, n=n, precision=tp / (tp + fp) if tp + fp else 0.,
                recall=tp / (tp + fn) if tp + fn else 0.,
                f1=2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.,
                tp=tp, tn=tn, fp=fp, fn=fn, flagged=tp + fp, cost=cost,
                cost_per_1000=1000 * cost / n)


def choose_threshold(y, probability, fn_cost, grid=GRID):
    """Use development OOF only; equal costs favor the highest threshold."""
    return min((metrics(y, probability, t, fn_cost) for t in grid),
               key=lambda row: (row["cost"], -row["threshold"]))["threshold"]


def split_datasets(X, y):
    train, historical, y_train, y_historical = dividir_treino_e_teste(X, y)
    dev, validation, y_dev, y_validation = dividir_treino_e_teste(
        train, y_train, test_size=.25, random_state=SEED,
    )
    return dev, validation, historical, y_dev, y_validation, y_historical


def pipeline():
    return criar_pipeline_modelo(LogisticRegression(max_iter=MAX_ITER_LOGISTICA))


def positive_probability(model, X):
    index, _ = obter_indices_classes(model)
    return model.predict_proba(X)[:, index]


def oof_probability(X, y, factory=pipeline):
    predictions = np.full(len(X), np.nan)
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    for fitting, held_out in cv.split(X, y):
        if np.isfinite(predictions[held_out]).any():
            raise RuntimeError("Linha OOF já prevista.")
        model = factory()
        model.fit(X.iloc[fitting], y.iloc[fitting])
        predictions[held_out] = positive_probability(model, X.iloc[held_out])
    if not np.isfinite(predictions).all():
        raise RuntimeError("Predições OOF incompletas.")
    return predictions


def write_csv(path, records):
    with path.open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def chart(path, curves, choices):
    labels = [("precision", "Precisão", "#136a50"), ("recall", "Recall", "#165799"),
              ("f1", "F1", "#7139a3"), ("fp", "FP", "#b34a10"),
              ("fn", "FN", "#ad263e"), ("flagged", "Contatos", "#384b67"),
              ("cost_per_1000", "Custo por mil", "#835620")]
    plots = []
    for i, ratio in enumerate(RATIOS):
        rows = curves[str(ratio)]
        for j, (key, label, color) in enumerate(labels):
            x = 22 + (j % 4) * 234
            y = 72 + (i * 2 + j // 4) * 135
            raw_max = max(r[key] for r in rows)
            scale = 1 if j < 3 else max(1, int(np.ceil(raw_max)))
            xy = " ".join(f'{x+30+176*r["threshold"]:.2f},{y+105-76*r[key]/scale:.2f}' for r in rows)
            a = x+30+176*choices[str(ratio)]
            b = x+118
            plots.append(f'<g><rect x="{x}" y="{y}" width="217" height="126" rx="5" fill="#f3f6f9"/>'
                         f'<text x="{x+7}" y="{y+17}" font-size="13">{ratio}:1 · {label}</text>'
                         f'<path d="M{x+30} {y+29} V{y+105} H{x+206}" stroke="#748495" fill="none"/>'
                         f'<path d="M{a} {y+29} V{y+105}" stroke="#4c5870"/>'
                         f'<path d="M{b} {y+29} V{y+105}" stroke="#8f9baa" stroke-dasharray="4 3"/>'
                         f'<text x="{x+5}" y="{y+39}" font-size="9">{scale}</text>'
                         f'<text x="{x+17}" y="{y+106}" font-size="9">0</text>'
                         f'<text x="{x+30}" y="{y+118}" font-size="9">0,00</text>'
                         f'<text x="{x+183}" y="{y+118}" font-size="9">1,00</text>'
                         f'<polyline points="{xy}" fill="none" stroke="{color}" stroke-width="2"/></g>')
    page = ('<svg xmlns="http://www.w3.org/2000/svg" width="960" height="890" viewBox="0 0 960 890"'
            ' role="img" aria-labelledby="title"><title id="title">Métricas por limiar na validação interna</title>'
            '<rect width="960" height="890" fill="white"/><g font-family="system-ui, sans-serif" fill="#142943">'
            '<text x="22" y="28" font-size="20" font-weight="bold">Validação interna: curvas por limiar (eixo horizontal)</text>'
            '<text x="22" y="51" font-size="12">Linha contínua: limiar escolhido no desenvolvimento. Tracejada: limiar 0,50. Escalas variam por métrica.</text>'
            + "".join(plots) + '</g></svg>\n')
    path.write_text(page, encoding="utf-8")


def run(data=ARQUIVO_DADOS_BRUTOS, output=OUTPUT):
    if calcular_sha256_arquivo(data) != SHA256_DATASET_ESPERADO:
        raise ValueError("Use os bytes canônicos do dataset (SHA-256 divergente).")
    X, y = separar_features_e_alvo(carregar_dataset(data))
    dev, validation, historical, y_dev, y_validation, _ = split_datasets(X, y)
    p_dev = oof_probability(dev, y_dev)
    choices = {str(r): choose_threshold(y_dev, p_dev, r) for r in RATIOS}
    independent_model = pipeline().fit(dev, y_dev)
    p_validation = positive_probability(independent_model, validation)
    curves = {str(r): [metrics(y_validation, p_validation, t, r) for t in GRID] for r in RATIOS}
    output.mkdir(parents=True, exist_ok=True)
    comparisons = [
        dict(partition=label, ratio=ratio, policy=policy, **metrics(labels, pp, threshold, ratio))
        for label, labels, pp in (("development_oof_selection", y_dev, p_dev),
                                  ("internal_validation_evaluation", y_validation, p_validation))
        for ratio in RATIOS
        for policy, threshold in (("baseline", .50), ("cost_selected", choices[str(ratio)]))
    ]
    curve_rows = [dict(ratio=ratio, **row) for ratio, rows in curves.items() for row in rows]
    write_csv(output / "comparison.csv", comparisons)
    write_csv(output / "validation_curve.csv", curve_rows)
    payload = dict(seed=SEED, folds=5, development_n=len(dev), validation_n=len(validation),
                   historical_excluded_n=len(historical), selected_thresholds=choices, curves=curves)
    (output / "validation.json").write_text(json.dumps(payload, separators=(",", ":")) + "\n",
                                            encoding="utf-8")
    chart(output / "validation_chart.svg", curves, choices)
    print(f"Development OOF: {len(dev)}; internal validation: {len(validation)}; "
          f"historical excluded: {len(historical)}; thresholds: {choices}")
    return comparisons


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ARQUIVO_DADOS_BRUTOS)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    run(args.data, args.output)
