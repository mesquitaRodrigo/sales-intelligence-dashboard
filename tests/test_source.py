"""Testes estáticos: sintaxe dos arquivos-fonte e .gitignore."""

import os
import py_compile

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SOURCE_FILES = [
    "app.py",
    "db.py",
    "generate_data.py",
    "overview.py",
    "products.py",
    "customers.py",
    "intelligence.py",
]


@pytest.mark.parametrize("filename", SOURCE_FILES)
def test_source_file_compiles(filename, tmp_path):
    path = os.path.join(REPO_ROOT, filename)
    assert os.path.exists(path)
    py_compile.compile(path, cfile=str(tmp_path / (filename + "c")), doraise=True)


def test_gitignore_ignores_generated_db():
    with open(os.path.join(REPO_ROOT, ".gitignore"), encoding="utf-8") as fh:
        content = fh.read()
    assert "sales.db" in content
