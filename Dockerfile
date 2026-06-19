FROM python:3.12-slim

WORKDIR /app

ENV STABLEROUTE_MODE=demo
ENV PYTHONUNBUFFERED=1

COPY pyproject.toml README.md ./
COPY src ./src
COPY dashboard ./dashboard
COPY scripts ./scripts
COPY config ./config
COPY docs ./docs
COPY data/sample ./data/sample

RUN pip install --no-cache-dir -e .

EXPOSE 8501
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health')"

CMD ["streamlit", "run", "dashboard/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
