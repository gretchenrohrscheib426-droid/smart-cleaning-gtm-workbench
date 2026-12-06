from io import BytesIO
from openpyxl import load_workbook
import pytest
from core.config import DEFAULTS
from core.export_excel import excel_bytes, SHEETS
from core.reporting import build_bundle, report_markdown


@pytest.fixture
def report():
    return build_bundle(DEFAULTS)


def test_excel_is_valid_and_has_complete_sheets(report):
    content=excel_bytes(report)
    assert content[:2]==b"PK"
    wb=load_workbook(BytesIO(content),read_only=False,data_only=False)
    assert wb.sheetnames==list(SHEETS.values())
    assert wb.calculation.fullCalcOnLoad is True


def test_excel_python_snapshot_matches_engine_core_benchmark(report):
    wb=load_workbook(BytesIO(excel_bytes(report)),data_only=True)
    d=wb[SHEETS["channels"]]
    assert d["D12"].value==pytest.approx(report["direct"]["contribution"])
    assert d["E12"].value==pytest.approx(report["dealer"]["brand_contribution"])
    assert d["D12"].value==400
    assert d["E12"].value==350
    sc=wb[SHEETS["scenario"]]
    assert sc["O6"].value==pytest.approx(220)
    assert sc["P5"].value==pytest.approx(40000)
    assert sc["P6"].value==pytest.approx(22000)
    bp=wb[SHEETS["plan"]]
    assert bp["F16"].value==pytest.approx(report["plan"][0]["after_launch_budget"])


def test_excel_contains_real_formulas_and_referenced_inputs(report):
    wb=load_workbook(BytesIO(excel_bytes(report)),data_only=False)
    price=wb[SHEETS["pricing"]]
    assert price["C5"].value.startswith("=B5/(1+")
    assert price["J5"].value=="=E5-G5-H5-I5"
    dealer=wb[SHEETS["channels"]]
    assert dealer["C12"].value=="=C7-C8-C9-C10-C11"
    assert dealer["C14"].value=="=C6-C7"
    sc=wb[SHEETS["scenario"]]
    assert sc["N6"].value.startswith("=IF(AND(")
    bp=wb[SHEETS["plan"]]
    assert bp["B10"].value=="=SUM(B5:B9)"
    assert bp["B12"].value.startswith("=IF(B10=0")


def test_source_urls_exported_and_hyperlinked(report):
    wb=load_workbook(BytesIO(excel_bytes(report)))
    market=wb[SHEETS["market"]]
    assert market["M5"].hyperlink.target.startswith("https://")
    assert market.max_row==4+len(report["competitors"])
    assert wb[SHEETS["sources"]].max_row==4+len(report["sources"])


def test_report_is_transparent_and_contains_markets(report):
    md=report_markdown(report)
    for word in ["公开事实", "教学情景假设", "经销", "单位贡献", "待核实", "182", "91", "VAT", "来源"]:
        assert word in md
    assert "最优售价为" not in md
    assert "已经真实落地" not in md
    assert "podatki.gov.pl" in md


def test_changed_inputs_reflected_in_exported_snapshot():
    cfg={**DEFAULTS,"retail_gross":3075,"supply_net":2000,"unit_cost":1400,
         "budget_kol":1000,"budget_social":0,"budget_video":0,"budget_event":0,"budget_other":0}
    b=build_bundle(cfg)
    wb=load_workbook(BytesIO(excel_bytes(b)),data_only=True)
    assert wb[SHEETS["channels"]]["D12"].value==pytest.approx(b["direct"]["contribution"])
    assert wb[SHEETS["channels"]]["E12"].value==pytest.approx(b["dealer"]["brand_contribution"])
    assert wb[SHEETS["plan"]]["F16"].value==pytest.approx(b["plan"][0]["after_launch_budget"])
