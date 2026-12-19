# Relatório de defeitos — RotaCerta API v1.3

> Todos os 17 defeitos abaixo foram **reproduzidos efetivamente em processo via `TestClient(app)`** no Python 3.11.9 (`.venv`) — **sem exigir servidor externo em `127.0.0.1:8000`** — e possuem testes automatizados correspondentes marcados com `@pytest.mark.xfail` em `tests/`. Os trechos `curl` nos passos são fornecidos apenas como referência equivalente para reprodução manual.
>
> **Totais por severidade** (reconciliados com `entrega/06_relatorio_final.md`): **4 Críticos, 7 Altos, 6 Médios, 0 Baixos** (total: **17**).

## Índice resumo

| ID | Título | Regra | Severidade | Prioridade |
|---|---|---|---|---|
| DEF-01 | Placas com letras minúsculas são rejeitadas | RN01 | Média | Alta |
| DEF-02 | CPF com todos os 11 dígitos iguais é aceito | RN02 | Alta | Alta |
| DEF-03 | CPF válido com resto 10 no dígito verificador é rejeitado | RN02 | Alta | Alta |
| DEF-04 | Peso da carga igual à capacidade máxima é rejeitado | RN04 | Alta | Alta |
| DEF-05 | Pedágio de `BITREM` cobra 6 eixos em vez de 7 | RN04 / RN07 | Alta | Alta |
| DEF-06 | Adicional de carga perigosa incide sobre carga e descarga | RN06 | Crítica | Alta |
| DEF-07 | Desconto de 10% não é aplicado em exatamente 1.000 km | RN06 | Alta | Alta |
| DEF-08 | Arredondamento monetário usa `float`/`round()` em vez de `ROUND_HALF_UP` | RN06 / RN07 | Média | Média |
| DEF-09 | Data "hoje" usa UTC em vez de `America/Recife` | Seção 2 / RN08 | Alta | Alta |
| DEF-10 | Data de partida em `hoje + 90 dias` é rejeitada | RN08 | Média | Média |
| DEF-11 | Cancelamento de viagem `EM_TRANSITO` é permitido | RN09 | Crítica | Alta |
| DEF-12 | Conflito de motorista ignora viagens em `EM_TRANSITO` | RN10 | Crítica | Alta |
| DEF-13 | Carga perigosa é aceita sem MOPP quando omitido ou `null` | RN11 | Crítica | Alta |
| DEF-14 | Filtro por `placa` em `GET /api/v1/viagens` não normaliza conforme `RN01` | RF04 / RN01 | Média | Média |
| DEF-15 | `total_paginas` usa divisão inteira (`//`) em vez de teto | RF04 | Média | Média |
| DEF-16 | Respostas `404` violam formato padrão `{"erros": [...]}` | Seção 2 / RF03 / RF05 | Média | Média |
| DEF-17 | `PATCH /status` com status inexistente retorna HTTP `500` em vez de `422` | RF05 | Alta | Alta |

---

## DEF-01 — Placas com letras minúsculas são rejeitadas

| Campo | Valor |
|---|---|
| Regra violada | RN01 / RF02 |
| Severidade | Média |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens.py::test_placa_mercosul_minuscula_normalizada` e `tests/test_viagens.py::test_placa_antiga_minuscula_normalizada` |

**Pré-condições:** nenhuma (ou relógio fixado em `2026-12-18 12:00 UTC`).

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d '{
  "tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,
  "placa":"abc1d23","motorista_nome":"Joao Silva","motorista_cpf":"529.982.247-25",
  "origem":"Recife","destino":"Natal","data_partida":"2026-12-25"
}'
```

**Resultado esperado:** `201` com `"placa": "ABC1D23"` (`RN01`: converte letras para maiúsculas antes de validar).

**Resultado obtido:** `422` com `{"erros": [{"campo": "placa", "mensagem": "Placa inválida"}]}`.

**Evidência:** TestClient retornou `(422, {'erros': [{'campo': 'placa', 'mensagem': 'Placa inválida'}]})` tanto para `"abc1d23"` quanto para `"abc-1234"`.

