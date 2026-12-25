# MCP services and trusted seed image, pinned to one AssetOpsBench runtime commit.
# The agent container never uses this image; it holds the seed data and loader.
FROM python:3.12-slim-bookworm@sha256:632b142d1919e68b62ff253ce73cec78dc0ea7ae7809f096f50e36311ac3d0b2
ADD https://raw.githubusercontent.com/ibm-foundation/AssetOpsBench/0b73f2ec39731d33e78cf61139af5dc46b5afc85/runtime/base/requirements.lock /tmp/requirements.lock
RUN pip install --no-cache-dir -r /tmp/requirements.lock \
 && pip install --no-cache-dir --no-deps \
      "assetopsbench-mcp @ https://github.com/ibm-foundation/AssetOpsBench/archive/0b73f2ec39731d33e78cf61139af5dc46b5afc85.tar.gz" \
 && pip check
COPY seed/ /seed/
COPY mcp_logged.py /opt/mcp_logged.py
ENV PYTHONUNBUFFERED=1
# Call-log mount points for the MCP servers (named volumes, so Harbor can copy them out).
RUN mkdir -p /mcp-calls-wo /mcp-calls-iot && chown 1001:1001 /mcp-calls-wo /mcp-calls-iot
USER 1001:1001
WORKDIR /srv
