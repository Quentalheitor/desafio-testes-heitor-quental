from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app import relogio, repositorio
from app.main import app


@pytest.fixture
def client():
    """Cliente HTTP em processo, com o repositório vazio antes e depois de cada teste."""
    repositorio.limpar()
    with TestClient(app) as c:
        yield c
    repositorio.limpar()


@pytest.fixture
def client_sem_raise():
    """Cliente HTTP que retorna respostas 5xx em vez de relançar exceções do servidor."""
    repositorio.limpar()
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    repositorio.limpar()


@pytest.fixture
def relogio_fixo(monkeypatch):
    """Fixa app.relogio.agora_utc em 2026-12-18 12:00:00 UTC (09:00 em America/Recife)."""
    instante = datetime(2026, 12, 18, 12, 0, 0, tzinfo=timezone.utc)
    monkeypatch.setattr(relogio, "agora_utc", lambda: instante)
    return instante


@pytest.fixture
def viagem_base():
    """Payload válido base para criação de viagens com data futura em relação ao relógio fixo."""
    return {
        "tipo_veiculo": "TRUCK",
        "distancia_km": 100,
        "peso_carga_kg": 8000,
        "placa": "ABC1234",
        "motorista_nome": "Joao Silva",
        "motorista_cpf": "529.982.247-25",
        "origem": "Recife",
        "destino": "Natal",
        "data_partida": "2026-12-25",
    }