**Justificativa da severidade e da prioridade:** impede o agendamento válido de clientes que enviam placas em minúsculas (erro frequente de integração), embora haja contorno simples no cliente.

**Causa provável:** `app/validacoes.py:9` — `normalizar_placa` faz `placa.strip().replace("-", "")` sem `.upper()`.

---

## DEF-02 — CPF com todos os 11 dígitos iguais é aceito

| Campo | Valor |
|---|---|
| Regra violada | RN02 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens.py::test_cpf_digitos_iguais_rejeitado` |

**Pré-condições:** nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d '{
  "tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,
  "placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"111.111.111-11",
  "origem":"Recife","destino":"Natal","data_partida":"2026-12-25"
}'
```

**Resultado esperado:** `422` com erro no campo `motorista_cpf` (`RN02` proíbe explicitamente CPFs com 11 dígitos iguais).

**Resultado obtido:** `201` com viagem criada (`status: "AGENDADA"`).

**Evidência:** TestClient retornou `(201, 'AGENDADA')` para `"111.111.111-11"`.

**Justificativa da severidade e da prioridade:** corrompe integridade cadastral e pode permitir agendamentos fictícios ou burlar a detecção de conflito de motorista (`RN10`).

**Causa provável:** `app/validacoes.py:27-33` — ausência de verificação `if len(set(c)) == 1: return False`.

---

## DEF-03 — CPF válido com resto 10 no dígito verificador é rejeitado

| Campo | Valor |
|---|---|
| Regra violada | RN02 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens.py::test_cpf_valido_com_resto_10_aceito` |

**Pré-condições:** nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d '{
  "tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,
  "placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"390.533.447-05",
  "origem":"Recife","destino":"Natal","data_partida":"2026-12-25"
}'
```

**Resultado esperado:** `201` (tanto `390.533.447-05`, onde `r1 = 10 → d1 = 0` e `r2 = 5 → d2 = 5`, quanto `10000000108`, onde `r1 = 10 → d1 = 0` e `r2 = 8 → d2 = 8`, são CPFs matematicamente válidos pelo algoritmo da Receita Federal).

**Resultado obtido:** `422` com `{"erros": [{"campo": "motorista_cpf", "mensagem": "CPF inválido"}]}`.

**Evidência:** TestClient retornou `(422, {'erros': [{'campo': 'motorista_cpf', 'mensagem': 'CPF inválido'}]})` para `"10000000108"` e incluiu `{'campo': 'motorista_cpf', 'mensagem': 'CPF inválido'}` para `"390.533.447-05"`.

**Justificativa da severidade e da prioridade:** bloqueia motoristas legítimos com CPFs válidos cujo cálculo gera resto 10 (fração relevante da base de usuários), sem contorno possível pelo cliente.

**Causa provável:** `app/validacoes.py:24` — `_digito` retorna `(soma * 10) % 11` diretamente, sem converter `10` para `0`.

---

## DEF-04 — Peso da carga igual à capacidade máxima é rejeitado

| Campo | Valor |
|---|---|
| Regra violada | RN04 / RF01 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_peso_igual_a_carga_maxima_e_aceito` |

**Pré-condições:** nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d '{
  "tipo_veiculo":"CARRETA","distancia_km":100,"peso_carga_kg":33000
}'
```

**Resultado esperado:** `200` (`RN04`: "menor ou igual à carga máxima do tipo"; `CARRETA` = `33.000` kg).

**Resultado obtido:** `422` com erro no campo `peso_carga_kg`.

**Evidência:** TestClient retornou `(422, {'erros': [{'campo': 'peso_carga_kg', 'mensagem': 'Peso acima do máximo de 33000 kg para CARRETA'}]})`.

**Justificativa da severidade e da prioridade:** impede o despacho de veículos em capacidade nominal completa (cenário comum de lotação fechada).

**Causa provável:** `app/regras.py:36` — comparação usa `>=` em vez de `>`.

---

## DEF-05 — Pedágio de `BITREM` cobra 6 eixos em vez de 7

