"""Diagnóstico explícito das pontes locais por versão; não prova que o host é Civil 3D."""
import json
import urllib.error
import urllib.request

PORTS = {2026: 18726, 2027: 18727}


def check(version, timeout=2):
    if version not in PORTS:
        raise ValueError("Versão Civil 3D não suportada")

    url = f"http://127.0.0.1:{PORTS[version]}/health"
    request = urllib.request.Request(url, method="GET")
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(request, timeout=timeout) as response:
            raw = response.read(4097)
    except urllib.error.HTTPError as exc:
        # A resposta HTTP prova que há um servidor, não que seja a ponte esperada.
        return {"version": version, "reachable": True, "validated_host": False,
                "synthetic_fixture": False, "detail": f"HTTP {exc.code}"}
    except Exception as exc:
        return {"version": version, "reachable": False,
                "validated_host": False, "synthetic_fixture": False,
                "detail": type(exc).__name__}

    try:
        payload = json.loads(raw)
    except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return {"version": version, "reachable": True, "validated_host": False,
                "synthetic_fixture": False, "detail": "resposta HTTP não contém JSON válido"}

    valid = (isinstance(payload, dict) and payload.get("service") == "rrcm-civil-bridge"
             and payload.get("version") == version and payload.get("mode") == "synthetic")
    return {"version": version, "reachable": True, "validated_host": False,
            "synthetic_fixture": bool(valid),
            "detail": "fixture sintético" if valid else "resposta não reconhecida"}


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("version", type=int, choices=(2026, 2027))
    args = p.parse_args()
    print(json.dumps(check(args.version), ensure_ascii=False, indent=2))
