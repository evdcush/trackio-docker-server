FROM python:3.12-slim-bookworm

ARG TRACKIO_VERSION=0.45.0
ARG TRACKIO_UID=1000
ARG TRACKIO_GID=1000

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Trackio 0.45 is pure Python on Starlette/uvicorn with prebuilt wheels for
# its few compiled dependencies, so no build toolchain is needed.
RUN pip install "trackio[mcp,spaces,tensorboard]==${TRACKIO_VERSION}" \
    && groupadd --gid "${TRACKIO_GID}" trackio \
    && useradd --uid "${TRACKIO_UID}" --gid trackio --create-home --home-dir /home/trackio trackio \
    && mkdir -p /data/trackio /workspace \
    && chown -R trackio:trackio /data /workspace

ENV HOME=/home/trackio \
    TRACKIO_DIR=/data/trackio \
    GRADIO_SERVER_PORT=7860

WORKDIR /home/trackio
USER trackio
EXPOSE 7860

CMD ["trackio", "show", "--host=0.0.0.0", "--mcp-server", "--no-footer"]