| Campo | Valor |
|---|---|
| Regra violada | RN04 / RN07 / RF01 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_pedagio_bitrem_usa_7_eixos` |

**Pré-condições:** nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d '{
  "tipo_veiculo":"BITREM","distancia_km":100,"peso_carga_kg":10000,"pracas_pedagio":1
}'
```

**Resultado esperado:** `"pedagio": "51.80"` (`R$ 7,40 × 7 eixos × 1 praça = R$ 51,80`).

**Resultado obtido:** `"pedagio": "44.40"` (`R$ 7,40 × 6 eixos × 1 praça`).

**Evidência:** TestClient retornou `(200, '44.40', 'exp=', '51.80')`.

**Justificativa da severidade e da prioridade:** prejuízo financeiro direto e sistemático em toda cotação/viagem de `BITREM` com pedágio (subcobrança de R$ 7,40 por praça).

**Causa provável:** `app/config.py:13` — `EIXOS_PEDAGIO["BITREM"]` está configurado como `6` (enquanto `TIPOS_VEICULO["BITREM"]["eixos"]` está `7`).

---

## DEF-06 — Adicional de carga perigosa incide sobre carga e descarga

| Campo | Valor |
|---|---|
| Regra violada | RN06 / RF01 / RF02 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_carga_perigosa_incide_apenas_sobre_distancia` e `tests/test_cotacoes.py::test_carga_perigosa_com_desconto_1000km` |

**Pré-condições:** nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d '{
  "tipo_veiculo":"CARRETA","distancia_km":100,"peso_carga_kg":10000,"carga_perigosa":true
}'
```

**Resultado esperado:** `"frete_minimo": "848.00"` (`RN06`: `4,90 × 100 = 490,00`; `+20%` apenas sobre componente de distância = `588,00`; `+ 260,00` carga/descarga = `848,00`).

**Resultado obtido:** `"frete_minimo": "900.00"` (`(490,00 + 260,00) × 1,20 = 900,00`).

**Evidência:** TestClient retornou `(200, '900.00', 'exp=', '848.00')`.

**Justificativa da severidade e da prioridade:** erro de cálculo central em toda operação de carga perigosa, com cobrança indevida sistemática (+R$ 52,00 por viagem de `CARRETA`, +R$ 68,00 em `BITREM`).

**Causa provável:** `app/calculo.py:12-14` — aplica `ADICIONAL_CARGA_PERIGOSA` após somar `carga_descarga`.

---

## DEF-07 — Desconto de 10% não é aplicado em exatamente 1.000 km

| Campo | Valor |
|---|---|
| Regra violada | RN06 / RF01 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_desconto_aplicado_exatamente_em_1000km` e `tests/test_cotacoes.py::test_carga_perigosa_com_desconto_1000km` |

**Pré-condições:** nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d '{
  "tipo_veiculo":"TRUCK","distancia_km":1000,"peso_carga_kg":5000
}'
```

**Resultado esperado:** `"frete_minimo": "3312.00"` (`RN06`: "a partir de 1.000 km"; `(3,50 × 1000 + 180,00) × 0,90 = 3312,00`).

**Resultado obtido:** `"frete_minimo": "3680.00"` (sem o desconto de 10%).

**Evidência:** TestClient retornou `(200, '3680.00', 'exp=', '3312.00')`.

**Justificativa da severidade e da prioridade:** erro financeiro de 10% sobre o valor total do frete na fronteira exata de longa distância.

**Causa provável:** `app/calculo.py:15` — condição usa `>` em vez de `>=`.

---

## DEF-08 — Arredondamento monetário usa `float`/`round()` em vez de `ROUND_HALF_UP`

| Campo | Valor |
|---|---|
| Regra violada | RN06 / RN07 / RF01 / RF02 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_cotacoes.py::test_arredondamento_meio_para_cima` |

**Pré-condições:** nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/cotacoes -H "Content-Type: application/json" -d '{
  "tipo_veiculo":"VUC","distancia_km":1007.5,"peso_carga_kg":1000
}'
```

**Resultado esperado:** `"frete_minimo": "1976.18"` (`(2,10 × 1007,5 + 80,00) × 0,90 = 1976,175`; arredondamento meio para cima → `1976,18`).

