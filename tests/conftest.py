"""Fixtures compartilhadas da suite de testes do sales-intelligence-dashboard.

O banco SQLite é gerado uma vez por sessão, num diretório temporário,
com os mesmos dados determinísticos do projeto (random.seed(42) em
generate_data.py). Nenhum teste toca no banco real em data/sales.db.
"""

import os
import sys

import pytest

# Raiz do repositório (um nível acima de tests/) no sys.path,
# para que `import db` e `import generate_data` funcionem.
REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import db  # noqa: E402
import generate_data  # noqa: E402


@pytest.fixture(scope="session")
def test_db(tmp_path_factory):
    """Gera o banco de testes e aponta db.py para ele."""
    db_file = str(tmp_path_factory.mktemp("sales") / "sales.db")
    generate_data.DB_PATH = db_file
    db.DB_PATH = db_file
    generate_data.main()
    return db_file


@pytest.fixture(scope="session")
def conn(test_db):
    """Conexão sqlite3 com o banco de testes."""
    import sqlite3

    connection = sqlite3.connect(test_db)
    connection.row_factory = sqlite3.Row
    yield connection
    connection.close()
