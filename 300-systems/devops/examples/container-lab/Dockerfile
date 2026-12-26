# syntax=docker/dockerfile:1
ARG BASE
FROM ${BASE} AS checked
WORKDIR /src
COPY . .
RUN python -m py_compile app.py
RUN --mount=type=secret,id=fixture_key,required=true test -s /run/secrets/fixture_key

FROM ${BASE} AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
RUN mkdir /data && chown 65532:65532 /data
COPY --from=checked --chown=65532:65532 /src/app.py /app/app.py
USER 65532:65532
EXPOSE 8000
HEALTHCHECK --interval=1s --timeout=2s --start-period=2s --retries=2 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=1).close()"]
CMD ["python", "/app/app.py"]
