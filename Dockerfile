FROM python:3.12-slim
WORKDIR /opt/labs
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 LABS_STATE=/state
RUN pip install --no-cache-dir Flask==3.1.2 gunicorn==23.0.0 && mkdir /state && chown 10001:10001 /state
COPY domains/ domains/
COPY apps/labs/ apps/labs/
USER 10001:10001
WORKDIR /opt/labs/apps/labs
CMD ["sh","-ec","python indexer.py && exec gunicorn --bind 0.0.0.0:8080 --workers 2 --threads 4 --timeout 120 server:app"]
