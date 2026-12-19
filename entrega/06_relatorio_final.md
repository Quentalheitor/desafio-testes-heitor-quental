# Relatório de testes — RotaCerta v1.3

**Para:** gerente de produto · **Data:** 18/12/2026 · **Autor(a):** Heitor Quental

## Resumo
A avaliação da **RotaCerta API v1.3** contra `docs/ESPECIFICACAO.md` identificou **17 defeitos reais e reproduzíveis**, sendo **4 críticos** (erro sistemático no cálculo de carga perigosa, cancelamento permitido de viagem em trânsito, dupla alocação de motorista em trânsito e liberação de carga perigosa sem MOPP) e **7 de severidade alta**. Diante do impacto financeiro, operacional e de segurança regulatória, a recomendação é **NÃO LIBERAR a versão 1.3 para produção** até a correção dos itens críticos e altos.

## O que foi testado e como
- **Análise da especificação (`T1`):** revisão de `docs/ESPECIFICACAO.md` identificando 9 lacunas/ambiguidades reais (`AMB-01` a `AMB-09`), com premissas documentadas.
- **Projeto e execução de testes (`T2–T4`):** planejamento com **priorização baseada em risco** (`02_plano_de_testes.md`), **60 casos de teste** mapeados (`03_casos_de_teste.csv` e `03_matriz_rastreabilidade.md`) cobrindo 100% de `RF01–RF06` e `RN01–RN11` (partição de equivalência, valor-limite, tabela de decisão e transição de estados), acrescidos de 3 testes complementares de lacunas de cobertura. Execução final de `pytest -v --cov=app --cov-report=term-missing`: **76 itens coletados → `54 passed, 22 xfailed` (0 failed, 0 errors, 0 xpass) em `< 1 s` (`0,63 s` na última execução local)**.
- **Reprodução direta dos defeitos (`T5`):** todos os 17 bugs em `04_defeitos.md` foram confirmados em processo via `TestClient(app)` (sem exigir servidor em `127.0.0.1:8000`) com controle determinístico do relógio (`app.relogio.agora_utc()`).
- **Auditoria de testes de IA (`T6`):** revisão dos 8 testes em `revisao_ia/test_gerado_por_ia.py` (`pytest revisao_ia -v` → **`8 passed`**, apesar dos bugs na API), identificando falhas de oráculo, isolamento, determinismo e um mock que mascarava defeito real.
- **CI (`T7`):** pipeline configurada em `.github/workflows/testes.yml` (Python 3.11, instalação de `requirements.txt`, `pytest -v --cov=app --cov-report=term-missing --cov-report=xml --junitxml=junit.xml`, resumo e upload de artefatos) e instruções locais documentadas no `README.md`.

## Defeitos encontrados por severidade

| Severidade | Quantidade | IDs |
|---|---|---|
| Crítica | 4 | `DEF-06`, `DEF-11`, `DEF-12`, `DEF-13` |
| Alta | 7 | `DEF-02`, `DEF-03`, `DEF-04`, `DEF-05`, `DEF-07`, `DEF-09`, `DEF-17` |
| Média | 6 | `DEF-01`, `DEF-08`, `DEF-10`, `DEF-14`, `DEF-15`, `DEF-16` |
| Baixa | 0 | — |

*(Total: **17 defeitos** reproduzidos — todos detalhados em `entrega/04_defeitos.md`.)*

**Principais impactos de negócio:**
- **Financeiro (`DEF-05`, `DEF-06`, `DEF-07`, `DEF-08`):** cobrança errada de carga perigosa, ausência de desconto exatamente em 1.000 km, pedágio de `BITREM` com 6 eixos em vez de 7 e arredondamento de centavos fora do `ROUND_HALF_UP`.
- **Operação e segurança (`DEF-11`, `DEF-12`, `DEF-13`):** despacho de carga perigosa sem MOPP (basta omitir o campo ou enviar `null`), cancelamento indevido de carga em trânsito e dupla escala de motorista em trânsito.
- **Disponibilidade e experiência do cliente (`DEF-01`, `DEF-03`, `DEF-04`, `DEF-09`, `DEF-10`, `DEF-14`, `DEF-15`, `DEF-16`, `DEF-17`):** HTTP `500` em status inválido, rejeição de CPFs válidos com resto 10, rejeição de placas em minúsculas, peso no limite máximo e bloqueio de viagens para "hoje" entre 21h e 23h59 BRT.

