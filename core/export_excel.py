"""Excel 导出；公式可在 Excel 里重算，同时保留Python快照用于核验。"""
from __future__ import annotations
from io import BytesIO
import math
import unicodedata
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter
from openpyxl.workbook.properties import CalcProperties
from .config import ASSUMPTION_NOTES, BUDGET_FIELDS
from .reporting import report_markdown

NAVY = "14273D"
TEAL = "097F8D"
LIGHT = "E9F3F6"
CREAM = "FFF3C4"
BLUE_INPUT = "0000FF"
GREEN_REF = "008000"
TEXT = "263649"
RED = "B42318"
MONEY = '#,##0.00;[Red](#,##0.00);-'
PERCENT = '0.00%;[Red](0.00%);-'
INTEGER = '#,##0;[Red](#,##0);-'
SHEETS = {
    "market": "01_竞品与来源", "inputs": "02_参数假设", "pricing": "03_新品定价",
    "channels": "04_渠道收益", "scenario": "05_促销敏感性",
    "plan": "06_BusinessPlan", "notes": "07_商业结论", "sources": "08_来源登记",
}
PARAMETERS = [
    ("retail_gross", "新品含税零售价", MONEY),
    ("vat_rate", "VAT税率", PERCENT),
    ("unit_cost", "产品单位成本", MONEY),
    ("platform_rate", "平台费用率/不含税收入", PERCENT),
    ("direct_logistics", "直营单位物流费", MONEY),
    ("direct_promotion", "直营单位变动推广费", MONEY),
    ("target_margin", "目标单台贡献率", PERCENT),
    ("supply_net", "经销品牌不含税供货价", MONEY),
    ("dealer_logistics", "经销品牌单位物流费", MONEY),
    ("dealer_support", "经销品牌单位推广支持", MONEY),
    ("scenario_units", "基准测算销量/台", INTEGER),
    ("low_price", "低价方案含税价", MONEY),
    ("mid_price", "中间方案含税价", MONEY),
    ("high_price", "高价方案含税价", MONEY),
    ("scenario_discount", "自定义促销折扣", PERCENT),
    ("scenario_cost_rise", "自定义成本上涨率", PERCENT),
    ("scenario_platform_delta", "自定义平台费率变化（百分点）", PERCENT),
    ("scenario_promo_delta", "自定义增加推广费", MONEY),
    *[(x, y, MONEY) for x, y in BUDGET_FIELDS.items()],
]


def _sheet(wb, name: str, title: str, subtitle: str):
    ws = wb.create_sheet(name)
    ws.sheet_view.showGridLines = False
    ws.merge_cells("A1:H1")
    ws["A1"] = title
    ws["A1"].fill = PatternFill("solid", fgColor=NAVY)
    ws["A1"].font = Font(name="Microsoft YaHei", size=16, bold=True, color="FFFFFF")
    ws["A1"].alignment = Alignment(vertical="center")
    ws.row_dimensions[1].height = 38
    ws.merge_cells("A2:H2")
    ws["A2"] = subtitle
    ws["A2"].font = Font(name="Microsoft YaHei", size=10, italic=True, color=TEXT)
    ws["A2"].alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[2].height = 30
    ws.freeze_panes = "C5"
    for col in "ABCDEFGH":
        ws.column_dimensions[col].width = 18
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 24
    return ws


def _header(ws, row: int, labels):
    for i, label in enumerate(labels, 1):
        c = ws.cell(row, i, label)
        c.fill = PatternFill("solid", fgColor=TEAL)
        c.font = Font(name="Microsoft YaHei", color="FFFFFF", bold=True, size=10)
        c.alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[row].height = 32


def _cell(ws, row: int, col: int, value, *, number_format=None, input_value=False, cross_sheet=False):
    c = ws.cell(row, col, value)
    c.font = Font(name="Microsoft YaHei", size=10,
                  color=BLUE_INPUT if input_value else GREEN_REF if cross_sheet else TEXT)
    c.alignment = Alignment(vertical="center", wrap_text=True)
    if number_format:
        c.number_format = number_format
    if input_value:
        c.fill = PatternFill("solid", fgColor=CREAM)
    if row % 2 == 1 and not input_value:
        c.fill = PatternFill("solid", fgColor="F2F7F9")
    return c


