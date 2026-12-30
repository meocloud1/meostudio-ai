FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
WORKDIR /studio
COPY requirements.txt .
RUN --mount=type=secret,id=pip_ca export PIP_CERT=${PIP_CERT:-/etc/ssl/certs/ca-certificates.crt} && if [ -f /run/secrets/pip_ca ]; then export PIP_CERT=/run/secrets/pip_ca; fi && pip install --no-cache-dir -r requirements.txt && useradd --create-home studio && mkdir /data && chown studio /data
COPY --chmod=644 app.py agents.py media.py team.py ./
COPY --chmod=755 web ./web
ENV MEO_DB=/data/team.db PYTHONDONTWRITEBYTECODE=1
USER studio
EXPOSE 8787
HEALTHCHECK --interval=20s --timeout=5s --start-period=8s CMD python -c "import socket; socket.create_connection(('127.0.0.1',8787),3).close()"
CMD ["python","-m","uvicorn","app:app","--host","0.0.0.0","--port","8787","--no-proxy-headers"]
