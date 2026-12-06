"""从单一财务引擎生成可审核的数值包、报告文本；供页面和Excel复用。"""
from __future__ import annotations
from dataclasses import asdict
from datetime import datetime
from .calculations import DirectInputs, DealerInputs, direct_result, dealer_result, minimum_units_to_cover
from .scenarios import compare_price_options, scenario_comparison, plan_at_volumes
from .config import BUDGET_FIELDS, DEFAULTS, AS_OF
from .validations import number


def make_direct(s: dict) -> DirectInputs:
    return DirectInputs(
        gross_price=s["retail_gross"], vat_rate=s["vat_rate"], product_cost=s["unit_cost"],
        platform_rate=s["platform_rate"], logistics=s["direct_logistics"],
        variable_marketing=s["direct_promotion"], target_contribution_margin=s["target_margin"],
    )


def make_dealer(s: dict) -> DealerInputs:
    return DealerInputs(
        consumer_gross_price=s["retail_gross"], vat_rate=s["vat_rate"],
        brand_supply_net=s["supply_net"], product_cost=s["unit_cost"],
        brand_logistics=s["dealer_logistics"], brand_promotion_support=s["dealer_support"],
    )


def build_bundle(settings: dict, competitors=None) -> dict:
    from .database import query_competitors, read_sources
    from .verification import enrich_competitors
    s = {**DEFAULTS, **settings}
    direct = make_direct(s)
    dealer = make_dealer(s)
    base = direct_result(direct)
    channel = dealer_result(dealer)
    budgets = {label: number(s[name], label) for name, label in BUDGET_FIELDS.items()}
    budget_total = sum(budgets.values())
    pricing = compare_price_options(direct, {
        "低价方案": s["low_price"], "中间方案": s["mid_price"], "高价方案": s["high_price"]
    })
    scenarios = scenario_comparison(
        direct, baseline_units=s["scenario_units"], fixed_budget=budget_total,
        discount=s["scenario_discount"], cost_increase=s["scenario_cost_rise"],
        platform_rate_delta=s["scenario_platform_delta"], marketing_delta=s["scenario_promo_delta"],
    )
    quantities = sorted(set([30, 50, 100, 200, int(s["scenario_units"])]))
    plan = plan_at_volumes(base["contribution"], budget_total, quantities)
    df = enrich_competitors(competitors if competitors is not None else query_competitors())
    return {
        "settings": s,
        "direct": base,
        "dealer": channel,
        "pricing": pricing,
        "scenarios": scenarios,
        "budget": budgets,
        "budget_total": budget_total,
        "coverage_units": minimum_units_to_cover(budget_total, base["contribution"]),
        "plan": plan,
        "competitors": df.to_dict(orient="records"),
        "sources": read_sources().to_dict(orient="records"),
        "as_of": AS_OF,
        "scope_note": "公开终端页面价仅作报价样本；成本、渠道合同、销量、预算均为教学情景假设。",
    }


def format_money(x: float | None) -> str:
    return "不可计算" if x is None else f"{x:,.2f} PLN"


def format_rate(x: float | None) -> str:
    return "不适用" if x is None else f"{x:.2%}"


