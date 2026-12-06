"""对新引入的价格核验状态、动态样本和报告一致性进行回归。"""
from __future__ import annotations
from io import BytesIO
import pandas as pd
import pytest
from core.config import DEFAULTS
from core.database import query_competitors, read_sources
from core.verification import (read_verifications, enrich_competitors, effective_sample,
                               availability_summary, validation_findings, VALID, PENDING, HISTORIC)
from core.market import price_statistics
from core.reporting import build_bundle, report_markdown
from core.insights import dashboard_insights, market_insight, promotion_insight, channel_insight
from core.export_excel import excel_bytes, SHEETS
from openpyxl import load_workbook


def test_original_market_rows_and_prices_are_not_changed_by_enrichment():
    base = query_competitors()
    enriched = enrich_competitors(base)
    assert len(base) == len(enriched) == 6
    assert enriched["id"].tolist() == base["id"].tolist()
    assert enriched["reference_price"].tolist() == base["reference_price"].tolist()
    assert enriched["source_url"].tolist() == base["source_url"].tolist()


def test_verified_market_has_four_prices_and_correct_median():
    full = enrich_competitors(query_competitors())
    counts = availability_summary(full)
    assert counts == {"total": 6, "valid": 4, "historic": 1, "pending": 1}
    effective = effective_sample(full)
    assert set(effective["id"]) == {"N01", "R01", "E01", "E02"}
    stats = price_statistics(effective["reference_price"])
    assert stats["median"] == 1999
    assert stats["mean"] == 2049


@pytest.mark.parametrize("id,status", [("N02", HISTORIC), ("R02", PENDING), ("E01",VALID), ("N01",VALID)])
def test_specific_statuses_are_grounded_in_register(id, status):
    df = read_verifications()
    assert df.loc[df["id"] == id, "verification_status"].iloc[0] == status


def test_missing_verification_record_defaults_to_pending():
    base = query_competitors()
    frame = enrich_competitors(base, read_verifications().query("id != 'N01'"))
    assert frame.loc[frame["id"] == "N01", "verification_status"].iloc[0] == PENDING
    assert len(effective_sample(frame)) == 3


def test_quality_check_reports_non_effective_records():
    issues = validation_findings(enrich_competitors(query_competitors()))
    assert any("2 款" in issue for issue in issues)


def test_sources_are_joined_with_current_status_without_discarding_old_records():
    records = read_sources()
    assert len(records) == 13
    assert records.loc[records["source_id"] == "P02", "verification_status"].iloc[0] == HISTORIC
    assert records.loc[records["source_id"] == "P06", "verification_status"].iloc[0] == PENDING
    assert records.loc[records["source_id"] == "T01", "verification_status"].iloc[0] == "非报价来源"


def test_current_report_includes_verification_status_and_valid_sample_count():
    bundle = build_bundle(DEFAULTS)
    text = report_markdown(bundle)
    assert "有效报价 4 款" in text
    assert "历史/缺货 1 款" in text
    assert "待复核 1 款" in text
    assert "1,999.00 PLN" in text
    assert "182 台" in text
    assert "91 台" in text


def test_markdown_changes_with_parameters_not_static_defaults():
    c = {**DEFAULTS,"retail_gross":3075,"unit_cost":1300,"budget_kol":1000}
    b = build_bundle(c)
    txt = report_markdown(b)
    insights = dashboard_insights(b, pd.DataFrame(b["competitors"]))
    assert "3,075.00 PLN" in txt
    assert f"{b['direct']['contribution']:,.2f} PLN" in txt
    assert insights["finding"] in txt
    assert insights["decision"] in txt
    assert insights["verify"] in txt


def test_insight_reacts_to_price_below_median():
    df = enrich_competitors(query_competitors())
    message = market_insight(df, 1000)["finding"]
    assert "低于" in message
    assert "1,000 PLN" in message


def test_promotion_insight_no_divzero_for_negative_contribution():
    cfg = {**DEFAULTS, "unit_cost":2400}
    bundle = build_bundle(cfg)
    text = promotion_insight(bundle["scenarios"][0], bundle["scenarios"][1], 100)
    assert "无法" in text["decision"] or "不能" in text["decision"]


def test_channel_insight_is_fully_dynamic():
    first = build_bundle(DEFAULTS)
    second = build_bundle({**DEFAULTS,"supply_net":1700})
    a = channel_insight(first["direct"], first["dealer"])
    b = channel_insight(second["direct"], second["dealer"])
    assert a["finding"] != b["finding"]


def test_excel_market_and_sources_status_match_the_ui_data():
    b = build_bundle(DEFAULTS)
    wb = load_workbook(BytesIO(excel_bytes(b)), read_only=False, data_only=True)
    rows = wb[SHEETS["market"]]
    headers = [x.value for x in rows[4]]
    assert "独立核验状态" in headers
    assert "核验备注" in headers
    for i, item in enumerate(b["competitors"], start=5):
        assert rows[f"R{i}"].value == item["verification_status"]
        assert rows[f"S{i}"].value == item["verified_on"]
        assert rows[f"J{i}"].value == pytest.approx(item["reference_price"])
    source = wb[SHEETS["sources"]]
    source_headers = [x.value for x in source[4]]
    assert "verification_status" in source_headers
    assert "verification_note" in source_headers


def test_price_position_does_not_treat_out_of_stock_as_effective():
    frame = enrich_competitors(query_competitors())
    only_bad = frame[frame["id"].isin(["N02", "R02"])]
    insight = market_insight(only_bad, 2000)
    assert "没有通过核验" in insight["finding"]


def test_contribution_snapshot_updates_with_adjusted_cost_and_price():
    b = build_bundle({**DEFAULTS, "retail_gross":3075,"unit_cost":1450,"supply_net":2000})
    wb = load_workbook(BytesIO(excel_bytes(b)), data_only=True)
    assert wb[SHEETS["channels"]]["D12"].value == pytest.approx(b["direct"]["contribution"])
    assert wb[SHEETS["channels"]]["E12"].value == pytest.approx(b["dealer"]["brand_contribution"])
    assert "3,075.00 PLN" in report_markdown(b)
