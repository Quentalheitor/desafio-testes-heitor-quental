"""Testes de agendamento (RF02), placa (RN01), CPF (RN02), texto (RN03), data (RN08) e MOPP (RN11)."""
from datetime import datetime, timezone

import pytest

from app import relogio


def test_placa_antiga_com_hifen_normalizada(client, relogio_fixo, viagem_base):
    """CT-024 — RN01: placa antiga com hífen é normalizada removendo hífen."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": "ABC-1234"})
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["placa"] == "ABC1234"
    assert corpo["status"] == "AGENDADA"
    assert "criada_em" in corpo


@pytest.mark.xfail(reason="DEF-01: normalizar_placa não converte letras para maiúsculas")
def test_placa_mercosul_minuscula_normalizada(client, relogio_fixo, viagem_base):
    """CT-025 — RN01: placa Mercosul em minúsculas deve ser aceita e normalizada."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": "abc1d23"})
    assert r.status_code == 201
    assert r.json()["placa"] == "ABC1D23"


@pytest.mark.xfail(reason="DEF-01: normalizar_placa não converte letras para maiúsculas")
def test_placa_antiga_minuscula_normalizada(client, relogio_fixo, viagem_base):
    """CT-026 — RN01: placa antiga em minúsculas com hífen deve ser aceita e normalizada."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": "abc-1234"})
    assert r.status_code == 201
    assert r.json()["placa"] == "ABC1234"


def test_placa_invalida_rejeitada(client, relogio_fixo, viagem_base):
    """CT-027 — RN01: placa fora dos formatos antigo e Mercosul retorna 422."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": "AB12345"})
    assert r.status_code == 422
    assert any(e["campo"] == "placa" for e in r.json()["erros"])


def test_cpf_valido_com_pontuacao_normalizado(client, relogio_fixo, viagem_base):
    """CT-028 — RN02: CPF válido com pontuação é aceito e armazenado só com dígitos."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": "529.982.247-25"})
    assert r.status_code == 201
    assert r.json()["motorista_cpf"] == "52998224725"


@pytest.mark.xfail(reason="DEF-02: cpf_valido aceita CPFs com os 11 dígitos iguais")
def test_cpf_digitos_iguais_rejeitado(client, relogio_fixo, viagem_base):
    """CT-029 — RN02: CPF com 11 dígitos iguais deve ser rejeitado com 422."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": "111.111.111-11"})
    assert r.status_code == 422
    assert any(e["campo"] == "motorista_cpf" for e in r.json()["erros"])


@pytest.mark.xfail(reason="DEF-03: _digito não converte resto 10 em 0")
@pytest.mark.parametrize("cpf", ["10000000108", "390.533.447-05"])
def test_cpf_valido_com_resto_10_aceito(client, relogio_fixo, viagem_base, cpf):
    """CT-030 — RN02: CPFs válidos cujo cálculo gera resto 10 (dígito 0) devem ser aceitos."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": cpf})
    assert r.status_code == 201


def test_cpf_digito_verificador_invalido(client, relogio_fixo, viagem_base):
    """CT-031 — RN02: CPF com dígito verificador inválido deve retornar 422."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_cpf": "529.982.247-26"})
    assert r.status_code == 422
    assert any(e["campo"] == "motorista_cpf" for e in r.json()["erros"])


def test_motorista_nome_apenas_espacos(client, relogio_fixo, viagem_base):
    """CT-032 — RN03/RF02: nome contendo apenas espaços deve retornar 422."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_nome": "   "})
    assert r.status_code == 422
    assert any(e["campo"] == "motorista_nome" for e in r.json()["erros"])


def test_motorista_nome_100_caracteres(client, relogio_fixo, viagem_base):
    """CT-033 — RN03/RF02: nome com exatamente 100 caracteres (após strip) deve ser aceito."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_nome": "A" * 100})
    assert r.status_code == 201
    assert len(r.json()["motorista_nome"]) == 100


def test_motorista_nome_101_caracteres(client, relogio_fixo, viagem_base):
    """CT-034 — RN03/RF02: nome com 101 caracteres deve retornar 422."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "motorista_nome": "A" * 101})
    assert r.status_code == 422
    assert any(e["campo"] == "motorista_nome" for e in r.json()["erros"])


def test_origem_igual_destino_case_insensitive(client, relogio_fixo, viagem_base):
    """CT-035 — RN03/RF02: origem e destino iguais (ignorando caixa e espaços) geram 422."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "origem": "  Recife ", "destino": "recife"})
    assert r.status_code == 422
    assert any(e["campo"] == "destino" for e in r.json()["erros"])


