FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 CHURN_PUBLIC_DEMO=1
WORKDIR /srv/churn
COPY requirements-runtime.txt security-constraints.txt ./
RUN python -m pip install --no-cache-dir -r requirements-runtime.txt \
    && useradd --uid 10001 --no-create-home demo
COPY app app
COPY src src
COPY models/churn_pipeline.joblib models/model_metadata.json models/
COPY reports/decision/validation.json reports/decision/validation_chart.svg reports/decision/
USER demo
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=4s --start-period=20s \
    CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health', timeout=3)"
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1", "--no-access-log"]
