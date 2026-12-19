"""Testes de transições de status (RF05/RN09) e disponibilidade de motorista (RN10)."""
import pytest


def _criar_viagem(client, viagem_base, **extras):
    r = client.post("/api/v1/viagens", json={**viagem_base, **extras})
    assert r.status_code == 201
    return r.json()


def test_fluxo_agendada_em_transito_entregue(client, relogio_fixo, viagem_base):
    """CT-052 — RF05/RN09: fluxo feliz AGENDADA -> EM_TRANSITO -> ENTREGUE."""
    v = _criar_viagem(client, viagem_base)
    r1 = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "EM_TRANSITO"})
    assert r1.status_code == 200
    assert r1.json()["status"] == "EM_TRANSITO"

    r2 = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "ENTREGUE"})
    assert r2.status_code == 200
    assert r2.json()["status"] == "ENTREGUE"


def test_cancelar_viagem_agendada(client, relogio_fixo, viagem_base):
    """CT-053 — RF05/RN09: viagem AGENDADA pode ser cancelada."""
    v = _criar_viagem(client, viagem_base)
    r = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "CANCELADA"})
    assert r.status_code == 200
    assert r.json()["status"] == "CANCELADA"


@pytest.mark.xfail(reason="DEF-11: viagem EM_TRANSITO permite transição para CANCELADA")
def test_cancelar_viagem_em_transito_rejeitado(client, relogio_fixo, viagem_base):
    """CT-054 — RF05/RN09: cancelar viagem EM_TRANSITO deve retornar 409."""
    v = _criar_viagem(client, viagem_base)
    r1 = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "EM_TRANSITO"})
    assert r1.status_code == 200

    r2 = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "CANCELADA"})
    assert r2.status_code == 409
    assert "erros" in r2.json() and len(r2.json()["erros"]) >= 1


@pytest.mark.parametrize("caminho_inicial,destino", [
    ([], "AGENDADA"),
    ([], "ENTREGUE"),
    (["EM_TRANSITO"], "AGENDADA"),
    (["EM_TRANSITO"], "EM_TRANSITO"),
    (["EM_TRANSITO", "ENTREGUE"], "AGENDADA"),
    (["EM_TRANSITO", "ENTREGUE"], "EM_TRANSITO"),
    (["EM_TRANSITO", "ENTREGUE"], "CANCELADA"),
    (["EM_TRANSITO", "ENTREGUE"], "ENTREGUE"),
    (["CANCELADA"], "AGENDADA"),
    (["CANCELADA"], "EM_TRANSITO"),
    (["CANCELADA"], "ENTREGUE"),
    (["CANCELADA"], "CANCELADA"),
])
def test_transicoes_proibidas_retornam_409(client, relogio_fixo, viagem_base, caminho_inicial, destino):
    """CT-055 — RF05/RN09: auto-transições, retrocessos e saídas de estados finais retornam 409."""
    v = _criar_viagem(client, viagem_base)
    for passo in caminho_inicial:
        resp = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": passo})
        assert resp.status_code == 200

    r = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": destino})
    assert r.status_code == 409
    assert "erros" in r.json() and len(r.json()["erros"]) >= 1


@pytest.mark.xfail(reason="DEF-16: 404 em PATCH /viagens/{id}/status retorna {'detail': ...} fora do padrão erros")
def test_alterar_status_viagem_inexistente(client):
    """CT-056 — RF05/Seção 2: 404 deve seguir formato {"erros": [{"campo": ..., "mensagem": ...}]}."""
    r = client.patch("/api/v1/viagens/999/status", json={"status": "EM_TRANSITO"})
    assert r.status_code == 404
    corpo = r.json()
    assert "erros" in corpo
    assert isinstance(corpo["erros"], list) and len(corpo["erros"]) >= 1


@pytest.mark.xfail(reason="DEF-17: status inexistente lança KeyError (HTTP 500) em vez de 422")
def test_alterar_status_inexistente_retorna_422(client_sem_raise, relogio_fixo, viagem_base):
    """CT-057 — RF05: status fora do enum deve retornar 422 no formato padrão erros."""
    v = _criar_viagem(client_sem_raise, viagem_base)
    r = client_sem_raise.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "INEXISTENTE"})
    assert r.status_code == 422
    assert "erros" in r.json() and len(r.json()["erros"]) >= 1


def test_conflito_motorista_agendada(client, relogio_fixo, viagem_base):
    """CT-058 — RN10: mesmo CPF (mesmo com formatação diferente) na mesma data com viagem AGENDADA retorna 409."""
    _criar_viagem(client, viagem_base, motorista_cpf="529.982.247-25")
    r = client.post("/api/v1/viagens", json={
        **viagem_base,
        "placa": "XYZ9876",
        "motorista_cpf": "52998224725",
    })
    assert r.status_code == 409
    assert "erros" in r.json() and len(r.json()["erros"]) >= 1


@pytest.mark.xfail(reason="DEF-12: STATUS_ATIVOS omite EM_TRANSITO na checagem de conflito")
def test_conflito_motorista_em_transito(client, relogio_fixo, viagem_base):
    """CT-059 — RN10: viagem EM_TRANSITO deve bloquear novo agendamento na mesma data."""
    v = _criar_viagem(client, viagem_base)
    r_patch = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": "EM_TRANSITO"})
    assert r_patch.status_code == 200

    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": "XYZ9876"})
    assert r.status_code == 409
    assert "erros" in r.json() and len(r.json()["erros"]) >= 1


@pytest.mark.parametrize("passos_finais", [["CANCELADA"], ["EM_TRANSITO", "ENTREGUE"]])
def test_motorista_com_viagem_encerrada_pode_agendar(client, relogio_fixo, viagem_base, passos_finais):
    """CT-060 — RN10: viagens CANCELADA ou ENTREGUE não bloqueiam novo agendamento na mesma data."""
    v = _criar_viagem(client, viagem_base)
    for passo in passos_finais:
        resp = client.patch(f"/api/v1/viagens/{v['id']}/status", json={"status": passo})
        assert resp.status_code == 200

    r = client.post("/api/v1/viagens", json={**viagem_base, "placa": "XYZ9876"})
    assert r.status_code == 201
    assert r.json()["status"] == "AGENDADA"