**Resultado obtido:** `"frete_minimo": "1976.17"`.

**Evidência:** TestClient retornou `1976.17` também em `1012.5` (esperado `1985.63`, obtido `1985.62`) e `1013.5` (esperado `1987.52`, obtido `1987.51`).

**Justificativa da severidade e da prioridade:** divergência de centavos em valores exatamente no meio (`0,005`), gerando inconsistência fiscal/contábil e descumprindo `RN06` item 5.

**Causa provável:** `app/calculo.py:9-22` — converte `Decimal` para `float` e usa `round()` (padrão binário / metade para par).

---

## DEF-09 — Data "hoje" usa UTC em vez de `America/Recife`

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 / RN08 / RF02 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens.py::test_data_partida_hoje_fuso_america_recife` |

**Pré-condições:** `app.relogio.agora_utc()` retornando `2026-12-19T01:00:00+00:00` (que equivale a `2026-12-18 22:00:00` em `America/Recife`, UTC-3).

**Passos para reproduzir:** executar `POST /api/v1/viagens` com `data_partida: "2026-12-18"` enquanto o instante atual é `2026-12-19T01:00:00Z`.

**Resultado esperado:** `201` (em `America/Recife`, ainda é `2026-12-18`).

**Resultado obtido:** `422` com `{"erros": [{"campo": "data_partida", "mensagem": "A data de partida não pode estar no passado"}]}`.

**Evidência:** TestClient retornou `(422, {'erros': [{'campo': 'data_partida', 'mensagem': 'A data de partida não pode estar no passado'}]})`.

**Justificativa da severidade e da prioridade:** bloqueia agendamentos para o mesmo dia durante 3 horas todas as noites (21h00 às 23h59 BRT) e desloca em 1 dia o limite máximo de 90 dias.

**Causa provável:** `app/regras.py:63` — `hoje = relogio.agora_utc().date()` não converte para `ZoneInfo(config.FUSO_HORARIO)`.

---

## DEF-10 — Data de partida em `hoje + 90 dias` é rejeitada

| Campo | Valor |
|---|---|
| Regra violada | RN08 / RF02 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens.py::test_data_partida_hoje_mais_90_aceita` |

**Pré-condições:** `app.relogio.agora_utc()` fixado em `2026-12-18T12:00:00Z`.

**Passos para reproduzir:** enviar `POST /api/v1/viagens` com `"data_partida": "2027-03-18"` (`2026-12-18 + 90 dias`).

**Resultado esperado:** `201` (`RN08`: "a no máximo 90 dias de hoje, inclusive").

**Resultado obtido:** `422` com `{"erros": [{"campo": "data_partida", "mensagem": "A partida deve ocorrer em até 90 dias"}]}`.

**Evidência:** TestClient retornou `(422, {'erros': [{'campo': 'data_partida', 'mensagem': 'A partida deve ocorrer em até 90 dias'}]})`.

**Justificativa da severidade e da prioridade:** erro de borda (*off-by-one*) que reduz a janela contratada de 90 para 89 dias.

**Causa provável:** `app/regras.py:66` — usa `>=` em vez de `>`.

---

## DEF-11 — Cancelamento de viagem `EM_TRANSITO` é permitido

| Campo | Valor |
|---|---|
| Regra violada | RN09 / RF05 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status_e_conflitos.py::test_cancelar_viagem_em_transito_rejeitado` |

**Pré-condições:** viagem criada e transicionada para `EM_TRANSITO`.

**Passos para reproduzir**
```bash
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status -H "Content-Type: application/json" -d '{"status":"CANCELADA"}'
```

**Resultado esperado:** `409` no formato padrão `{"erros": [...]}` (`RN09`: "Só viagens `AGENDADA` podem ser canceladas").

**Resultado obtido:** `200` com `"status": "CANCELADA"`.

**Evidência:** TestClient retornou `(200, 'CANCELADA')`.

**Justificativa da severidade e da prioridade:** corrompe o ciclo de vida operacional e permite cancelar viagens com carga já na estrada, liberando inclusive o motorista indevidamente.

**Causa provável:** `app/regras.py:10` — `TRANSICOES[StatusViagem.EM_TRANSITO]` inclui `StatusViagem.CANCELADA`.

---

## DEF-12 — Conflito de motorista ignora viagens em `EM_TRANSITO`

| Campo | Valor |
|---|---|
| Regra violada | RN10 / RF02 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status_e_conflitos.py::test_conflito_motorista_em_transito` |

