FROM node:24-bookworm-slim AS pdf
WORKDIR /source/demo
COPY demo/package*.json ./
RUN npm ci --omit=optional --ignore-scripts

FROM python:3.12-slim-bookworm AS builder
WORKDIR /src
COPY package_api.py package_api.py
COPY hosted/main.py hosted/main.py
COPY hosted/vercel.json hosted/vercel.json
COPY hosted/requirements.txt hosted/requirements.txt
COPY hosted/web/index.html hosted/web/index.html
COPY hosted/web/app.mjs hosted/web/app.mjs
COPY hosted/web/style.css hosted/web/style.css
RUN pip wheel --no-cache-dir --wheel-dir /wheels -r hosted/requirements.txt uvicorn
COPY hosted/prepare.py hosted/prepare.py
COPY --from=pdf /source/demo/node_modules/pdfjs-dist/ demo/node_modules/pdfjs-dist/
RUN python hosted/prepare.py
RUN python package_api.py /release

FROM python:3.11-slim AS private-deps
WORKDIR /opt
COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

FROM python:3.11-slim AS cli
COPY --from=private-deps /install /usr/local
RUN useradd -m -u 10001 localuser && mkdir -p /work/vectorstore /work/chroma_persistent_storage && chown -R localuser /work
WORKDIR /work
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY app.py cli.py rag_agent_orchestrator.py ./
COPY core/ core/
USER localuser
CMD ["python", "app.py"]

FROM python:3.12-slim-bookworm AS api
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN --mount=type=bind,from=builder,source=/wheels,target=/wheels pip install --no-cache-dir --no-index /wheels/*.whl
COPY --from=builder /release/ ./

USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=4s --retries=15 CMD ["python","-c","from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/api/health',timeout=3).read()"]
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
