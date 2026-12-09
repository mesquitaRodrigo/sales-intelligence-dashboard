"""Regras da geração de dados sintéticos (generate_data.py)."""


def test_tables_exist(conn):
    tables = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"products", "customers", "sales", "monthly_targets"} <= tables


def test_views_exist(conn):
    views = {r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='view'")}
    assert views == {
        "vw_sales_detail",
        "vw_monthly_performance",
        "vw_product_performance",
        "vw_customer_performance",
        "vw_margin_alerts",
    }


def test_catalog_counts(conn):
    assert conn.execute("SELECT COUNT(*) FROM products").fetchone()[0] == 20
    assert conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 120
    assert conn.execute("SELECT COUNT(*) FROM monthly_targets").fetchone()[0] == 18


def test_sales_volume(conn):
    n = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    assert 1_000 < n < 10_000


def test_segments(conn):
    segments = {r[0] for r in conn.execute(
        "SELECT DISTINCT segment FROM customers")}
    assert segments == {"PME", "Enterprise", "Governo", "Varejo"}


def test_sales_reference_existing_customers_and_products(conn):
    orphans = conn.execute("""
        SELECT COUNT(*) FROM sales s
        LEFT JOIN customers c ON c.customer_id = s.customer_id
        LEFT JOIN products p ON p.product_id = s.product_id
        WHERE c.customer_id IS NULL OR p.product_id IS NULL
    """).fetchone()[0]
    assert orphans == 0


def test_discounts_within_segment_caps(conn):
    caps = {"Governo": 0.20, "Enterprise": 0.15, "PME": 0.08, "Varejo": 0.05}
    rows = conn.execute("""
        SELECT c.segment, MAX(s.discount_pct) AS max_disc
        FROM sales s JOIN customers c ON c.customer_id = s.customer_id
        GROUP BY c.segment
    """).fetchall()
    assert {r["segment"] for r in rows} == set(caps)
    for r in rows:
        assert r["max_disc"] <= caps[r["segment"]]


def test_negative_margin_products_are_the_planted_ones(conn):
    bad = conn.execute("""
        SELECT product_name FROM vw_product_performance
        WHERE margin_pct < 10 ORDER BY margin_pct
    """).fetchall()
    names = [r["product_name"] for r in bad]
    assert "Impressora HP LaserJet" in names
    assert "Toner HP 85A Original" in names
    assert len(names) == 2
