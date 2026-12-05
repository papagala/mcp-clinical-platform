"""Auto Ontology's MCP tools, served under a service identity for in-cluster agents.

NVIDIA's MCP server (``auto_ontology_mcp``) is built for people: every caller
signs in through Auto Ontology with OAuth and each call runs as that person.
That is the right design for a human in an IDE, and this platform keeps it —
see patches/oauth-sidecar.yaml.

An agent running as a Kubernetes workload has no browser to sign in with, and
it should not borrow a person's token either. So it gets an identity of its
own: a viewer-role Auto Ontology account created by ``make ontology-seed``,
whose API token is mounted from the ``ontology-agent-token`` Secret. Every call
this server makes upstream runs as that account, with a viewer's permissions.

Everything else is NVIDIA's code, imported from the image this runs in
(nvcr.io/nvidia/auto-ontology-mcp:1.3.0): the same OpenAPI spec, the same nine
curated read-only tools, the same names, descriptions and instructions, and the
same streaming ``ask_question``. Only the identity layer differs. Structure
follows ``auto_ontology_mcp/server.py:build_server`` (Apache-2.0, NVIDIA).

Stateless HTTP (FASTMCP_STATELESS_HTTP=true) because agentgateway federates it
with ``sessionRouting: Stateless`` — a stateful FastMCP server behind that
gateway answers 200 with an empty body.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

import httpx
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from auto_ontology_mcp import chat, get_version, readiness
from auto_ontology_mcp.config import load_settings
from auto_ontology_mcp.server import (
    API_KEY_HEADER,
    BEARER_HEADER,
    INSTRUCTIONS,
    SERVER_NAME,
    load_icons,
    load_spec,
)
from auto_ontology_mcp.tools import apply_description, names_by_operation_id, route_maps

logger = logging.getLogger("ontology-mcp")

TOKEN_FILE = Path(os.environ.get("ONTOLOGY_AGENT_TOKEN_FILE", "/var/run/secrets/ontology/token"))


class AgentIdentity(httpx.Auth):
    """Authenticate every outbound call as the agent's own Auto Ontology account.

    The token is read per request, so the Secret can be created or rotated
    after the pod starts (kubelet refreshes mounted Secrets in place).
    """

    def auth_flow(self, request: httpx.Request):  # type: ignore[override]
        try:
            token = TOKEN_FILE.read_text(encoding="utf-8").strip()
        except OSError:
            token = ""
        if not token:
            raise ToolError(
                "The ontology agent has no identity yet. Run `make ontology-seed`: "
                "it creates the agent's viewer account and mounts its token here."
            )

        # Never forward an identity from the caller: the gateway or an agent
        # cannot choose who this call runs as.
        for name in (API_KEY_HEADER, BEARER_HEADER):
            if name in request.headers:
                del request.headers[name]
        request.headers[API_KEY_HEADER] = token
        yield request


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )
    settings = load_settings()
    client = httpx.AsyncClient(
        base_url=settings.api_url,
        auth=AgentIdentity(),
        timeout=settings.timeout_s,
        limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
    )
    spec = load_spec(settings)
    mcp: FastMCP = FastMCP.from_openapi(
        openapi_spec=spec,
        client=client,
        name=SERVER_NAME,
        route_maps=route_maps(),
        mcp_names=names_by_operation_id(spec),
        mcp_component_fn=apply_description,
        instructions=INSTRUCTIONS,
        version=get_version(),
        icons=load_icons(),
    )
    chat.register(mcp, settings, client)
    readiness.register(mcp, settings, client)

    logger.info(
        "Auto Ontology MCP %s for agents: upstream %s, identity from %s",
        get_version(),
        settings.api_url,
        TOKEN_FILE,
    )
    mcp.run(transport="http", host=settings.host, port=settings.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
