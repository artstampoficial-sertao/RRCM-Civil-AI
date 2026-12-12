"""Servidor MCP somente leitura, via stdio. Instale mcp em ambiente virtual."""
import argparse
from cad_read_contract import ReadBridge
from local_read_transport import transport

def build_server(version, send=transport):
    from mcp.server.fastmcp import FastMCP
    bridge = ReadBridge(version, send)
    server = FastMCP(f"RRCM Civil 3D {version}")
    @server.tool()
    def document_info() -> dict:
        """Informações do desenho ativo."""
        return {"data": bridge.read("document_info")}
    @server.tool()
    def list_points() -> dict:
        """Lista pontos topográficos."""
        return {"data": bridge.read("list_points")}
    @server.tool()
    def list_surfaces() -> dict:
        """Lista superfícies."""
        return {"data": bridge.read("list_surfaces")}
    @server.tool()
    def list_parcels() -> dict:
        """Lista lotes."""
        return {"data": bridge.read("list_parcels")}
    return server

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("version", type=int, choices=(2026, 2027))
    args = parser.parse_args()
    build_server(args.version).run(transport="stdio")

if __name__ == "__main__":
    main()
