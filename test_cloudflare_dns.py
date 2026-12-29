"""Testes offline do cliente Cloudflare (transporte simulado)."""

from __future__ import annotations

import json

import pytest

from cloudflare_dns import ClienteCloudflare, CloudflareError

Chamada = tuple[str, str, dict[str, str], bytes | None]


def _cliente(respostas: list[tuple[int, str]]) -> tuple[ClienteCloudflare, list[Chamada]]:
    """Cria cliente com transporte que devolve respostas na ordem."""
    chamadas: list[Chamada] = []

    def transport(url: str, method: str, headers: dict[str, str], body: bytes | None) -> tuple[int, str]:
        chamadas.append((url, method, headers, body))
        return respostas.pop(0)

    return ClienteCloudflare(token="tok", transport=transport), chamadas


def test_listar_zonas() -> None:
    """Lista zonas devolve os itens de result."""
    cliente, _ = _cliente([(200, json.dumps({"result": [{"id": "z1", "name": "exemplo.com"}]}))])
    assert cliente.listar_zonas() == [{"id": "z1", "name": "exemplo.com"}]


def test_criar_registro_envia_payload_e_token() -> None:
    """Criação usa POST, Authorization Bearer e payload correto."""
    cliente, chamadas = _cliente([(200, json.dumps({"result": {"id": "r1"}}))])
    cliente.criar_registro("z1", "A", "www", "203.0.113.10", ttl=120, proxied=True)

    url, method, headers, body = chamadas[0]
    assert method == "POST"
    assert url.endswith("/zones/z1/dns_records")
    assert headers["Authorization"] == "Bearer tok"
    assert json.loads(body or b"{}") == {
        "type": "A",
        "name": "www",
        "content": "203.0.113.10",
        "ttl": 120,
        "proxied": True,
    }


def test_tipo_invalido_rejeitado() -> None:
    """Tipo fora da lista levanta ValueError antes de chamar a API."""
    cliente, chamadas = _cliente([])
    with pytest.raises(ValueError, match="tipo"):
        cliente.criar_registro("z1", "SOA", "www", "x")
    assert chamadas == []


def test_nome_vazio_rejeitado() -> None:
    """Nome em branco levanta ValueError."""
    cliente, _ = _cliente([])
    with pytest.raises(ValueError, match="nome"):
        cliente.criar_registro("z1", "A", "  ", "203.0.113.10")


def test_erro_http_levanta_cloudflare_error() -> None:
    """Status >= 400 vira CloudflareError com status."""
    cliente, _ = _cliente([(403, "token inválido")])
    with pytest.raises(CloudflareError) as exc:
        cliente.listar_zonas()
    assert exc.value.status == 403


def test_resposta_nao_json_levanta_erro() -> None:
    """Corpo que não é JSON vira CloudflareError."""
    cliente, _ = _cliente([(200, "<html>")])
    with pytest.raises(CloudflareError, match="não é JSON"):
        cliente.listar_zonas()


def test_deletar_registro() -> None:
    """DELETE devolve True quando success=true."""
    cliente, chamadas = _cliente([(200, json.dumps({"success": True}))])
    assert cliente.deletar_registro("z1", "r1") is True
    assert chamadas[0][1] == "DELETE"


def test_listar_registros() -> None:
    """Listagem de registros devolve result."""
    cliente, _ = _cliente([(200, json.dumps({"result": [{"id": "r1"}]}))])
    assert cliente.listar_registros("z1") == [{"id": "r1"}]