def report_markdown(data: dict) -> str:
    """从当前计算包动态生成，首页/Markdown/Excel使用同一核验和商业解释口径。"""
    import pandas as pd
    from .market import price_statistics
    from .verification import enrich_competitors, effective_sample, availability_summary
    from .insights import dashboard_insights, market_insight, channel_insight, promotion_insight, plan_insight

    frame = enrich_competitors(pd.DataFrame(data["competitors"]))
    active = effective_sample(frame)
    stats = price_statistics(active["reference_price"])
    statuses = availability_summary(frame)
    insights = dashboard_insights(data, frame)
    settings, d, c = data["settings"], data["direct"], data["dealer"]
    reduced = data["scenarios"][1]
    threshold = data["coverage_units"]
    threshold_text = f"{threshold:,} 台" if threshold is not None else "无法覆盖"
    baseline_units = settings["scenario_units"]
    to_keep = reduced["维持基准总贡献最低销量"]
    to_keep_text = f"{to_keep:,} 台" if to_keep is not None else "无法维持"
    discount_cover = reduced["覆盖上市投入最低销量"]
    discount_cover_text = f"{discount_cover:,} 台" if discount_cover is not None else "无法覆盖"

    lines = [
        "# 波兰智能清洁新品 GTM 商业分析 | 当前教学情景",
        f"**报价复核日期：{data['as_of']}｜计价单位：PLN｜类别：智能扫拖机器人**",
        "",
        "## 一、已核实公开事实与核验状态",
        "- 波兰官方公布的标准 VAT 为 23%（不保证所有交易一定适用）：https://podatki.gov.pl/en/value-added-tax/general-vat-rules-and-rates",
        f"- 研究竞品 {statuses['total']} 款：有效报价 {statuses['valid']} 款；历史/缺货 {statuses['historic']} 款；待复核 {statuses['pending']} 款。",
        f"- 有效样本中位价：{format_money(stats['median'])}；有效数量 n={stats['n']}，不等于波兰全市场加权均价。",
        "- 原始CSV和SQLite不因核验状态变化而被覆写；数据状态由独立verification_register.csv维护。",
        "- 出现库存冲突或商品缺货的报价不计入首页有效样本中位数；不同功能档次也不能简单视作完全可比。",
        "",
        "## 二、教学情景假设（非企业内部财务数据）",
        f"- 新品终端含税零售价 {format_money(settings['retail_gross'])}；产品成本 {format_money(settings['unit_cost'])}。",
        f"- VAT {format_rate(settings['vat_rate'])}；直营平台费率（以不含税收入为分母）{format_rate(settings['platform_rate'])}。",
        f"- 直营单台物流 {format_money(settings['direct_logistics'])}；直营单台变动推广 {format_money(settings['direct_promotion'])}。",
        f"- 经销品牌供货不含税价 {format_money(settings['supply_net'])}，品牌物流 {format_money(settings['dealer_logistics'])}，渠道支持 {format_money(settings['dealer_support'])}。",
        f"- 固定市场启动预算 {format_money(data['budget_total'])}；假设销量 {baseline_units:,} 台，不是销量预测。",
        "",
        "## 三、商业模型计算结果",
        "### 直营平台与新品定价",
        f"含税终端价 {format_money(d['gross_price'])} → 不含税品牌收入 {format_money(d['net_revenue'])} → 产品毛利 {format_money(d['gross_profit'])}（毛利率 {format_rate(d['gross_margin'])}）→ 直营单台贡献 **{format_money(d['contribution'])}**（贡献率 **{format_rate(d['contribution_margin'])}**）。",
        f"达到目标贡献率 {format_rate(d['target_margin'])} 时，当前费用条件下允许的最大产品成本为 {format_money(d['cost_ceiling'])}。",
        "### 经销供货价值链",
        f"品牌收入按供货不含税价 **{format_money(c['brand_revenue'])}** 计，而非消费者价；品牌单台贡献 **{format_money(c['brand_contribution'])}**；经销商初步价差 {format_money(c['dealer_gross_spread'])} 尚未扣除自有费用，并非经销利润。",
        "### 促销、单位贡献与总贡献",
        f"基准单台贡献 {format_money(d['contribution'])}；降价 10% 后 {format_money(reduced['单台贡献'])}，贡献率 {format_rate(reduced['贡献率'])}。",
        f"按基准 {baseline_units:,} 台的总贡献为目标，降价后的维持销量门槛是 **{to_keep_text}**；降价后覆盖固定上市投入的销量门槛是 **{discount_cover_text}**。这些是公式反推门槛，不代表预计销量。",
        "### Business Plan",
        f"固定上市投入 {format_money(data['budget_total'])}，按直营基准单台贡献覆盖该笔投入需 **{threshold_text}**；预算后余额仅扣指定固定上市预算，**不等于企业净利润**。",
        "",
        "## 四、动态商业判断",
        f"**主要发现：** {insights['finding']}",
        f"**决策含义：** {insights['decision']}",
        f"**待核实：** {insights['verify']}",
        "",
        "## 五、逐商品报价及来源核验",
    ]
    detail = ["### 当前候选定价与完整情景参数"]
    for row in data["pricing"]:
        detail.append(f"- {row['方案']}：含税价 {format_money(row['含税售价'])}；单台贡献 {format_money(row['单台贡献'])}；贡献率 {format_rate(row['贡献率'])}。")
    detail.append(f"- 自定义折扣 {format_rate(settings['scenario_discount'])}；成本涨幅 {format_rate(settings['scenario_cost_rise'])}；平台费率变化 {format_rate(settings['scenario_platform_delta'])}（绝对百分点）；单台推广费用变化 {format_money(settings['scenario_promo_delta'])}。")
    custom = data["scenarios"][-1]
    detail.append(f"- 自定义综合情景：单台贡献 {format_money(custom['单台贡献'])}；总贡献 {format_money(custom['总贡献'])}；扣固定预算余额 {format_money(custom['扣除固定预算余额'])}。")
    detail.append("### 固定预算明细")
    for label, value in data["budget"].items():
        detail.append(f"- {label}：{format_money(value)}。")
    detail.extend(["### 当前销量与预算后余额", "| 假设销量/台 | 总贡献/PLN | 扣固定预算余额/PLN |", "|---:|---:|---:|"])
    for row in data["plan"]:
        detail.append(f"| {row['units']:,} | {row['total_contribution']:,.2f} | {row['after_launch_budget']:,.2f} |")
    position = lines.index("## 四、动态商业判断")
    lines[position:position] = detail + [""]

    for row in frame.to_dict("records"):
        lines.append(f"- {row['brand']} {row['model']}｜{format_money(row['reference_price'])}｜{row['verification_status']}｜来源日 {row['observed_on']}｜复核日 {row.get('verified_on', '')}｜说明：{row.get('verification_note', '')}｜{row['source_url']}")
    lines.extend([
        "",
        "## 六、核实清单、结论边界与方法",
        "- 复核最终结算含税金额、优惠叠加、合同价、库存、VAT适用税率、物流退货、保修及渠道返利。",
        "- 基于公开网页、人工核验登记和确定性的Python规则；不使用付费AI API，不宣称已经自动抓取或企业实际采用。",
        "- 价格中位数仅描述有效报价样本；没有需求弹性、真实销量、客单价和价格接受度数据，无法证明某个价格或渠道在实际经营中最优。",
        "- 本项目严格区分公开事实、教学假设、计算结果与商业解释。",
    ])
    return "\n".join(line for line in lines if line is not None) + "\n"
