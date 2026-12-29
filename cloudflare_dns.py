"""Cliente mínimo da API Cloudflare para zonas e registros DNS.

Demonstra noções de infraestrutura/domínios: autenticação via API Token,
listagem de zonas, criação/listagem/remoção de registros DNS e tratamento de
erro HTTP. O transporte é injetável para testes offline (sem token real).
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

API_BASE = "https://api.cloudflare.com/client/v4"
TIPOS_VALIDOS = ("A", "AAAA", "CNAME", "TXT", "MX")

Transport = Callable[[str, str, dict[str, str], bytes | None], tuple[int, str]]


class CloudflareError(RuntimeError):
    """Erro retornado pela API da Cloudflare."""

    def __init__(self, status: int, mensagem: str) -> None:
        """Inicializa o erro com status HTTP e mensagem.

        Args:
            status: Código HTTP retornado.
            mensagem: Corpo/mensagem de erro.
        """
        super().__init__(f"Cloudflare HTTP {status}: {mensagem}")
        self.status = status


def transport_http(
    url: str, method: str, headers: dict[str, str], body: bytes | None
) -> tuple[int, str]:
    """Transporte real via ``urllib``.

    Args:
        url: URL completa.
        method: Verbo HTTP.
        headers: Headers da requisição.
        body: Corpo em bytes ou ``None``.

    Returns:
        Par ``(status, texto)``; erros HTTP não levantam exceção.
    """
    req = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:  # nosec B310 - base fixa https
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


class ClienteCloudflare:
    """Cliente HTTP mínimo para a API v4 da Cloudflare."""

    def __init__(
        self,
        token: str,
        base_url: str = API_BASE,
        transport: Transport = transport_http,
    ) -> None:
        """Configura o cliente.

        Args:
            token: API Token da Cloudflare.
            base_url: Base da API (permite trocar em testes).
            transport: Função de transporte HTTP injetável.
        """
        self.token = token
        self.base_url = base_url.rstrip("/")
        self.transport = transport

    def _requisitar(
        self, method: str, path: str, payload: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Faz a requisição e devolve o JSON validado.

        Args:
            method: Verbo HTTP.
            path: Caminho relativo à base (ex.: ``/zones``).
            payload: Corpo JSON opcional.

        Returns:
            Resposta JSON (dict).

        Raises:
            CloudflareError: Em status >= 400 ou resposta sem JSON válido.
        """
        headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }
        body = json.dumps(payload).encode("utf-8") if payload is not None else None
        status, texto = self.transport(f"{self.base_url}{path}", method, headers, body)
        if status >= 400:
            raise CloudflareError(status, texto)

        try:
            dados = json.loads(texto)
        except json.JSONDecodeError as e:
            raise CloudflareError(status, f"resposta não é JSON: {e}") from e
        if not isinstance(dados, dict):
            raise CloudflareError(status, "resposta JSON inesperada")
        return dados

    def listar_zonas(self) -> list[dict[str, Any]]:
        """Lista as zonas da conta.

        Returns:
            Lista de zonas.
        """
        resultado = self._requisitar("GET", "/zones").get("result", [])
        return resultado if isinstance(resultado, list) else []

    def listar_registros(self, zone_id: str) -> list[dict[str, Any]]:
        """Lista os registros DNS de uma zona.

        Args:
            zone_id: Id da zona.

        Returns:
            Lista de registros DNS.
        """
        resultado = self._requisitar("GET", f"/zones/{zone_id}/dns_records").get("result", [])
        return resultado if isinstance(resultado, list) else []

    def criar_registro(
        self,
        zone_id: str,
        tipo: str,
        nome: str,
        conteudo: str,
        ttl: int = 1,
        proxied: bool = False,
    ) -> dict[str, Any]:
        """Cria um registro DNS.

        Args:
            zone_id: Id da zona.
            tipo: Tipo do registro (``A``, ``AAAA``, ``CNAME``, ``TXT``, ``MX``).
            nome: Nome do registro (ex.: ``www``).
            conteudo: Valor do registro (IP, hostname, texto).
            ttl: TTL em segundos (``1`` = automático).
            proxied: Se passa pelo proxy da Cloudflare.

        Returns:
            Registro criado.

        Raises:
            ValueError: Se o tipo, nome ou conteúdo forem inválidos.
        """
        if tipo not in TIPOS_VALIDOS:
            raise ValueError(f"tipo de registro inválido: {tipo!r}")
        if not nome.strip() or not conteudo.strip():
            raise ValueError("nome e conteudo não podem ser vazios")

        payload = {
            "type": tipo,
            "name": nome.strip(),
            "content": conteudo.strip(),
            "ttl": ttl,
            "proxied": proxied,
        }
        resposta = self._requisitar("POST", f"/zones/{zone_id}/dns_records", payload)
        resultado = resposta.get("result", {})
        return resultado if isinstance(resultado, dict) else {}

    def deletar_registro(self, zone_id: str, registro_id: str) -> bool:
        """Remove um registro DNS.

        Args:
            zone_id: Id da zona.
            registro_id: Id do registro.

        Returns:
            ``True`` se a API confirmou a remoção.
        """
        resposta = self._requisitar(
            "DELETE", f"/zones/{zone_id}/dns_records/{registro_id}"
        )
        return bool(resposta.get("success", False))