## Cobertura alcançada e o que ficou sem teste
- **Cobertura de código (`app/`):** **99%** (220 de 222 linhas; `calculo.py`, `config.py`, `main.py`, `modelos.py`, `regras.py` e `repositorio.py` com **100%**; `validacoes.py` com **95%**; `relogio.py` com **67%** por ser substituído via `monkeypatch` nos testes). Únicas linhas não cobertas: `app/validacoes.py:30` (CPF com tamanho != 11) e `app/relogio.py:11` (leitura real de `datetime.now`).
- **Cobertura de requisitos:** 100% dos requisitos (`RF01–RF06`) e regras (`RN01–RN11`) mapeados em `03_casos_de_teste.csv`.
- **Fora do escopo / lacunas não testadas:** testes de carga/estresse distribuídos, concorrência real sob múltiplas requisições simultâneas, persistência após reinício (`AMB-01`), segurança/autenticação e validação externa de praças de pedágio (`AMB-03`).

## Riscos remanescentes
- **Perda de dados em restart:** armazenamento exclusivamente em memória sem política de retenção ou backup (`AMB-01`).
- **Mudanças futuras de regra (*concept drift* em configurações):** alterações de tarifas, alíquotas ou janelas em `app/config.py` podem introduzir regressões silenciosas sem execução contínua da suíte no CI.
- **Latência de verificação de defeitos:** falhas de faturamento (`DEF-05`, `DEF-08`) e de fuso (`DEF-09`) tendem a ser percebidas apenas em auditoria contábil ou reclamação tardia caso não sejam bloqueadas previamente por testes automatizados priorizados por risco.
- **Decisões de contrato pendentes (`AMB-02` a `AMB-09`):** definição do formato/fuso de `criada_em`, nome exato de `campo` em `404`/`409` e política para filtros/campos nulos.

## Limitações e ameaças à validade
- **Execução em processo (`TestClient`):** elimina fragilidade de rede, mas não exercita serialização HTTP real sobre Uvicorn, timeouts de socket nem concorrência real entre múltiplos workers.
- **Armazenamento em memória e relógio simulado:** o isolamento via `repositorio.limpar()` e `monkeypatch` em `app.relogio.agora_utc` garante determinismo, mas não cobre falhas de persistência em restart nem condições de corrida sob alta carga.
- **Premissas de especificação (`AMB-01` a `AMB-09`):** os oráculos de contrato para pontos abertos (como formato de `criada_em` e nome de `campo` em `404`/`409`) dependem de validação final com o time de produto.

## Recomendação sobre a liberação
**Decisão: NÃO LIBERAR (No-Go) a versão 1.3 para produção.**

**Justificativa:** os 4 defeitos críticos afetam diretamente faturamento, segurança regulatória (carga perigosa sem MOPP) e integridade operacional (cancelamento e dupla alocação em trânsito), e há 7 defeitos de alta severidade incluindo HTTP `500` em entrada inválida e indisponibilidade noturna por erro de fuso horário.

**Condições mínimas para nova avaliação (Go):**
1. Corrigir todos os defeitos críticos (`DEF-06`, `DEF-11`, `DEF-12`, `DEF-13`) e altos (`DEF-02`, `DEF-03`, `DEF-04`, `DEF-05`, `DEF-07`, `DEF-09`, `DEF-17`).
2. Reexecutar a suíte `pytest`, garantindo que os testes `xfail` correspondentes passem a falhar como `XPASS` (com `xfail_strict = true`) e então remover os marcadores.
3. Resolver (ou formalizar decisão de produto para) as lacunas `AMB-02` a `AMB-09` e incluir os defeitos médios restantes no backlog imediato da próxima versão.