**Pré-condições:** motorista com viagem ativa na data `2026-12-25` já em status `EM_TRANSITO`.

**Passos para reproduzir:** enviar novo `POST /api/v1/viagens` com o mesmo `motorista_cpf` e `data_partida: "2026-12-25"`.

**Resultado esperado:** `409` no formato padrão `{"erros": [...]}` (`RN10`: viagens ativas são `AGENDADA` ou `EM_TRANSITO`).

**Resultado obtido:** `201` com segunda viagem `AGENDADA` criada para o mesmo motorista na mesma data.

**Evidência:** TestClient retornou `(201, 'AGENDADA')`.

**Justificativa da severidade e da prioridade:** permite dupla alocação de motorista em operação real, gerando inconsistência grave de escala e rastreamento.

**Causa provável:** `app/regras.py:15` — `STATUS_ATIVOS = {StatusViagem.AGENDADA}` omite `StatusViagem.EM_TRANSITO`.

---

## DEF-13 — Carga perigosa é aceita sem MOPP quando omitido ou `null`

| Campo | Valor |
|---|---|
| Regra violada | RN11 / RF02 |
| Severidade | Crítica |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_viagens.py::test_carga_perigosa_sem_mopp_omitido` e `tests/test_viagens.py::test_carga_perigosa_mopp_nulo` |

**Pré-condições:** nenhuma.

**Passos para reproduzir**
```bash
curl -s -X POST http://127.0.0.1:8000/api/v1/viagens -H "Content-Type: application/json" -d '{
  "tipo_veiculo":"TRUCK","distancia_km":100,"peso_carga_kg":8000,"carga_perigosa":true,
  "placa":"ABC1234","motorista_nome":"Joao Silva","motorista_cpf":"529.982.247-25",
  "origem":"Recife","destino":"Natal","data_partida":"2026-12-25"
}'
```

**Resultado esperado:** `422` com erro no campo `motorista_mopp` (`RN11`: exige `motorista_mopp = true`; padrão ao omitir é `false`).

**Resultado obtido:** `201` com `"carga_perigosa": true` e `"motorista_mopp": false` gravados!

**Evidência:** TestClient retornou `(201, False, True)` tanto com `motorista_mopp` omitido quanto com `"motorista_mopp": null`.

**Justificativa da severidade e da prioridade:** falha grave de segurança e conformidade regulatória — basta omitir o campo para despachar carga perigosa com motorista não habilitado.

**Causa provável:** `app/modelos.py:29` (`Optional[bool] = None`) combinado com `app/regras.py:69` (`dados.motorista_mopp is False`, que falha para `None`) e `app/main.py:73` (`bool(None) -> False`).

---

## DEF-14 — Filtro por `placa` em `GET /api/v1/viagens` não normaliza conforme `RN01`

| Campo | Valor |
|---|---|
| Regra violada | RF04 / RN01 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem_e_erros.py::test_listar_viagens_filtro_placa_normalizada` |

**Pré-condições:** viagem cadastrada com `placa: "ABC-1234"` (armazenada como `"ABC1234"`).

**Passos para reproduzir**
```bash
curl -s "http://127.0.0.1:8000/api/v1/viagens?placa=abc-1234"
curl -s "http://127.0.0.1:8000/api/v1/viagens?placa=ABC-1234"
```

**Resultado esperado:** `200` com `total_itens: 1` em ambos os casos.

**Resultado obtido:** `200` com `total_itens: 0` em ambos os casos.

**Evidência:** TestClient retornou `('lower=', 0, 'hifen=', 0, ...)`.

