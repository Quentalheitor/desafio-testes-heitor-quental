# Revisão dos testes gerados por IA (`revisao_ia/test_gerado_por_ia.py`)

> Revisão baseada na execução real de `pytest revisao_ia -v` (8/8 passando) e na verificação direta contra `docs/ESPECIFICACAO.md` e `app/`.
> O arquivo original `revisao_ia/test_gerado_por_ia.py` **não foi alterado**.

## Visão geral dos problemas estruturais

- **Isolamento global ausente (linhas 15):** cria `client = TestClient(app)` no escopo de módulo e **nunca** chama `repositorio.limpar()` nem `POST /api/v1/_teste/reset`. Os testes compartilham memória e dependem da ordem de execução.
- **Não determinismo temporal (linha 26):** `VIAGEM_BASE["data_partida"]` calcula `date.today() + timedelta(days=10)` no momento de importação do módulo, usando o relógio real da máquina (e não `app.relogio.agora_utc()` com fuso `America/Recife`).
- **Efeito colateral de falsa segurança:** os 8 testes passam no estado atual da v1.3, embora existam defeitos críticos justamente nas regras que alegam testar (`RN02`, `RN06`, `RN09`).

---

## Revisão teste a teste

### 1. `test_frete_carreta_carga_perigosa` (linhas 30–35)
- **Decisão:** **ALTERAR** (e marcar com `xfail` até correção de `DEF-06`).
- **Problemas encontrados:**
  - **Oráculo incorreto:** afirma `frete_minimo == "900.00"`. Segundo `RN06`, o acréscimo de 20% incide **apenas sobre o componente de distância**: `4,90 × 100 × 1,20 + 260,00 = 848,00`. O teste consolidou o comportamento bugado (`DEF-06`) como esperado.
  - **Asserções incompletas:** não verifica `pedagio` (`"0.00"`) nem `valor_total` (`"848.00"`).
  - **Isolamento:** usa `client` global em vez de fixture.
- **Proposta corrigida:**
```python
@pytest.mark.xfail(reason="DEF-06: adicional de carga perigosa incide sobre carga e descarga")
def test_frete_carreta_carga_perigosa(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 100,
        "peso_carga_kg": 10000,
        "carga_perigosa": True,
    })
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["frete_minimo"] == "848.00"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "848.00"
```

### 2. `test_criar_viagem` (linhas 38–40)
- **Decisão:** **ALTERAR**.
- **Problemas encontrados:**
  - **Asserção extremamente fraca:** `assert r.status_code in (200, 201, 422)` aceita quase qualquer resposta — inclusive falha de validação (`422`) ou código incorreto (`200`) em vez de `201`.
  - **Não verifica contrato da resposta:** não checa `id`, `status == "AGENDADA"`, normalização de `motorista_cpf` (`"52998224725"`), valores financeiros nem `criada_em`.
  - **Isolamento e determinismo:** depende de `client` global e `date.today()` no import.
- **Proposta corrigida:**
```python
def test_criar_viagem(client, relogio_fixo, viagem_base):
    r = client.post("/api/v1/viagens", json=viagem_base)
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["id"] == 1
    assert corpo["status"] == "AGENDADA"
    assert corpo["motorista_cpf"] == "52998224725"
    assert corpo["placa"] == "QWE4R56"
    assert corpo["frete_minimo"] == "2710.00"  # 4.90*500 + 260.00
    assert corpo["valor_total"] == "2710.00"
    assert "criada_em" in corpo
```

### 3. `test_listar_viagens_retorna_a_viagem_criada` (linhas 43–46)
- **Decisão:** **ALTERAR**.
- **Problemas encontrados:**
  - **Acoplamento entre testes (estado global):** não cria nenhuma viagem própria; só passa porque `test_criar_viagem` executou antes na mesma sessão sem reset. Executado isoladamente (`pytest -k listar`), **falha** com `total_itens == 0`.
  - **Asserções incompletas:** não verifica o conteúdo de `itens`, `pagina`, `tamanho` nem `total_paginas` (o que inclusive esconde `DEF-15`: `1 // 10 == 0`).
- **Proposta corrigida:**
```python
@pytest.mark.xfail(reason="DEF-15: total_paginas usa divisao inteira em vez de teto")
def test_listar_viagens_retorna_a_viagem_criada(client, relogio_fixo, viagem_base):
    criada = client.post("/api/v1/viagens", json=viagem_base)
    assert criada.status_code == 201
    viagem_id = criada.json()["id"]

    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total_itens"] == 1
    assert corpo["total_paginas"] == 1
    assert corpo["itens"][0]["id"] == viagem_id
```

