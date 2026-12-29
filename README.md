# cloudflare-dns

![Banner](assets/banner.svg)

[![CI](https://github.com/M2-Labor/snippet_cloudflare-dns/actions/workflows/ci.yml/badge.svg)](https://github.com/M2-Labor/snippet_cloudflare-dns/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE) ![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white) ![Tests](https://img.shields.io/badge/tests-8%20passed-brightgreen)

Cliente mínimo da API v4 da **Cloudflare** para zonas e registros DNS:
autenticação por API Token, listar zonas, criar/listar/remover registros e
tratamento de erro HTTP. Stdlib only — zero dependências externas.

## Como rodar

```bash
python run.py
```

A demo usa um transporte simulado (offline). Com um token real, instancie
`ClienteCloudflare(token=...)` sem passar `transport`.

Testes:

```bash
python -m pytest -q --cov=cloudflare_dns --cov-report=term
```

## O que prova

- Noções de **infraestrutura/domínios**: zonas e registros DNS (`A`, `AAAA`, `CNAME`, `TXT`, `MX`)
- Autenticação `Authorization: Bearer <token>` no padrão da API Cloudflare
- Validação na fronteira (tipo/nome/conteúdo inválidos → `ValueError`, sem chamar a API)
- Erro HTTP vira `CloudflareError` com status; resposta não-JSON também é tratada
- Transporte injetável — 8 testes offline, sem token real

## Output real

```text
$ python run.py
zonas: ['exemplo.com']
registro criado: r1 A 203.0.113.10
registros: [{'id': 'r1', 'type': 'A', 'name': 'www', 'content': '203.0.113.10'}]
removido: True
requisicoes: [('GET', 'https://api.cloudflare.com/client/v4/zones'), ...]
```

## Limitação

Não cobre paginação, rate limit, DNS do Hostinger nem deploy de Worker.
Próximo passo: expor listagem paginada e um modo `--dry-run`.

## Estrutura

```text
cloudflare_dns.py       # cliente API (transporte injetável)
run.py                  # demo offline
test_cloudflare_dns.py
```
