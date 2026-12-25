# Agent workspace: Python with an MCP client library and tmux for terminal agents.
# No task data, credentials or grading files are copied here.
FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
ADD https://raw.githubusercontent.com/ibm-foundation/AssetOpsBench/0b73f2ec39731d33e78cf61139af5dc46b5afc85/runtime/base/requirements.lock /tmp/requirements.lock
RUN apt-get update && apt-get install -y --no-install-recommends tmux curl \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir -r /tmp/requirements.lock && rm /tmp/requirements.lock \
 && mkdir -p /app/output
WORKDIR /app
