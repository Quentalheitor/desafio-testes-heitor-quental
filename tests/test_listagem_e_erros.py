"""Testes de consulta (RF03), listagem/paginação/filtros (RF04), reset (RF06) e erros padrão."""
from datetime import date, timedelta

import pytest


def test_reset_limpa_repositorio(client, relogio_fixo, viagem_base):
    """CT-002 — RF06: POST /api/v1/_teste/reset retorna 204 e apaga viagens existentes."""
    criada = client.post("/api/v1/viagens", json=viagem_base)
    assert criada.status_code == 201

    reset = client.post("/api/v1/_teste/reset")
    assert reset.status_code == 204

    listagem = client.get("/api/v1/viagens")
    assert listagem.status_code == 200
    assert listagem.json()["total_itens"] == 0
    assert listagem.json()["itens"] == []


def test_obter_viagem_existente(client, relogio_fixo, viagem_base):
    """CT-046 — RF03: consulta por ID existente retorna 200 com dados da viagem."""
    criada = client.post("/api/v1/viagens", json=viagem_base)
    assert criada.status_code == 201
    viagem_id = criada.json()["id"]

    r = client.get(f"/api/v1/viagens/{viagem_id}")
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["id"] == viagem_id
    assert corpo["placa"] == "ABC1234"
    assert corpo["status"] == "AGENDADA"


@pytest.mark.xfail(reason="DEF-16: 404 em GET /viagens/{id} retorna {'detail': ...} fora do padrão erros")
def test_obter_viagem_inexistente(client):
    """CT-047 — RF03/Seção 2: 404 deve seguir formato {"erros": [{"campo": ..., "mensagem": ...}]}."""
    r = client.get("/api/v1/viagens/999")
    assert r.status_code == 404
    corpo = r.json()
    assert "erros" in corpo
    assert isinstance(corpo["erros"], list) and len(corpo["erros"]) >= 1
    assert "campo" in corpo["erros"][0] and "mensagem" in corpo["erros"][0]


@pytest.mark.xfail(reason="DEF-14: filtro por placa não normaliza conforme RN01")
def test_listar_viagens_filtro_placa_normalizada(client, relogio_fixo, viagem_base):
    """CT-048 — RF04/RN01: filtro placa='abc-1234' deve encontrar viagem 'ABC1234'."""
    criada = client.post("/api/v1/viagens", json={**viagem_base, "placa": "ABC-1234"})
    assert criada.status_code == 201

    r = client.get("/api/v1/viagens", params={"placa": "abc-1234"})
    assert r.status_code == 200
    assert r.json()["total_itens"] == 1


@pytest.mark.xfail(reason="DEF-15: total_paginas usa divisão inteira (//) em vez de teto")
def test_listar_viagens_paginacao_teto(client, relogio_fixo, viagem_base):
    """CT-049 — RF04: 23 viagens com tamanho=10 devem produzir total_paginas=3."""
    base_data = date(2026, 12, 18)
    for i in range(23):
        resp = client.post("/api/v1/viagens", json={
            **viagem_base,
            "data_partida": (base_data + timedelta(days=i)).isoformat(),
        })
        assert resp.status_code == 201

    r = client.get("/api/v1/viagens", params={"pagina": 1, "tamanho": 10})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total_itens"] == 23
    assert corpo["total_paginas"] == 3
    assert len(corpo["itens"]) == 10


def test_listar_viagens_ordenacao(client, relogio_fixo, viagem_base):
    """CT-050 — RF04: ordenação por data_partida crescente e empate por id crescente."""
    v1 = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-12-28"})
    v2 = client.post("/api/v1/viagens", json={
        **viagem_base,
        "motorista_cpf": "111.444.777-35",
        "data_partida": "2026-12-25",
    })
    v3 = client.post("/api/v1/viagens", json={
        **viagem_base,
        "motorista_cpf": "234.567.890-92",
        "data_partida": "2026-12-25",
    })
    assert v1.status_code == v2.status_code == v3.status_code == 201

    r = client.get("/api/v1/viagens")
    assert r.status_code == 200
    ids = [item["id"] for item in r.json()["itens"]]
    assert ids == [v2.json()["id"], v3.json()["id"], v1.json()["id"]]


def test_listar_viagens_status_invalido(client):
    """CT-051 — RF04: filtro status inexistente deve retornar 422 no formato padrão erros."""
    r = client.get("/api/v1/viagens", params={"status": "INVALIDO"})
    assert r.status_code == 422
    corpo = r.json()
    assert "erros" in corpo and len(corpo["erros"]) >= 1


def test_listar_viagens_filtro_status_valido(client, relogio_fixo, viagem_base):
    """Complementar RF04: filtro por status válido retorna apenas viagens naquele status."""
    v1 = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-12-25"})
    v2 = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-12-26"})
    assert v1.status_code == v2.status_code == 201
    vid = v1.json()["id"]
    assert client.patch(f"/api/v1/viagens/{vid}/status", json={"status": "EM_TRANSITO"}).status_code == 200

    r = client.get("/api/v1/viagens", params={"status": "EM_TRANSITO"})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["total_itens"] == 1
    assert len(corpo["itens"]) == 1
    assert corpo["itens"][0]["id"] == vid
    assert corpo["itens"][0]["status"] == "EM_TRANSITO"


def test_listar_viagens_pagina_alem_do_total(client, relogio_fixo, viagem_base):
    """Complementar RF04/AMB-06: página além do total retorna 200 com itens vazios."""
    assert client.post("/api/v1/viagens", json=viagem_base).status_code == 201

    r = client.get("/api/v1/viagens", params={"pagina": 5, "tamanho": 10})
    assert r.status_code == 200
    corpo = r.json()
    assert corpo["itens"] == []
    assert corpo["total_itens"] == 1
    assert corpo["pagina"] == 5