def test_origem_vazia_rejeitada(client, relogio_fixo, viagem_base):
    """CT-036 — RN03/RF02: origem vazia deve retornar 422."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "origem": "", "destino": "Natal"})
    assert r.status_code == 422
    assert any(e["campo"] == "origem" for e in r.json()["erros"])


def test_destino_vazio_rejeitado(client, relogio_fixo, viagem_base):
    """Complementar RN03/RF02: destino vazio (ou apenas espaços) deve retornar 422."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "origem": "Recife", "destino": "   "})
    assert r.status_code == 422
    assert any(e["campo"] == "destino" for e in r.json()["erros"])


def test_data_partida_no_passado(client, relogio_fixo, viagem_base):
    """CT-037 — RN08: data anterior a hoje (2026-12-17) deve retornar 422."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-12-17"})
    assert r.status_code == 422
    assert any(e["campo"] == "data_partida" for e in r.json()["erros"])


def test_data_partida_hoje_aceita(client, relogio_fixo, viagem_base):
    """CT-038 — RN08: data igual a hoje (2026-12-18) deve ser aceita."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-12-18"})
    assert r.status_code == 201
    assert r.json()["data_partida"] == "2026-12-18"


@pytest.mark.xfail(reason="DEF-10: janela de agendamento rejeita hoje + 90 dias (usa >= em vez de >)")
def test_data_partida_hoje_mais_90_aceita(client, relogio_fixo, viagem_base):
    """CT-039 — RN08: exatamente 90 dias após hoje (2027-03-18) deve ser aceito."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2027-03-18"})
    assert r.status_code == 201
    assert r.json()["data_partida"] == "2027-03-18"


def test_data_partida_hoje_mais_91_rejeitada(client, relogio_fixo, viagem_base):
    """CT-040 — RN08: 91 dias após hoje (2027-03-19) deve retornar 422."""
    r = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2027-03-19"})
    assert r.status_code == 422
    assert any(e["campo"] == "data_partida" for e in r.json()["erros"])


@pytest.mark.xfail(reason="DEF-09: validação de 'hoje' usa UTC sem converter para America/Recife")
def test_data_partida_hoje_fuso_america_recife(client, monkeypatch, viagem_base):
    """CT-041 — Seção 2/RN08: 2026-12-19 01:00 UTC ainda é 2026-12-18 22:00 em America/Recife."""
    instante = datetime(2026, 12, 19, 1, 0, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(relogio, "agora_utc", lambda: instante)

    r = client.post("/api/v1/viagens", json={**viagem_base, "data_partida": "2026-12-18"})
    assert r.status_code == 201


def test_carga_perigosa_mopp_false_rejeitada(client, relogio_fixo, viagem_base):
    """CT-042 — RN11: carga perigosa com motorista_mopp=false deve retornar 422."""
    r = client.post("/api/v1/viagens", json={
        **viagem_base,
        "carga_perigosa": True,
        "motorista_mopp": False,
    })
    assert r.status_code == 422
    assert any(e["campo"] == "motorista_mopp" for e in r.json()["erros"])


@pytest.mark.xfail(reason="DEF-13: carga perigosa é aceita quando motorista_mopp é omitido")
def test_carga_perigosa_sem_mopp_omitido(client, relogio_fixo, viagem_base):
    """CT-043 — RN11: omitir motorista_mopp com carga_perigosa=true deve retornar 422."""
    payload = {**viagem_base, "carga_perigosa": True}
    payload.pop("motorista_mopp", None)
    r = client.post("/api/v1/viagens", json=payload)
    assert r.status_code == 422
    assert any(e["campo"] == "motorista_mopp" for e in r.json()["erros"])


@pytest.mark.xfail(reason="DEF-13: carga perigosa é aceita quando motorista_mopp é null")
def test_carga_perigosa_mopp_nulo(client, relogio_fixo, viagem_base):
    """CT-044 — RN11: motorista_mopp=null com carga_perigosa=true deve retornar 422."""
    r = client.post("/api/v1/viagens", json={
        **viagem_base,
        "carga_perigosa": True,
        "motorista_mopp": None,
    })
    assert r.status_code == 422


def test_carga_perigosa_com_mopp_aceita(client, relogio_fixo, viagem_base):
    """CT-045 — RN11: carga perigosa com motorista_mopp=true deve ser aceita."""
    r = client.post("/api/v1/viagens", json={
        **viagem_base,
        "carga_perigosa": True,
        "motorista_mopp": True,
    })
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["carga_perigosa"] is True
    assert corpo["motorista_mopp"] is True
