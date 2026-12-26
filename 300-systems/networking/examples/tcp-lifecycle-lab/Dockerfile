ARG BASE
FROM ${BASE}
RUN apt-get update && apt-get install -y --no-install-recommends iproute2 && rm -rf /var/lib/apt/lists/*
CMD ["python", "/lesson/linux_tcp_contract.py"]