**Justificativa da severidade e da prioridade:** quebra a consulta por placa sempre que o usuário informa hífen ou minúsculas (mesmo copiando o valor que enviou no cadastro).

**Causa provável:** `app/main.py:107-108` — compara `v["placa"] == placa` sem chamar `normalizar_placa(placa)`.

---

## DEF-15 — `total_paginas` usa divisão inteira (`//`) em vez de teto

| Campo | Valor |
|---|---|
| Regra violada | RF04 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem_e_erros.py::test_listar_viagens_paginacao_teto` |

**Pré-condições:** 1 viagem cadastrada (ou 23 viagens, como no exemplo da própria especificação).

**Passos para reproduzir**
```bash
curl -s "http://127.0.0.1:8000/api/v1/viagens?pagina=1&tamanho=10"
```

**Resultado esperado:** `total_paginas: 1` para 1 item (e `3` para 23 itens, conforme `RF04`).

**Resultado obtido:** `total_paginas: 0` para 1 item.

**Evidência:** TestClient retornou `tot_pag_1_item=0` com `total_itens=1` e `tamanho=10`.

**Justificativa da severidade e da prioridade:** clientes paginados podem ocultar registros ou encerrar a navegação antes da última página (ex.: 1–9 viagens informam 0 páginas!).

**Causa provável:** `app/main.py:118` — usa `total // tamanho` em vez de `math.ceil(total / tamanho)`.

---

## DEF-16 — Respostas `404` violam formato padrão `{"erros": [...]}`

| Campo | Valor |
|---|---|
| Regra violada | Seção 2 / RF03 / RF05 |
| Severidade | Média |
| Prioridade | Média |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_listagem_e_erros.py::test_obter_viagem_inexistente` e `tests/test_status_e_conflitos.py::test_alterar_status_viagem_inexistente` |

**Pré-condições:** nenhuma viagem com `id=999`.

**Passos para reproduzir**
```bash
curl -s http://127.0.0.1:8000/api/v1/viagens/999
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/999/status -H "Content-Type: application/json" -d '{"status":"EM_TRANSITO"}'
```

**Resultado esperado:** `404` com corpo `{"erros": [{"campo": "<nome>", "mensagem": "<texto>"}]}` (`Seção 2`).

**Resultado obtido:** `404` com corpo `{"detail": "Viagem não encontrada"}`.

**Evidência:** TestClient retornou `(404, {'detail': 'Viagem não encontrada'})` em ambos os endpoints.

**Justificativa da severidade e da prioridade:** quebra consumidores da API que tratam erros pelo contrato unificado `erros[]`.

**Causa provável:** `app/main.py:93` e `app/main.py:126` — levantam `HTTPException` padrão do FastAPI sem handler customizado.

---

## DEF-17 — `PATCH /status` com status inexistente retorna HTTP `500` em vez de `422`

| Campo | Valor |
|---|---|
| Regra violada | RF05 / Seção 2 |
| Severidade | Alta |
| Prioridade | Alta |
| Versão | 1.3.0 |
| Teste que detecta | `tests/test_status_e_conflitos.py::test_alterar_status_inexistente_retorna_422` |

**Pré-condições:** viagem criada com `id=1`.

**Passos para reproduzir**
```bash
curl -s -X PATCH http://127.0.0.1:8000/api/v1/viagens/1/status -H "Content-Type: application/json" -d '{"status":"INEXISTENTE"}'
```

**Resultado esperado:** `422` no formato padrão `{"erros": [{"campo": "status", "mensagem": "..."}]}` (`RF05`).

**Resultado obtido:** `500 Internal Server Error` (exceção `KeyError` não tratada).

**Evidência:** TestClient (com `raise_server_exceptions=False`) retornou `(500, 'Internal Server Error')`.

**Justificativa da severidade e da prioridade:** erro de entrada do cliente derruba a requisição com erro interno do servidor, poluindo monitoramento/alertas e quebrando o contrato HTTP da API.

**Causa provável:** `app/main.py:127` — `StatusViagem[entrada.status]` sem `try/except KeyError` nem tipagem Pydantic com `StatusViagem`.
