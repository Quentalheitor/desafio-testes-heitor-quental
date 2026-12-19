"""Testes de cotação (RF01), capacidade (RN04), distância (RN05), frete (RN06) e pedágio (RN07)."""
import pytest


def test_peso_zero_rejeitado(client):
    """CT-005 — RN04: peso da carga deve ser maior que zero."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 100,
        "peso_carga_kg": 0,
    })
    assert r.status_code == 422
    assert any(e["campo"] == "peso_carga_kg" for e in r.json()["erros"])


def test_peso_minimo_aceito(client):
    """CT-006 — RN04: menor peso inteiro positivo (1 kg) deve ser aceito."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 100,
        "peso_carga_kg": 1,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "750.00"  # 4,90 * 100 + 260,00


@pytest.mark.xfail(reason="DEF-04: peso no limite exato da capacidade máxima é rejeitado")
def test_peso_igual_a_carga_maxima_e_aceito(client):
    """CT-007 — RN04: peso igual à carga máxima do veículo deve ser aceito."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 100,
        "peso_carga_kg": 33000,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "750.00"


def test_peso_acima_da_carga_maxima_rejeitado(client):
    """CT-008 — RN04: peso acima da carga máxima deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 100,
        "peso_carga_kg": 33001,
    })
    assert r.status_code == 422
    assert any(e["campo"] == "peso_carga_kg" for e in r.json()["erros"])


@pytest.mark.xfail(reason="DEF-05: EIXOS_PEDAGIO['BITREM'] está 6 em vez de 7")
def test_pedagio_bitrem_usa_7_eixos(client):
    """CT-009 — RN04/RN07: pedágio de BITREM deve considerar 7 eixos."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "BITREM",
        "distancia_km": 100,
        "peso_carga_kg": 10000,
        "pracas_pedagio": 1,
    })
    assert r.status_code == 200
    corpo = r.json()
    # RN06: 6,20 * 100 + 340,00 = 960,00 | RN07: 7,40 * 7 * 1 = 51,80
    assert corpo["frete_minimo"] == "960.00"
    assert corpo["pedagio"] == "51.80"
    assert corpo["valor_total"] == "1011.80"


def test_distancia_abaixo_do_minimo(client):
    """CT-010 — RN05: distância abaixo de 1 km deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 0.9,
        "peso_carga_kg": 100,
    })
    assert r.status_code == 422
    assert any(e["campo"] == "distancia_km" for e in r.json()["erros"])


def test_distancia_minima_aceita(client):
    """CT-011 — RN05: distância exata de 1 km deve ser aceita."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 1,
        "peso_carga_kg": 100,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "82.10"  # 2,10 * 1 + 80,00


def test_distancia_maxima_aceita(client):
    """CT-012 — RN05/RN06: distância exata de 3000 km deve ser aceita com desconto de 10%."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 3000,
        "peso_carga_kg": 100,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "5742.00"  # (2,10 * 3000 + 80,00) * 0,90


def test_distancia_acima_do_maximo(client):
    """CT-013 — RN05: distância acima de 3000 km deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 3000.1,
        "peso_carga_kg": 100,
    })
    assert r.status_code == 422
    assert any(e["campo"] == "distancia_km" for e in r.json()["erros"])


def test_distancia_duas_casas_decimais(client):
    """CT-014 — RN05: distância com mais de uma casa decimal deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10.55,
        "peso_carga_kg": 100,
    })
    assert r.status_code == 422
    assert any(e["campo"] == "distancia_km" for e in r.json()["erros"])


@pytest.mark.xfail(reason="DEF-06: adicional de carga perigosa incide sobre carga e descarga")
def test_carga_perigosa_incide_apenas_sobre_distancia(client):
    """CT-015 — RN06: adicional de 20% incide apenas sobre o componente de distância."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 100,
        "peso_carga_kg": 10000,
        "carga_perigosa": True,
    })
    assert r.status_code == 200
    corpo = r.json()
    # RN06: 4,90 * 100 * 1,20 + 260,00 = 848,00
    assert corpo["frete_minimo"] == "848.00"
    assert corpo["pedagio"] == "0.00"
    assert corpo["valor_total"] == "848.00"


def test_desconto_nao_aplicado_abaixo_1000km(client):
    """CT-016 — RN06: viagem de 999,9 km não recebe desconto de 10%."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "TRUCK",
        "distancia_km": 999.9,
        "peso_carga_kg": 5000,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "3679.65"  # 3,50 * 999,9 + 180,00


@pytest.mark.xfail(reason="DEF-07: desconto de 10% não é aplicado em exatamente 1000 km")
def test_desconto_aplicado_exatamente_em_1000km(client):
    """CT-017 — RN06: viagens a partir de 1000 km (inclusive) recebem 10% de desconto."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "TRUCK",
        "distancia_km": 1000,
        "peso_carga_kg": 5000,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "3312.00"  # (3,50 * 1000 + 180,00) * 0,90


@pytest.mark.xfail(reason="DEF-06 e DEF-07: carga perigosa e fronteira de 1000 km incorretas")
def test_carga_perigosa_com_desconto_1000km(client):
    """CT-018 — RN06: combinação de carga perigosa com exatamente 1000 km."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "CARRETA",
        "distancia_km": 1000,
        "peso_carga_kg": 10000,
        "carga_perigosa": True,
    })
    assert r.status_code == 200
    # RN06: (4,90 * 1000 * 1,20 + 260,00) * 0,90 = 5526,00
    assert r.json()["frete_minimo"] == "5526.00"


@pytest.mark.xfail(reason="DEF-08: cálculo usa float/round() em vez de Decimal ROUND_HALF_UP")
def test_arredondamento_meio_para_cima(client):
    """CT-019 — RN06: 1976,175 deve arredondar meio para cima (1976,18)."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 1007.5,
        "peso_carga_kg": 1000,
    })
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "1976.18"


def test_pracas_pedagio_negativo(client):
    """CT-020 — RF01/RN07: número negativo de praças deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": 100,
        "pracas_pedagio": -1,
    })
    assert r.status_code == 422
    assert any(e["campo"] == "pracas_pedagio" for e in r.json()["erros"])


def test_pracas_pedagio_maximo_50(client):
    """CT-021 — RF01/RN07: limite exato de 50 praças deve ser aceito."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": 100,
        "pracas_pedagio": 50,
    })
    assert r.status_code == 200
    assert r.json()["pedagio"] == "740.00"  # 7,40 * 2 * 50


def test_pracas_pedagio_acima_50(client):
    """CT-022 — RF01/RN07: acima de 50 praças deve retornar 422."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "VUC",
        "distancia_km": 10,
        "peso_carga_kg": 100,
        "pracas_pedagio": 51,
    })
    assert r.status_code == 422
    assert any(e["campo"] == "pracas_pedagio" for e in r.json()["erros"])


def test_cotacao_nao_cria_viagem(client):
    """CT-023 — RF01: cotação não deve alterar o repositório de viagens."""
    r = client.post("/api/v1/cotacoes", json={
        "tipo_veiculo": "TRUCK",
        "distancia_km": 100,
        "peso_carga_kg": 5000,
    })
    assert r.status_code == 200
    listagem = client.get("/api/v1/viagens")
    assert listagem.status_code == 200
    assert listagem.json()["total_itens"] == 0
