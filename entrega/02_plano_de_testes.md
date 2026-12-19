# Plano de testes — RotaCerta v1.3

> **Escopo:** estratégia e plano de testes da **RotaCerta API v1.3**, atualizados com os resultados finais da suíte automatizada (`54 passed, 22 xfailed`, **99%** de cobertura de linhas em `app/`).

## 1. Objetivo e escopo

Avaliar a qualidade da **RotaCerta API v1.3** em relação a `docs/ESPECIFICACAO.md` (fonte da verdade) antes da liberação para produção, produzindo evidências reproduzíveis, defeitos documentados e recomendação fundamentada de *go / no-go*.

### 1.1 Dentro do escopo
- Endpoints de negócio e apoio: `POST /api/v1/cotacoes` (`RF01`), `POST /api/v1/viagens` (`RF02`), `GET /api/v1/viagens/{id}` (`RF03`), `GET /api/v1/viagens` (`RF04`), `PATCH /api/v1/viagens/{id}/status` (`RF05`), `GET /health` e `POST /api/v1/_teste/reset` (`RF06`).
- Regras de negócio `RN01` a `RN11`, incluindo normalizações, validações de fronteira, fórmulas financeiras, janela de datas com fuso `America/Recife`, transições de status e disponibilidade de motorista.
- Contrato padrão de resposta de erro (`404`, `409`, `422`) em `{"erros": [{"campo": ..., "mensagem": ...}]}`.
- Isolamento de estado em memória entre testes via `repositorio.limpar()` e determinismo temporal via controle de `app.relogio.agora_utc()`.
- Auditoria crítica dos 8 testes em `revisao_ia/test_gerado_por_ia.py` (`T6`).
- Pipeline de integração contínua (`.github/workflows/testes.yml`) com `pytest-cov` sobre o pacote `app` e instruções de execução local no `README.md` (`T7`).

### 1.2 Fora do escopo (e por quê)
- **Alteração do código em `app/` e `revisao_ia/`:** expressamente proibido pelas regras do desafio (`REGRAS.md` e `INSTRUCOES.md`).
- **Testes de carga, estresse ou performance distribuída:** a API armazena dados em memória e o foco principal da avaliação é correção funcional, regras de negócio e automação via `pytest`/`TestClient`.
- **Persistência em banco de dados e recuperação após restart:** não há banco na arquitetura da v1.3 (documentado como risco/lacuna em `AMB-01`).
- **Segurança ofensiva, autenticação e autorização:** não especificadas para a v1.3; fora do escopo funcional de `RF01–RF06`.
- **Compatibilidade com rotas externas de pedágio/mapas:** `pracas_pedagio` é paramétrico e local (`AMB-03`).

## 2. Análise de riscos

| Risco | Probabilidade | Impacto | Prioridade | Como será tratado |
|---|---|---|---|---|
| Cálculo financeiro incorreto (`RN04`, `RN06`, `RN07`): adicional de carga perigosa, desconto em 1.000 km, eixos do `BITREM` e arredondamento `float`/`round()` vs. `Decimal` `ROUND_HALF_UP` | Alta | Crítico | **Crítica** | Casos de valor-limite e tabela de decisão com oráculos calculados manualmente pela especificação (`Decimal` + `ROUND_HALF_UP`); testes parametrizados marcados com `xfail` estrito para bugs confirmados. |
| Violação de regras operacionais de segurança e agenda (`RN10`, `RN11`): carga perigosa sem MOPP (omitido/`null`) e dupla alocação de motorista em viagem `EM_TRANSITO` | Alta | Crítico | **Crítica** | Tabela de decisão (`carga_perigosa × motorista_mopp`) e cenários de conflito com viagens `AGENDADA`, `EM_TRANSITO`, `ENTREGUE` e `CANCELADA`. |
| Ciclo de vida inválido (`RN09`) e erro interno `500` em status inexistente (`RF05`) | Alta | Alto | **Alta** | Matriz completa de transição de estados (4×4) incluindo auto-transições, cancelamento em `EM_TRANSITO`, retorno a partir de estados finais e status inválido. |
| Falhas de validação cadastral (`RN01`, `RN02`, `RN04`): placas minúsculas, CPFs repetidos, CPFs válidos com resto 10 e peso exatamente no limite máximo | Alta | Alto | **Alta** | Partição de equivalência e análise de valor-limite para placas (antiga/Mercosul/caixa/hífen), CPFs (válido normal, resto 10, dígitos iguais, dígito errado) e capacidade de cada tipo de veículo. |
| Fronteira de data e fuso horário (`RN08`, `America/Recife` vs. UTC) | Alta | Alto | **Alta** | Testes determinísticos usando `monkeypatch` em `app.relogio.agora_utc` simulando virada de dia (`21h–23h59 BRT` / `00h–02h59 UTC`) e bordas `hoje-1`, `hoje`, `hoje+90`, `hoje+91`. |
| Quebra de contrato de erro e listagem (`Seção 2`, `RF03`, `RF04`, `RF05`): `404` fora do padrão `{"erros": [...]}` e paginação/filtro por placa incorretos | Alta | Médio | **Média** | Testes de contrato para `404`, `409` e `422`, ordenação (`data_partida`, `id`), filtro por `placa` normalizada e cálculo de `total_paginas` (incluindo 0 itens, 1 item e 23 itens). |
| Testes frágeis por estado global ou relógio real (como visto em `revisao_ia/`) | Média | Médio | **Média** | Uso obrigatório da fixture `client` (`repositorio.limpar()` antes/depois) e proibição de `date.today()` ou datas fixas sem mock de `app.relogio.agora_utc`. |
| Mudança futura em tarifas/regras (*concept drift* em `app/config.py`) ou descoberta tardia em produção (*latência de verificação*) | Baixa | Alto | **Média** | Priorização baseada em risco dos testes financeiros e de conformidade (`RN06–RN11`), executados em CI a cada push para reduzir a latência de verificação e detectar regressões quando parâmetros forem alterados. |