def _input_rows(wb, data) -> dict[str, int]:
    ws = _sheet(wb, SHEETS["inputs"], "02 · 参数与教学假设",
                "蓝字+浅黄色为可编辑输入；绿色跨表引用；金额单位 PLN。修改后在Excel中自动重算公式，Python快照列不随编辑改变。")
    _header(ws, 4, ["参数", "值/PLN或比例", "单位", "数据性质", "含义与证据"])
    idx = {}
    for r, (name, label, fmt) in enumerate(PARAMETERS, 5):
        idx[name] = r
        val = data["settings"][name]
        _cell(ws, r, 1, label)
        c = _cell(ws, r, 2, val, number_format=fmt, input_value=True)
        c.comment = Comment(ASSUMPTION_NOTES.get(name, "教学情景假设：无企业内部原始数据"), "GTM Workbench")
        _cell(ws, r, 3, "%" if fmt == PERCENT else "台" if fmt == INTEGER else "PLN")
        _cell(ws, r, 4, "官方标准税率参考" if name == "vat_rate" else "教学情景假设")
        _cell(ws, r, 5, ASSUMPTION_NOTES.get(name, "可调整的教学模拟参数"))
        ws.row_dimensions[r].height = 32
    ws.column_dimensions["D"].width = 22
    ws.column_dimensions["E"].width = 76
    ws.auto_filter.ref = f"A4:E{4+len(PARAMETERS)}"
    return idx


def _ref(idx: dict[str, int], key: str) -> str:
    return f"'{SHEETS['inputs']}'!$B${idx[key]}"