### 4. `test_cancelar_viagem_em_transito` (linhas 49–54)
- **Decisão:** **ALTERAR** (e marcar com `xfail` até correção de `DEF-11`).
- **Problemas encontrados:**
  - **Oráculo invertido:** exige `200` e `status == "CANCELADA"`, mas `RN09` determina explicitamente que **apenas viagens `AGENDADA` podem ser canceladas**; cancelar `EM_TRANSITO` deve retornar **`409`**.
  - **Pré-condição não verificada:** não faz `assert` na criação da viagem nem na transição para `EM_TRANSITO` (linhas 50–51).
  - **Isolamento e determinismo:** usa `client` global e `date.today()`.
- **Proposta corrigida:**
```python
@pytest.mark.xfail(reason="DEF-11: viagem EM_TRANSITO nao deve poder ser cancelada")
def test_cancelar_viagem_em_transito_rejeitado(client, relogio_fixo, viagem_base):
    criada = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": "111.444.777-35"})
    assert criada.status_code == 201
    vid = criada.json()["id"]

    em_transito = client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "EM_TRANSITO"})
    assert em_transito.status_code == 200

    r = client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "CANCELADA"})
    assert r.status_code == 409
    assert len(r.json()["erros"]) >= 1
```

### 5. `test_placas_validas` (linhas 57–65)
- **Decisão:** **ALTERAR** (reescrever completamente; do jeito atual deve ser removido).
- **Problemas encontrados:**
  - **Não testa o que promete:** chama `POST /api/v1/cotacoes`, endpoint que sequer recebe `placa`, e **não passa** a variável `placa` no JSON.
  - **Engole falhas:** `try ... except AssertionError: pass` garante que o teste sempre passe mesmo quando a asserção falha.
  - **Dado de teste errado na própria lista:** `"AB12345"` é uma placa **inválida** segundo `RN01` (apenas 2 letras).
  - **Não verifica normalização:** não valida que `"abc1d23"` é armazenada como `"ABC1D23"` (o que detectaria `DEF-01`).
- **Proposta corrigida:** parametrizar no endpoint `POST /api/v1/viagens`, separando casos válidos (com verificação de normalização) e inválidos (`422`), sem `try/except`:
```python
@pytest.mark.parametrize("placa,esperada", [
    ("ABC1234", "ABC1234"),
    ("ABC1D23", "ABC1D23"),
    pytest.param("abc1d23", "ABC1D23", marks=pytest.mark.xfail(reason="DEF-01: placa minuscula rejeitada")),
])
def test_placas_validas_normalizadas(client, relogio_fixo, viagem_base, placa, esperada):
    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": placa})
    assert r.status_code == 201
    assert r.json()["placa"] == esperada

def test_placa_invalida_rejeitada(client, relogio_fixo, viagem_base):
    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": "AB12345"})
    assert r.status_code == 422
    assert any(e["campo"] == "placa" for e in r.json()["erros"])
```

### 6. `test_cpf_valido_e_aceito` (linhas 68–71)
- **Decisão:** **REMOVER** (e substituir por teste real sem mock da regra sob teste).
- **Problemas encontrados:**
  - **Mock indevido da unidade sob teste:** faz `patch("app.regras.cpf_valido", return_value=True)`, anulando exatamente a regra que pretende testar (mascararia `DEF-02` e `DEF-03`).
  - **Dado contraditório:** `"123.456.789-00"` é na realidade um CPF **inválido**!
  - **Asserção fraca:** `assert r.status_code != 422 or "motorista_cpf" not in str(r.json())` aceitaria até `500` ou `409`.
- **Proposta corrigida:** remover o mock e testar CPFs reais de teste (incluindo resto 10 → `0`, como `390.533.447-05` / `10000000108`), esperando `201` e `motorista_cpf` só com dígitos:
```python
def test_cpf_valido_e_aceito(client, relogio_fixo, viagem_base):
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": "529.982.247-25"})
    assert r.status_code == 201
    assert r.json()["motorista_cpf"] == "52998224725"
```

### 7. `test_peso_maximo_carreta` (linhas 74–78)
- **Decisão:** **ALTERAR**.
- **Problemas encontrados:**
  - **Data fixa que expira:** usa `"data_partida": "2026-12-20"`. Em `2026-12-18` (hoje) ainda é válida, mas após `2026-12-20` passará a gerar `422` por *data no passado* em vez de *peso acima do máximo* (falso positivo temporal!).
  - **Asserção mascarando defeito real (`DEF-03`):** o CPF `"390.533.447-05"` é válido (`r1=10 → d1=0`, `r2=5 → d2=5`), e a API devolve **dois erros**: `peso_carga_kg` **e** `motorista_cpf`. Como o teste checa apenas `status_code == 422`, mascara `DEF-03`.
  - **Nome enganoso:** deveria testar também o limite exato aceito (`33000`, que detectaria `DEF-04`).
