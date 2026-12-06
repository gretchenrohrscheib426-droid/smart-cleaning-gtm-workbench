"""单一默认参数源；所有业务字段均为教学情景假设，而非企业经营数据。"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DB_PATH = DATA_DIR / "competitors.sqlite3"
AS_OF = "2026-12-06"

DEFAULTS = {
    "retail_gross": 2460.0,
    "vat_rate": 0.23,
    "unit_cost": 1200.0,
    "platform_rate": 0.10,
    "direct_logistics": 100.0,
    "direct_promotion": 100.0,
    "target_margin": 0.20,
    "supply_net": 1650.0,
    "dealer_logistics": 50.0,
    "dealer_support": 50.0,
    "scenario_discount": 0.10,
    "scenario_cost_rise": 0.10,
    "scenario_platform_delta": 0.0,
    "scenario_promo_delta": 0.0,
    "scenario_units": 100,
    "low_price": 1999.0,
    "mid_price": 2460.0,
    "high_price": 2699.0,
    "budget_kol": 6000.0,
    "budget_social": 5000.0,
    "budget_video": 4000.0,
    "budget_event": 3000.0,
    "budget_other": 2000.0,
}
BUDGET_FIELDS = {
    "budget_kol": "KOL 测评",
    "budget_social": "社媒推广",
    "budget_video": "宣传视频",
    "budget_event": "线下展示活动",
    "budget_other": "其他上市投入",
}
ASSUMPTION_NOTES = {
    "retail_gross": "假设新品含税消费者售价（PLN/台）",
    "vat_rate": "波兰标准 VAT 23% 依据官方税务网站；具体交易适用税率须核实",
    "unit_cost": "假设品牌单台产品成本；可理解为单位 COGS，但不包括下述运营费用",
    "platform_rate": "假设平台费用占不含税销售收入的比例，不代表真实平台合同",
    "direct_logistics": "假设电商渠道单台履约物流费用（PLN/台）",
    "direct_promotion": "假设直营电商单台变动营销费用（PLN/台）",
    "target_margin": "假设目标单台贡献率，以品牌不含税收入为分母",
    "supply_net": "假设品牌向经销商的单台不含税供货价（PLN/台）",
    "dealer_logistics": "假设品牌负责的经销发货物流（PLN/台）",
    "dealer_support": "假设品牌为每台经销销售承担的渠道营销支持（PLN/台）",
    "scenario_units": "纯测算销量，不属于真实销量预测",
}
