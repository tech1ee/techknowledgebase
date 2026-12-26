ARG BASE=python:3.14-slim
FROM ${BASE}
RUN apt-get update && apt-get install -y --no-install-recommends iproute2 nftables && rm -rf /var/lib/apt/lists/*
CMD ["python", "/lesson/linux_os_contract.py"]