## 3. Abordagem

- **Níveis e tipos de teste:**
  - *Testes de API / integração em processo* (nível principal): `pytest` + `TestClient` do FastAPI, sem servidor externo, executados via `pytest` na raiz.
  - *Testes de contrato de erro e serialização:* verificação de códigos HTTP, schema `{"erros": [{"campo": ..., "mensagem": ...}]}`, formato monetário (string com 2 casas decimais) e tipos de retorno.
  - *Testes unitários complementares (se necessário):* apenas se alguma borda interna não for facilmente isolável pela API, mantendo a cobertura principal pela interface HTTP.
- **Técnicas de projeto de casos:**
  - *Partição de equivalência:* classes válidas/inválidas para `tipo_veiculo`, `placa`, `motorista_cpf`, `status`, `motorista_nome`, `origem`/`destino`.
  - *Análise de valor-limite:* `distancia_km` (`0.9`, `1.0`, `999.9`, `1000.0`, `3000.0`, `3000.1`, além de precisão decimal), `peso_carga_kg` (`0`, `1`, `carga_max`, `carga_max + 1`), `pracas_pedagio` (`-1`, `0`, `50`, `51`), `motorista_nome` (`""`, espaços, 1, 100, 101 caracteres), `data_partida` (`hoje-1`, `hoje`, `hoje+90`, `hoje+91`), paginação (`pagina=0/1`, `tamanho=0/1/50/51`).
  - *Tabela de decisão:* `carga_perigosa × motorista_mopp` (omitido, `null`, `false`, `true`), `origem × destino` (iguais, caixa diferente, espaços), combinações financeiras (`carga_perigosa × distancia >= 1000 × pracas_pedagio`).
  - *Transição de estados:* matriz completa de `AGENDADA`, `EM_TRANSITO`, `ENTREGUE` e `CANCELADA`, incluindo auto-transições.
- **Testes manuais e exploratórios × automatizados:**
  - *Automatizados (`tests/`):* todos os requisitos funcionais `RF01–RF06`, regras `RN01–RN11`, bordas críticas e regressão dos defeitos encontrados. Defeitos confirmados na v1.3 usam `@pytest.mark.xfail(reason="DEF-XX: ...")` com `xfail_strict = true` (`pytest.ini`).
  - *Exploratórios/manuais:* verificação inicial de casos atípicos via script Python/`TestClient` (ex.: `NaN`, `1e20`, `22h BRT`, máscaras mistas, `ROUND_HALF_UP`) e inspeção de `docs/ESPECIFICACAO.md` para descoberta de lacunas (`T1`).

## 4. Ambiente e dados de teste

