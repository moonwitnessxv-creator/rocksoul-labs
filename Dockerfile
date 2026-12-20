FROM node:22-slim AS analyzer
WORKDIR /work
COPY domains/rocksoul-correlation/ domains/rocksoul-correlation/
COPY domains/rocksoul-jizz/ domains/rocksoul-jizz/
COPY apps/labs/analysis.mjs apps/labs/
RUN node apps/labs/analysis.mjs

FROM python:3.12-slim
WORKDIR /opt/labs
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 LABS_STATE=/state
RUN pip install --no-cache-dir Flask==3.1.2 gunicorn==23.0.0 && mkdir /state && chown 10001:10001 /state
COPY domains/ domains/
COPY packages/rocksoul-assets/moonwitness/brand/logo-mark.svg packages/rocksoul-assets/moonwitness/brand/
COPY apps/labs/ apps/labs/
COPY --from=analyzer /work/apps/labs/analysis.json apps/labs/analysis.json
USER 10001:10001
WORKDIR /opt/labs/apps/labs
CMD ["sh","-ec","python indexer.py && exec gunicorn --bind 0.0.0.0:8080 --workers 2 --threads 4 --timeout 120 server:app"]
