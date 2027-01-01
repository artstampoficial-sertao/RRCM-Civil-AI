"""Read-only MCP entry point for the local Civil 3D bridge.

The server exposes only allowlisted read tools. It never accepts write payloads.
Set RRCM_CIVIL_VERSION to 2026 or 2027 before launching.
"""
from __future__ import annotations

import os
from typing import Any, Callable

from cad_read_contract import READ_OPERATIONS
from local_read_transport import transport

VERSION_ENV = "RRCM_CIVIL_VERSION"
RESULT_TYPES = {
    "document_info": dict,
    "list_points": list,
    "list_surfaces": list,
    "list_parcels": list,
}


def configured_version(value: str | None = None) -> int:
    raw = os.environ.get(VERSION_ENV) if value is None else value
    if raw not in ("2026", "2027"):
        raise RuntimeError(f"Defina {VERSION_ENV}=2026 ou 2027")
    return int(raw)


def dispatch_read(version: int, operation: str,
                  reader: Callable[[dict[str, Any]], dict[str, Any]] = transport) -> Any:
    if version not in (2026, 2027):
        raise ValueError("Versão Civil 3D não suportada")
    if operation not in READ_OPERATIONS:
        raise ValueError("Operação não autorizada")
    envelope = reader({"version": version, "operation": operation})
    if not isinstance(envelope, dict):
        raise RuntimeError("Resposta inválida da ponte CAD")
    if envelope.get("version") != version:
        raise RuntimeError("CAD bridge version mismatch")
    if envelope.get("ok") is not True or "data" not in envelope:
        raise RuntimeError("CAD bridge read failed")

    # Validate the operation's result shape at the MCP boundary. This prevents
    # malformed bridge responses from being presented as valid CAD records.
    expected_type = RESULT_TYPES[operation]
    if not isinstance(envelope["data"], expected_type):
        raise RuntimeError(
            f"CAD bridge returned invalid data for {operation}: "
            f"expected {expected_type.__name__}"
        )
    return envelope["data"]


def build_server(version: int):
    from mcp.server.fastmcp import FastMCP

    server = FastMCP(f"RRCM Civil 3D {version}")

    @server.tool()
    def drawing_info() -> dict:
        """Read basic information about the active drawing."""
        return dispatch_read(version, "document_info")

    @server.tool()
    def list_cogo_points() -> list:
        """List COGO points from the active drawing; read-only."""
        return dispatch_read(version, "list_points")

    @server.tool()
    def list_surfaces() -> list:
        """List surfaces from the active drawing; read-only."""
        return dispatch_read(version, "list_surfaces")

    @server.tool()
    def list_parcels() -> list:
        """List parcels from the active drawing; read-only."""
        return dispatch_read(version, "list_parcels")

    return server


def main() -> None:
    version = configured_version()
    print(f"RRCM MCP Civil 3D {version}: somente leitura; transporte localhost.")
    build_server(version).run(transport="stdio")


if __name__ == "__main__":
    main()