def excel_bytes(data: dict) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    wb.calculation = CalcProperties(calcMode="auto", fullCalcOnLoad=True)
    market = _sheet(wb, SHEETS["market"], "01 · 波兰竞品公开价格样本",
                    "来自公开页面的报价快照，非成交记录；促销活动/库存/税费以重新核实为准。全部价格单位 PLN。")
    market_headers = ["品牌", "型号", "功能配置", "档次", "全功能基站", "商品状态", "标价", "活动价", "参考价(公式)", "Python快照", "币种", "VAT核实状态", "数据来源", "检索日", "活动期", "来源ID", "备注", "独立核验状态", "独立复核日", "库存证据", "价格可比性", "核验备注"]
    _header(market, 4, market_headers)
    for r, p in enumerate(data["competitors"], 5):
        fields = [p["brand"], p["model"], p["core_features"], p["tier"], p["full_station"],
                  p["availability"], p["listed_price"], p.get("promo_price") or None,
                  f'=IF(OR(H{r}="",H{r}=0),G{r},H{r})', p["reference_price"], p["currency"],
                  p["vat_status"], p["source_url"], p["observed_on"], p["promotion_period"],
                  p["source_id"], p["source_note"], p.get("verification_status", "待复核"),
                  p.get("verified_on", ""), p.get("stock_evidence", ""),
                  p.get("comparability", ""), p.get("verification_note", "")]
        for c, v in enumerate(fields, 1):
            cell = _cell(market, r, c, v, number_format=MONEY if c in (7,8,9,10) else None)
            if c == 13 and v:
                cell.hyperlink = v
                cell.font = Font(color="007BCA", underline="single", size=10)
        market.row_dimensions[r].height = 52
    for k, width in {"A":13,"B":29,"C":58,"D":12,"E":16,"F":16,"G":15,"H":15,"I":18,"J":18,"K":12,"L":30,"M":58,"N":16,"O":32,"P":14,"Q":70, "R":17, "S":17, "T":60, "U":48, "V":90}.items():
        market.column_dimensions[k].width = width
    market.auto_filter.ref = f"A4:V{4+len(data['competitors'])}"

    idx = _input_rows(wb, data)
    pr = _sheet(wb, SHEETS["pricing"], "03 · 新品候选定价",
                "B列引用参数页可调价格；金额和利润基于统一公式；M列为导出时Python数值快照。")
    _header(pr, 4, ["方案", "含税售价", "不含税收入", "产品成本", "产品毛利", "毛利率", "平台费", "物流费", "变动推广费", "单台贡献", "贡献率", "目标贡献下成本上限", "Python贡献快照"])
    for row, (price_key, srow) in enumerate(zip(("low_price", "mid_price", "high_price"), data["pricing"]), 5):
        vals = [srow["方案"], f"={_ref(idx, price_key)}",
                f"=B{row}/(1+{_ref(idx,'vat_rate')})", f"={_ref(idx,'unit_cost')}",
                f"=C{row}-D{row}", f"=IFERROR(E{row}/C{row},0)",
                f"=C{row}*{_ref(idx,'platform_rate')}", f"={_ref(idx,'direct_logistics')}",
                f"={_ref(idx,'direct_promotion')}", f"=E{row}-G{row}-H{row}-I{row}",
                f"=IFERROR(J{row}/C{row},0)",
                f"=C{row}*(1-{_ref(idx,'platform_rate')}-{_ref(idx,'target_margin')})-H{row}-I{row}",
                srow["单台贡献"]]
        for c, v in enumerate(vals, 1):
            _cell(pr, row, c, v, number_format=PERCENT if c in (6,11) else MONEY if c>=2 else None,
                  cross_sheet=c in (2,4,8,9))
        pr.row_dimensions[row].height = 30
    for c in "BCDEGHIJKLM":
        pr.column_dimensions[c].width = 19
    pr.column_dimensions["L"].width = 26
    pr.column_dimensions["M"].width = 22

    ch = _sheet(wb, SHEETS["channels"], "04 · 两渠道品牌价值链",
                "直营按消费者不含税价格确认收入；经销按品牌不含税供货价确认收入。经销商初步价差不是其净利润。")
    _header(ch, 4, ["指标 / PLN", "直营平台 / 公式", "经销供货 / 公式", "直营Python快照", "经销Python快照", "解释"])
    definitions = {
        5: ("消费者含税零售价", f"={_ref(idx,'retail_gross')}", f"=B5", data["direct"]["gross_price"], data["dealer"]["consumer_gross"], "消费者支付价，不等于品牌经销收入"),
        6: ("消费者不含税收入", f"=B5/(1+{_ref(idx,'vat_rate')})", "=B6", data["direct"]["net_revenue"], data["dealer"]["consumer_net"], "终端含税价 ÷ (1+VAT)"),
        7: ("品牌不含税收入", "=B6", f"={_ref(idx,'supply_net')}", data["direct"]["net_revenue"], data["dealer"]["brand_revenue"], "经销收入仅等于品牌供货价"),
        8: ("产品成本", f"={_ref(idx,'unit_cost')}", "=B8", data["direct"]["product_cost"], data["dealer"]["product_cost"], "假设单台成本"),
        9: ("平台费", f"=B7*{_ref(idx,'platform_rate')}", "=0", data["direct"]["platform_fee"], 0, "经销模式不自动扣直营平台费"),
        10: ("品牌承担物流费", f"={_ref(idx,'direct_logistics')}", f"={_ref(idx,'dealer_logistics')}", data["direct"]["logistics"], data["dealer"]["brand_logistics"], "两渠道责任边界不同"),
        11: ("品牌单位推广费/支持", f"={_ref(idx,'direct_promotion')}", f"={_ref(idx,'dealer_support')}", data["direct"]["variable_marketing"], data["dealer"]["brand_support"], "不包括固定上市预算"),
        12: ("品牌单台贡献", "=B7-B8-B9-B10-B11", "=C7-C8-C9-C10-C11", data["direct"]["contribution"], data["dealer"]["brand_contribution"], "不等于企业净利润"),
        13: ("品牌单台贡献率", "=IFERROR(B12/B7,0)", '=IF(C7=0,"不适用",C12/C7)' , data["direct"]["contribution_margin"], data["dealer"]["brand_contribution_margin"], "分母均为品牌不含税收入"),
        14: ("经销商初步价差", "", "=C6-C7", None, data["dealer"]["dealer_gross_spread"], "尚未扣经销商自身费用，非净利润"),
    }
    for r, vals in definitions.items():
        for c, v in enumerate(vals, 1):
            _cell(ch, r, c, v, number_format=PERCENT if r == 13 and c in (2,3,4,5) else MONEY if c in (2,3,4,5) else None,
                  cross_sheet=(c in (2,3) and r in (5,7,8,10,11)))
        ch.row_dimensions[r].height = 28
    ch.column_dimensions["A"].width = 29
    for c in "BCDE": ch.column_dimensions[c].width = 24
    ch.column_dimensions["F"].width = 75
    for c in ch[12][:6]:
        c.fill = PatternFill("solid", fgColor=LIGHT)
        c.font = Font(name="Microsoft YaHei", bold=True, color=NAVY)

    sc = _sheet(wb, SHEETS["scenario"], "05 · 促销与敏感性测算",
                "基准、降价10%、成本涨10%、自定义综合情景；销量为假设。零/负贡献显示无法覆盖，不产生除零错误。")
    scenario_headers = ["情景", "含税价", "产品成本", "平台费率", "变动推广费", "不含税收入", "平台费", "物流费", "单台贡献", "贡献率", "情景销量", "总贡献", "覆盖固定投入需销量", "维持基准总贡献需销量", "Python单台贡献", "Python总贡献"]
    _header(sc, 4, scenario_headers)
    for r, srow in enumerate(data["scenarios"], 5):
        if r == 5: price, cost, rate, promo = [f"={_ref(idx,x)}" for x in ("retail_gross","unit_cost","platform_rate","direct_promotion")]
        elif r == 6: price, cost, rate, promo = ("=B5*0.9", "=C5", "=D5", "=E5")
        elif r == 7: price, cost, rate, promo = ("=B5", "=C5*1.1", "=D5", "=E5")
        else:
            price = f"=B5*(1-{_ref(idx,'scenario_discount')})"
            cost = f"=C5*(1+{_ref(idx,'scenario_cost_rise')})"
            rate = f"=D5+{_ref(idx,'scenario_platform_delta')}"
            promo = f"=E5+{_ref(idx,'scenario_promo_delta')}"
        vals = [srow["情景"], price, cost, rate, promo, f"=B{r}/(1+{_ref(idx,'vat_rate')})",
                f"=F{r}*D{r}", f"={_ref(idx,'direct_logistics')}",
                f"=F{r}-C{r}-G{r}-H{r}-E{r}", f'=IF(F{r}=0,"不适用",I{r}/F{r})', f"={_ref(idx,'scenario_units')}",
                f"=I{r}*K{r}",
                f'=IF(\'{SHEETS["plan"]}\'!$B$10=0,0,IF(I{r}>0,ROUNDUP(\'{SHEETS["plan"]}\'!$B$10/I{r},0),"无法覆盖"))',
                f'=IF(AND($L$5>0,I{r}>0),ROUNDUP($L$5/I{r},0),"无法维持")',
                srow["单台贡献"], srow["总贡献"]]
        for c, v in enumerate(vals, 1):
            _cell(sc, r, c, v, number_format=PERCENT if c in (4,10) else INTEGER if c in (11,13,14) else MONEY if c >=2 else None,
                  cross_sheet=(r==5 and c in (2,3,4,5)) or c in (8,11))
        sc.row_dimensions[r].height = 35
    for c in range(2, 17): sc.column_dimensions[get_column_letter(c)].width = 19
    sc.column_dimensions["A"].width = 23
    sc.column_dimensions["M"].width = 26
    sc.column_dimensions["N"].width = 30

    bp = _sheet(wb, SHEETS["plan"], "06 · Business Plan & 预算覆盖",
                "固定上市费用仅在这里扣一次；平台/经销单位推广费已在单位贡献中扣除。预算后余额并非净利润。")
    _header(bp, 4, ["固定费用项目", "金额 PLN", "费用性质"])
    for r, (key, label) in enumerate(BUDGET_FIELDS.items(), 5):
        _cell(bp, r, 1, label)
        _cell(bp, r, 2, f"={_ref(idx,key)}", number_format=MONEY, cross_sheet=True)
        _cell(bp, r, 3, "固定上市预算，不计入每台变动推广费")
    _cell(bp, 10, 1, "固定投入合计")
    _cell(bp, 10, 2, "=SUM(B5:B9)", number_format=MONEY)
    _cell(bp, 11, 1, "基准直营单台贡献")
    _cell(bp, 11, 2, f"='{SHEETS['channels']}'!B12", number_format=MONEY, cross_sheet=True)
    _cell(bp, 12, 1, "覆盖该笔固定投入需销量")
    _cell(bp, 12, 2, '=IF(B10=0,0,IF(B11>0,ROUNDUP(B10/B11,0),"无法覆盖"))', number_format=INTEGER)
    _cell(bp, 12, 3, "只衡量该笔上市费用覆盖门槛")
    for c in bp[10][:3]:
        c.fill = PatternFill("solid", fgColor=LIGHT)
        c.font = Font(bold=True, name="Microsoft YaHei", color=NAVY)
    _header(bp, 15, ["测算销量/台", "单台贡献 PLN", "总贡献 PLN", "固定预算 PLN", "预算后余额 PLN", "Python快照余额"])
    for r, scenario in enumerate(data["plan"], 16):
        cells = [scenario["units"], "=$B$11", f"=A{r}*B{r}", "=$B$10", f"=C{r}-D{r}", scenario["after_launch_budget"]]
        for c, v in enumerate(cells, 1):
            _cell(bp, r, c, v, number_format=INTEGER if c==1 else MONEY, input_value=c==1)
    bottom = 17 + len(data["plan"])
    _header(bp, bottom, ["预算倍率", "假设固定预算 PLN", "覆盖需销量", "固定预算变化业务含义"])
    for i, ratio in enumerate((0.75,1.0,1.25,1.5), bottom+1):
        for c,v in enumerate((ratio, f"=$B$10*A{i}", f'=IF(B{i}=0,0,IF($B$11>0,ROUNDUP(B{i}/$B$11,0),"无法覆盖"))', "其他条件不变；不是预算投入产出预测"), 1):
            _cell(bp, i, c, v, number_format=PERCENT if c==1 else MONEY if c==2 else INTEGER if c==3 else None)
    bp.column_dimensions["A"].width = 27
    bp.column_dimensions["B"].width = 25
    bp.column_dimensions["C"].width = 34
    bp.column_dimensions["D"].width = 32
    bp.column_dimensions["E"].width = 26
    bp.column_dimensions["F"].width = 28
    if len(data["plan"]) > 1:
        chart = BarChart()
        chart.type = "col"
        chart.title = "测算销量与预算后余额"
        chart.y_axis.title = "PLN"
        chart.x_axis.title = "台"
        chart.add_data(Reference(bp, min_col=5, min_row=15, max_row=15+len(data["plan"])), titles_from_data=True)
        chart.set_categories(Reference(bp, min_col=1, min_row=16, max_row=15+len(data["plan"])))
        chart.width = 20
        chart.height = 10
        bp.add_chart(chart, "H5")

    notes = _sheet(wb, SHEETS["notes"], "07 · 商业结论与核实事项",
                   "下列文字为导出时的模型解释，输入表修改后需要重新从Streamlit导出更新文字。")
    note_text = report_markdown(data)
    # Markdown原文可搜索复制，按段落分行
    _header(notes, 4, ["类型", "内容"])
    for r, line in enumerate(note_text.splitlines(), 5):
        if not line.strip():
            continue
        kind = "标题" if line.startswith("#") else "事实/假设/解释"
        _cell(notes, r, 1, kind)
        _cell(notes, r, 2, line.lstrip("#- "))
        display_width = sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in line)
        notes.row_dimensions[r].height = max(30, 16 * math.ceil(display_width / 100) + 10)
    notes.column_dimensions["A"].width = 20
    notes.column_dimensions["B"].width = 110
    notes.freeze_panes = "B5"

    sources = _sheet(wb, SHEETS["sources"], "08 · 数据来源登记簿",
                     "每条公开报价/配置/税率对应可追溯链接、采样日与适用条件；无公司内部数据。")
    if data["sources"]:
        columns = list(data["sources"][0].keys())
        _header(sources, 4, columns)
        for row, record in enumerate(data["sources"], 5):
            for col, field in enumerate(columns, 1):
                value = record.get(field)
                cel = _cell(sources, row, col, value)
                if field == "source_url" and value:
                    cel.hyperlink = value
                    cel.font = Font(color="007BCA", underline="single", size=10)
            sources.row_dimensions[row].height = 44
        for j, col in enumerate(columns, 1):
            sources.column_dimensions[get_column_letter(j)].width = (62 if col == "source_url" else 72 if col in ("confidence_note", "what_is_verified", "verification_note") else 26)
        sources.auto_filter.ref = f"A4:{get_column_letter(len(columns))}{4+len(data['sources'])}"

    wb.active = wb.sheetnames.index(SHEETS["channels"])
    wb.properties.title = "Smart Cleaning GTM Pricing & Business Plan Workbench - Poland"
    wb.properties.subject = "教学情景的波兰智能清洁新品定价、渠道价值链与预算分析"
    wb.properties.creator = "Smart Cleaning GTM Workbench"
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
