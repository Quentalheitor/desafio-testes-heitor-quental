# Matriz de rastreabilidade — RotaCerta v1.3

Relaciona todos os requisitos funcionais (`RF01–RF06`) e regras de negócio (`RN01–RN11`) aos casos de teste em `entrega/03_casos_de_teste.csv` e aos defeitos em `entrega/04_defeitos.md`.

| Regra | Descrição | Casos de teste | Qtd. | Defeitos associados |
|---|---|---|---:|---|
| `RF01` | Cotar frete (`POST /api/v1/cotacoes`) | CT-003, CT-004, CT-020, CT-021, CT-022, CT-023 | 6 | DEF-04, DEF-05, DEF-06, DEF-07, DEF-08 |
| `RF02` | Agendar viagem (`POST /api/v1/viagens`) | CT-032, CT-033, CT-034, CT-035, CT-036 | 5 | DEF-01, DEF-02, DEF-03, DEF-04, DEF-05, DEF-06, DEF-07, DEF-08, DEF-09, DEF-10, DEF-12, DEF-13 |
| `RF03` | Consultar viagem (`GET /api/v1/viagens/{id}`) | CT-046, CT-047 | 2 | DEF-16 |
| `RF04` | Listar viagens (`GET /api/v1/viagens`) | CT-048, CT-049, CT-050, CT-051 | 4 | DEF-14, DEF-15 |
| `RF05` | Alterar status (`PATCH /api/v1/viagens/{id}/status`) | CT-052, CT-053, CT-054, CT-055, CT-056, CT-057 | 6 | DEF-11, DEF-16, DEF-17 |
| `RF06` | Rotas de apoio (`/health`, `/api/v1/_teste/reset`) | CT-001, CT-002 | 2 | — |
| `RN01` | Placa (formatos e normalização) | CT-024, CT-025, CT-026, CT-027, CT-048 | 5 | DEF-01, DEF-14 |
| `RN02` | CPF do motorista (dígitos verificadores e repetidos) | CT-028, CT-029, CT-030, CT-031 | 4 | DEF-02, DEF-03 |
| `RN03` | Nome, origem e destino | CT-032, CT-033, CT-034, CT-035, CT-036 | 5 | — |
| `RN04` | Tipos de veículo e capacidade | CT-003, CT-004, CT-005, CT-006, CT-007, CT-008, CT-009, CT-010 | 8 | DEF-04, DEF-05 |
| `RN05` | Distância (limites e casas decimais) | CT-010, CT-011, CT-012, CT-013, CT-014 | 5 | — |
| `RN06` | Frete mínimo (carga perigosa, desconto, arredondamento) | CT-003, CT-015, CT-016, CT-017, CT-018, CT-019 | 6 | DEF-06, DEF-07, DEF-08 |
| `RN07` | Pedágio e valor total | CT-003, CT-009, CT-019, CT-020, CT-021, CT-022 | 6 | DEF-05, DEF-08 |
| `RN08` | Data de partida (fuso `America/Recife` e janela de 90 dias) | CT-037, CT-038, CT-039, CT-040, CT-041 | 5 | DEF-09, DEF-10 |
| `RN09` | Ciclo de vida da viagem | CT-052, CT-053, CT-054, CT-055 | 4 | DEF-11 |
| `RN10` | Disponibilidade do motorista | CT-058, CT-059, CT-060 | 3 | DEF-12 |
| `RN11` | Carga perigosa exige curso MOPP | CT-042, CT-043, CT-044, CT-045 | 4 | DEF-13 |

**Cobertura de requisitos:** 17/17 regras (100%) mapeadas em `entrega/03_casos_de_teste.csv` e automatizadas em `tests/`.

### Contagem de casos × itens coletados no `pytest`
- **60 casos planejados (`CT-001` a `CT-060`)** em `entrega/03_casos_de_teste.csv` → expandem para **73 itens no `pytest`** devido às parametrizações (`CT-030` com 2 CPFs válidos de resto 10, `CT-055` com 12 transições proibidas da matriz 4×4 e `CT-060` com 2 estados finais).
- **+ 3 testes complementares de lacunas reais** em `tests/` (`test_destino_vazio_rejeitado`, `test_listar_viagens_filtro_status_valido` e `test_listar_viagens_pagina_alem_do_total`), totalizando **76 itens coletados (`54 passed, 22 xfailed`)** e **99%** de cobertura em `app/`.
