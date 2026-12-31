"""Diagnóstico explícito das pontes locais por versão; não prova que o host é Civil 3D."""
import json
import urllib.request

PORTS = {2026: 18726, 2027: 18727}

def check(version, timeout=2):
    if version not in PORTS:
        raise ValueError("Versão Civil 3D não suportada")
    url = f"http://127.0.0.1:{PORTS[version]}/health"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    request = urllib.request.Request(url, method="GET")
    try:
        with opener.open(request, timeout=timeout) as response:
            payload = json.loads(response.read(4097))
    except Exception as exc:
        return {"version": version, "reachable": False,
                "validated_host": False, "detail": type(exc).__name__}
    valid = (isinstance(payload, dict) and payload.get("service") == "rrcm-civil-bridge"
             and payload.get("version") == version and payload.get("mode") == "synthetic")
    return {"version": version, "reachable": True,
            "validated_host": False, "synthetic_fixture": bool(valid),
            "detail": "fixture sintético" if valid else "resposta não reconhecida"}

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("version", type=int, choices=(2026, 2027))
    args = p.parse_args()
    print(json.dumps(check(args.version), ensure_ascii=False, indent=2))
