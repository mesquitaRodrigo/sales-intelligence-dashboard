"""Regras das views SQL e das funções de db.py."""

import pytest

import db


def test_sales_detail_math(conn):
    rows = conn.execute("""
        SELECT quantity, unit_price, unit_cost, revenue, gross_profit, margin_pct
        FROM vw_sales_detail LIMIT 500
    """).fetchall()
    assert len(rows) == 500
    for r in rows:
        assert r["revenue"] == pytest.approx(
            r["quantity"] * r["unit_price"], abs=0.01)
        assert r["gross_profit"] == pytest.approx(
            r["quantity"] * (r["unit_price"] - r["unit_cost"]), abs=0.01)
        assert r["margin_pct"] == pytest.approx(
            (r["unit_price"] - r["unit_cost"]) / r["unit_price"] * 100, abs=0.01)


def test_kpis_overview_match_detail(conn):
    kpis = db.kpis_overview()
    total = conn.execute("""
        SELECT ROUND(SUM(revenue), 2) AS revenue,
               ROUND(SUM(gross_profit), 2) AS gross_profit,
               COUNT(DISTINCT sale_id) AS orders,
               COUNT(DISTINCT customer_id) AS customers
        FROM vw_sales_detail
    """).fetchone()
    assert kpis["revenue"] == pytest.approx(total["revenue"], abs=0.01)
    assert kpis["gross_profit"] == pytest.approx(total["gross_profit"], abs=0.01)
    assert kpis["margin_pct"] == pytest.approx(
        total["gross_profit"] / total["revenue"] * 100, abs=0.01)
    assert kpis["orders"] == total["orders"]
    assert kpis["customers"] == total["customers"]
    assert kpis["avg_ticket"] == pytest.approx(
        total["revenue"] / total["orders"], abs=0.01)


def test_monthly_performance_totals_match(conn):
    monthly = db.monthly_revenue_vs_target()
    total = conn.execute("SELECT SUM(revenue) FROM vw_sales_detail").fetchone()[0]
    assert monthly["revenue"].sum() == pytest.approx(total, abs=0.01)
    for _, r in monthly.iterrows():
        assert r["target_pct"] == pytest.approx(
            r["revenue"] / r["target_brl"] * 100, abs=0.05)


def test_kpis_current_month_is_latest(conn):
    cur = db.kpis_current_month()
    latest = conn.execute(
        "SELECT MAX(year_month) FROM vw_monthly_performance").fetchone()[0]
    assert cur["year_month"] == latest


def test_product_performance_ordered_by_revenue():
    df = db.product_performance(20)
    assert len(df) == 20
    assert df["revenue"].is_monotonic_decreasing
    assert (df["revenue"] > 0).all()
    assert (df["units_sold"] > 0).all()


def test_margin_alerts_only_below_10():
    alerts = db.margin_alerts()
    assert not alerts.empty
    assert (alerts["margin_pct"] < 10).all()
    assert "Impressora HP LaserJet" in set(alerts["nome"])


def test_churn_risk_rule():
    churn = db.churn_risk()
    assert not churn.empty
    assert (churn["days_since"] > 60).all()
    assert (churn["revenue"] > 1000).all()


def test_discount_impact_segments():
    disc = db.discount_impact()
    assert set(disc["segment"]) == {"PME", "Enterprise", "Governo", "Varejo"}
    assert (disc["avg_discount_pct"] >= 0).all()
    assert (disc["avg_discount_pct"] <= 20).all()
    assert (disc["approx_discount_lost"] >= 0).all()


def test_missed_target_months_rule():
    missed = db.missed_target_months()
    assert (missed["target_pct"] < 100).all()
    for _, r in missed.iterrows():
        assert r["gap"] == pytest.approx(r["target_brl"] - r["revenue"], abs=0.01)


def test_customer_performance_consistent(conn):
    cust = db.customer_performance(50)
    assert len(cust) == 50
    total = conn.execute("SELECT SUM(revenue) FROM vw_sales_detail").fetchone()[0]
    all_cust = db.customer_performance(200)
    assert all_cust["revenue"].sum() == pytest.approx(total, abs=0.01)
    assert (all_cust["last_purchase"] >= all_cust["first_purchase"]).all()


def test_segment_summary_matches_total(conn):
    seg = db.segment_summary()
    assert len(seg) == 4
    total = conn.execute("SELECT SUM(revenue) FROM vw_sales_detail").fetchone()[0]
    assert seg["revenue"].sum() == pytest.approx(total, abs=0.01)
    assert (seg["margin_pct"] > 0).all()


def test_revenue_by_segment_monthly_matches_monthly():
    seg_monthly = db.revenue_by_segment_monthly()
    monthly = db.monthly_revenue_vs_target()
    grouped = seg_monthly.groupby("year_month")["revenue"].sum()
    for ym, total in grouped.items():
        expected = monthly.loc[monthly["year_month"] == ym, "revenue"].iloc[0]
        assert total == pytest.approx(expected, abs=0.01)