- **Proposta corrigida:**
```python
def test_peso_acima_do_maximo_carreta(client, relogio_fixo, viagem_base):
    r = client.post("/api/v1/viagens", json={**viagem_base, "peso_carga_kg": 33001})
    assert r.status_code == 422
    erros = r.json()["erros"]
    assert len(erros) == 1
    assert erros[0]["campo"] == "peso_carga_kg"
```

### 8. `test_tipo_veiculo_invalido` (linhas 81–86)
- **Decisão:** **ALTERAR** (pequenos ajustes; única lógica de oráculo correta entre os 8 testes).
- **Problemas encontrados:**
  - **Isolamento:** usa `client` global em vez da fixture `client`.
  - **Asserção levemente frágil:** `erros[0]["campo"]` depende da ordem dos erros; mais seguro usar `any(...)` e verificar que `mensagem` não está vazia e `len(erros) == 1`.
- **Proposta corrigida:**
```python
def test_tipo_veiculo_invalido(client):
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CAMINHONETE", "distancia_km": 10, "peso_carga_kg": 100,
    })
    assert r.status_code == 422
    erros = r.json()["erros"]
    assert len(erros) == 1
    assert erros[0]["campo"] == "tipo_veiculo"
    assert erros[0]["mensagem"]
```

---

## Quadro resumo

| Teste | Decisão | Principal problema |
|---|---|---|
| `test_frete_carreta_carga_perigosa` | Alterar (`xfail`) | Oráculo incorreto (`900.00` em vez de `848.00`; mascara `DEF-06`) |
| `test_criar_viagem` | Alterar | Asserção fraca `in (200, 201, 422)` e `date.today()` |
| `test_listar_viagens_retorna_a_viagem_criada` | Alterar (`xfail`) | Depende de estado de teste anterior; não checa `total_paginas` (`DEF-15`) |
| `test_cancelar_viagem_em_transito` | Alterar (`xfail`) | Oráculo invertido (`200` em vez de `409`; mascara `DEF-11`) |
| `test_placas_validas` | Alterar (reescrever) | Endpoint errado, sem `placa`, `except AssertionError: pass`, placa inválida na lista |
| `test_cpf_valido_e_aceito` | Remover e substituir | Mock de `cpf_valido` + CPF inválido + asserção fraca |
| `test_peso_maximo_carreta` | Alterar | Data fixa expirável (`2026-12-20`) e `422` genérico mascarando `DEF-03` |
| `test_tipo_veiculo_invalido` | Alterar (leve) | `client` global e checagem rígida de índice `erros[0]` |

## Cobertura equivalente já existente em `tests/` (sem duplicação indevida)

As correções propostas acima já estão contempladas na suíte principal `tests/`, evitando testes duplicados com o mesmo objetivo:

- `test_frete_carreta_carga_perigosa` → `tests/test_cotacoes.py::test_carga_perigosa_incide_apenas_sobre_distancia` (`CT-015`, `xfail` `DEF-06`).
- `test_criar_viagem` → `tests/test_viagens.py::test_placa_antiga_com_hifen_normalizada` e `tests/test_viagens.py::test_cpf_valido_com_pontuacao_normalizado` (`CT-024`, `CT-028`).
- `test_listar_viagens_retorna_a_viagem_criada` → `tests/test_listagem_e_erros.py::test_listar_viagens_paginacao_teto` e `test_listar_viagens_ordenacao` (`CT-049`, `CT-050`, `xfail` `DEF-15`).
- `test_cancelar_viagem_em_transito` → `tests/test_status_e_conflitos.py::test_cancelar_viagem_em_transito_rejeitado` (`CT-054`, `xfail` `DEF-11`).
- `test_placas_validas` → `tests/test_viagens.py::test_placa_mercosul_minuscula_normalizada`, `test_placa_antiga_minuscula_normalizada` e `test_placa_invalida_rejeitada` (`CT-025`–`CT-027`, `xfail` `DEF-01`).
- `test_cpf_valido_e_aceito` → `tests/test_viagens.py::test_cpf_valido_com_pontuacao_normalizado`, `test_cpf_digitos_iguais_rejeitado` e `test_cpf_valido_com_resto_10_aceito` (`CT-028`–`CT-030`, `xfail` `DEF-02`/`DEF-03`).
- `test_peso_maximo_carreta` → `tests/test_cotacoes.py::test_peso_igual_a_carga_maxima_e_aceito` e `test_peso_acima_da_carga_maxima_rejeitado` (`CT-007`, `CT-008`, `xfail` `DEF-04`).
- `test_tipo_veiculo_invalido` → `tests/test_exemplo.py::test_tipo_de_veiculo_inexistente` (`CT-004`).
