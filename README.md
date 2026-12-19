# Desafio de Engenharia de Testes — RotaCerta API (v1.3)

Suíte de testes automatizados (`pytest` + `TestClient`) e documentos de qualidade avaliando a **RotaCerta API v1.3** em relação a `docs/ESPECIFICACAO.md`.

## Requisitos
- Python **3.11+**
- `pip`

## Como executar localmente

```bash
# 1. Criar e ativar o ambiente virtual
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 2. Instalar as dependências
pip install -r requirements.txt

# 3. Executar a suíte principal (sem servidor externo)
pytest -v

# 4. Executar com relatório de cobertura do pacote app/
pytest -v --cov=app --cov-report=term-missing
```

### Convenção de defeitos (`xfail_strict = true`)
O arquivo `pytest.ini` define `xfail_strict = true`. Os testes em `tests/` validam o comportamento **especificado** em `docs/ESPECIFICACAO.md`:
- Testes sem `xfail` passam na v1.3 atual (`54 passed`, **99%** de cobertura em `app/`).
- Testes que falham por defeitos confirmados (`DEF-01` a `DEF-17`) estão marcados com `@pytest.mark.xfail(reason="DEF-XX: ...")` (`22 xfailed`).
- Se um defeito for corrigido no futuro, o respectivo teste passará a acusar `XPASS`, sinalizando que o marcador já pode ser removido.

Os testes de `revisao_ia/` **não** fazem parte da suíte principal (`testpaths = tests`); para executá-los manualmente para fins de auditoria (`T6`), rode `pytest revisao_ia -v` (`8 passed` na v1.3, apesar dos defeitos).

## Estrutura dos entregáveis
- `tests/` — suíte automatizada (`conftest.py`, `test_exemplo.py`, `test_cotacoes.py`, `test_viagens.py`, `test_listagem_e_erros.py`, `test_status_e_conflitos.py`)
- `.github/workflows/testes.yml` — pipeline de CI com `pytest-cov`, resumo e artefatos (`coverage.xml`, `junit.xml`)
- `entrega/01_analise_especificacao.md` — análise da especificação (`T1`)
- `entrega/02_plano_de_testes.md` — estratégia e plano de testes (`T2`)
- `entrega/03_casos_de_teste.csv` e `entrega/03_matriz_rastreabilidade.md` — casos de teste e matriz de rastreabilidade (`T3`)
- `entrega/04_defeitos.md` — relatórios dos 17 defeitos reproduzidos (`T5`)
- `entrega/05_revisao_testes_ia.md` — revisão crítica de `revisao_ia/test_gerado_por_ia.py` (`T6`)
- `entrega/06_relatorio_final.md` — relatório executivo e recomendação de release (`T8`)
- `entrega/07_uso_de_ia.md` — declaração transparente de uso de IA (`T8`)

Os diretórios `app/` e `revisao_ia/` permanecem inalterados em relação ao pacote original.
