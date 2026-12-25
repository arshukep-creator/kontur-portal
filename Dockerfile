FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# The server uses only the Python standard library. The portal's source files
# stay read-only in the image; SQLite and the local mail spool live in /data.
RUN groupadd --system --gid 10001 portal \
    && useradd --uid 10001 --gid portal --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin portal \
    && mkdir -p /data \
    && chown portal:portal /data

COPY --chmod=0444 server.py /app/server.py
COPY --chmod=0444 web /app/web
COPY --chmod=0555 docker/launcher.py /app/docker/launcher.py

# --chmod applies to the copied directory as well: keep it traversable so the
# unprivileged portal user can read the public static files, but not change them.
RUN chmod 0555 /app/web

USER portal

EXPOSE 8775

HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=5 \
    CMD ["python", "-c", "import urllib.request; response = urllib.request.urlopen('http://127.0.0.1:8775/api/health', timeout=3); assert response.status == 200; response.close()"]

CMD ["python", "/app/docker/launcher.py", "--port", "8775", "--data-dir", "/data"]