- **Ambiente local:** Python 3.11+ (`.venv` com Python 3.11.9 neste workspace), dependências de `requirements.txt` (`fastapi==0.115.6`, `pydantic==2.10.4`, `httpx==0.28.1`, `pytest==8.3.4`, `pytest-cov==6.0.0`, `tzdata==2024.2`), configuração em `pytest.ini` (`testpaths = tests`, `pythonpath = .`, `addopts = -ra`, `xfail_strict = true`).
- **Ambiente de CI:** GitHub Actions (`.github/workflows/testes.yml`) em runner Ubuntu com Python 3.11, executando `pytest --cov=app --cov-report=term-missing` e publicando artefatos/resumo a cada push.
- **Dados de teste:** exclusivamente sintéticos/fictícios (em conformidade com `REGRAS.md`, seção 8):
  - Placas antigas e Mercosul fictícias (ex.: `ABC1234`, `abc-1234`, `QWE4R56`, `abc1d23`).
  - CPFs fictícios matematicamente válidos (incluindo casos com resto 10 → dígito `0`, como `390.533.447-05` e `10000000108`) e inválidos (dígitos verificadores errados, comprimento incorreto, `111.111.111-11`).
  - Datas ancoradas via `monkeypatch` em `app.relogio.agora_utc()` (sem dependência do relógio real da máquina).
  - Repositório limpo antes e depois de cada teste (`repositorio.limpar()`).

## 5. Critérios de entrada, de saída e de suspensão

- **Critérios de entrada:**
  - Repositório privado inicializado com o pacote original intacto.
  - Dependências instaladas no `.venv` e suíte base (`tests/test_exemplo.py`) executando com `pytest` sem erros de ambiente.
  - Especificação (`docs/ESPECIFICACAO.md`) analisada e premissas documentadas em `entrega/01_analise_especificacao.md`.
- **Critérios de saída:**
  - 100% dos requisitos (`RF01–RF06`) e regras (`RN01–RN11`) mapeados em `entrega/03_casos_de_teste.csv`.
  - Suíte em `tests/` executando com `pytest` na raiz sem falhas (`FAILED`) nem erros (`ERROR`), com defeitos conhecidos marcados exclusivamente como `xfailed` (`xfail_strict = true`).
  - Todos os defeitos reportados em `entrega/04_defeitos.md` reproduzidos de fato e vinculados aos respectivos testes.
  - Todos os 8 testes de `revisao_ia/test_gerado_por_ia.py` revisados em `entrega/05_revisao_testes_ia.md`.
  - Workflow `.github/workflows/testes.yml` funcional, `README.md` atualizado, `entrega/06_relatorio_final.md` e `entrega/07_uso_de_ia.md` preenchidos, e tag `entrega-final` enviada até o prazo.
- **Critérios de suspensão:**
  - Alteração acidental de arquivos em `app/` ou `revisao_ia/` (restaurar imediatamente antes de continuar).
  - Falha de isolamento entre testes (ex.: resultados variando conforme ordem de execução) ou dependência acidental do relógio real.
  - Ambiente quebrado sem `pytest` funcional após reinstalação de `requirements.txt`.

## 6. Cronograma e métricas de acompanhamento

> *Nota:* embora o template original mencione "10 horas", o cronograma abaixo reflete a janela real de execução em 18/12/2026 até o prazo do desafio (push até **19/12/2026 às 00h00 BRT**, formulário até **00h15 BRT**).

| Bloco | Tarefa | Situação |
|---|---|---|
| Bloco 1 | Setup do repo, pacote original e `T1` (`01_analise_especificacao.md` revisada) | Concluído |
| Bloco 2 | `T2` (`02_plano_de_testes.md`) e `T3` (`03_casos_de_teste.csv` + `03_matriz_rastreabilidade.md`) | Concluído |
| Bloco 3 | `T4` (suíte `tests/` com `pytest`, `monkeypatch` e `xfail` estrito) | Concluído |
| Bloco 4 | `T5` (`04_defeitos.md`) e `T6` (`05_revisao_testes_ia.md`) | Concluído |
| Bloco 5 | `T7` (`.github/workflows/testes.yml` e `README.md`) | Concluído |
| Bloco 6 | `T8` (`06_relatorio_final.md`, `07_uso_de_ia.md`) e validação final da suíte e dos artefatos | Concluído |

**Métricas de acompanhamento:**
- Percentual de regras `RF01–RF06` e `RN01–RN11` cobertas na matriz de rastreabilidade (meta: 100%).
- Total de casos projetados vs. automatizados (`passed` vs. `xfailed`).
- Quantidade de defeitos confirmados por severidade (Crítica / Alta / Média / Baixa).
- Cobertura de linhas do pacote `app/` via `pytest -v --cov=app --cov-report=term-missing`: **99%** (220/222 linhas cobertas).
- Taxa de testes aprovados sem `xfail` e ausência total de `xpass` / `failed` / `error`.
