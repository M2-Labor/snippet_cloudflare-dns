"""Demo executável do cliente Cloudflare (transporte simulado, offline).

Mostra o fluxo: listar zonas → criar registro DNS → listar → remover.
O mesmo cliente aceita o transporte HTTP real (padrão) e um API Token real.

Uso::

    python run.py
"""

from __future__ import annotations

import json

from cloudflare_dns import ClienteCloudflare

_REQUISICOES: list[tuple[str, str]] = []


def transport_simulado(
    url: str, method: str, headers: dict[str, str], body: bytes | None
) -> tuple[int, str]:
    """Simula as respostas da API da Cloudflare.

    Args:
        url: URL requisitada.
        method: Verbo HTTP.
        headers: Headers (inclui o Authorization).
        body: Corpo JSON ou ``None``.

    Returns:
        Par ``(status, corpo JSON)``.
    """
    _REQUISICOES.append((method, url))
    if method == "GET" and url.endswith("/zones"):
        return 200, json.dumps({"success": True, "result": [{"id": "z1", "name": "exemplo.com"}]})
    if method == "POST" and url.endswith("/dns_records"):
        dados = json.loads(body or b"{}")
        return 200, json.dumps({"success": True, "result": {"id": "r1", **dados}})
    if method == "GET" and url.endswith("/dns_records"):
        return 200, json.dumps(
            {"success": True, "result": [{"id": "r1", "type": "A", "name": "www", "content": "203.0.113.10"}]}
        )
    if method == "DELETE":
        return 200, json.dumps({"success": True, "result": {"id": "r1"}})
    return 404, json.dumps({"success": False})


def main() -> int:
    """Executa a demo e imprime o resultado.

    Returns:
        ``0`` em sucesso.
    """
    cliente = ClienteCloudflare(token="token-demo", transport=transport_simulado)  # nosec B106

    zonas = cliente.listar_zonas()
    print("zonas:", [z["name"] for z in zonas])

    zone_id = zonas[0]["id"]
    registro = cliente.criar_registro(zone_id, "A", "www.exemplo.com", "203.0.113.10")
    print("registro criado:", registro["id"], registro["type"], registro["content"])

    print("registros:", cliente.listar_registros(zone_id))
    print("removido:", cliente.deletar_registro(zone_id, "r1"))
    print("requisicoes:", _REQUISICOES)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
