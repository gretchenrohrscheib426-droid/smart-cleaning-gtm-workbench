"""商业解读规则引擎：所有文字从当前bundle的数值生成，不写死基准数字。"""
from __future__ import annotations
from .market import price_statistics
from .verification import effective_sample, availability_summary


def fmt_money(value: float | None) -> str:
    return "不适用" if value is None else f"{value:,.0f} PLN"


def fmt_pct(value: float | None) -> str:
    return "不适用" if value is None else f"{value:.1%}"


def market_insight(frame, hypothetical_price: float) -> dict[str, str]:
    active = effective_sample(frame)
    stats = price_statistics(active["reference_price"])
    if not stats["n"]:
        return {"finding": "目前没有通过核验的同币种有效价格样本。", "decision": "暂不以报价均值或中位数锚定新品价格。", "verify": "人工复核商品规格、库存及结算价格。"}
    median = stats["median"]
    relative = (hypothetical_price / median - 1) if median else None
    if relative is None:
        place = "暂不能比较价格位置"
    elif relative > 0.005:
        place = f"高于有效样本中位价 {abs(relative):.1%}"
    elif relative < -0.005:
        place = f"低于有效样本中位价 {abs(relative):.1%}"
    else:
        place = "与有效样本中位价接近"
    counts = availability_summary(frame)
    return {
        "finding": f"现有 {stats['n']} 款有效报价样本，中位价 {fmt_money(median)}；假设新品 {fmt_money(hypothetical_price)}，{place}。",
        "decision": "候选定价应结合配置档次、服务与保修、渠道毛利、产品成本和用户支付意愿验证；不能以少量报价代替整个市场。",
        "verify": f"另有 {counts['historic']} 款历史/缺货及 {counts['pending']} 款待复核报价未进入中位数；需复核结算价、库存、VAT与活动期限。",
    }


def promotion_insight(base: dict, discounted: dict, baseline_units: int) -> dict[str, str]:
    a = base["单台贡献"]
    b = discounted["单台贡献"]
    diff = b - a
    if baseline_units == 0:
        return {"finding": f"基准销量为0台，基准总贡献为0 PLN；降价10%后单台贡献 {fmt_money(b)}。",
                "decision": "当前没有正的目标总贡献，不计算补量门槛；请设置正销量后再比较。",
                "verify": "销量为教学情景假设，需要真实需求与价格弹性数据验证。"}
    if a > 0 and b > 0:
        need = discounted["维持基准总贡献最低销量"]
        more = None if need is None else need - baseline_units
        return {
            "finding": f"降价10%情景：单台贡献由 {fmt_money(a)} 变为 {fmt_money(b)}，变化 {fmt_money(diff)}（{fmt_pct((b-a)/a)}）。",
            "decision": f"原测算销量 {baseline_units:,} 台对应的总贡献若要保持，降价情景需至少 {need:,} 台（增加 {more:,} 台）。这是补量门槛而非销量预测。",
            "verify": "需要价格弹性、广告投入及平台费变动的真实数据，才能判断促销能否带来足够的增量订单。",
        }
    if b <= 0:
        return {"finding": f"降价10%后单台贡献为 {fmt_money(b)}，单位经济性不为正。", "decision": "即使销量增加，也无法靠该情景的单位贡献覆盖正的固定投入。", "verify": "优先核对折扣分摊、成本和渠道补贴，而非据此推断市场表现。"}
    return {"finding": f"当前基准单台贡献 {fmt_money(a)}，降价情景 {fmt_money(b)}。", "decision": "基准非正，不能使用正常正贡献补量结论。", "verify": "需要复核基准成本与合同条件。"}


def channel_insight(d: dict, c: dict) -> dict[str, str]:
    delta = d["contribution"] - c["brand_contribution"]
    stronger = "直营" if delta > 0 else "经销" if delta < 0 else "两者相同"
    return {
        "finding": f"直营单台贡献 {fmt_money(d['contribution'])}；经销品牌单台贡献 {fmt_money(c['brand_contribution'])}；二者差额 {fmt_money(abs(delta))}。",
        "decision": f"当前教学条款下{stronger}的单台贡献{'较高' if delta else ''}，但不能据此判断真实渠道更优：渠道销量、退货和服务成本可能不同。",
        "verify": "确认经销合同供货价、促销补贴分担、返利、保修责任、支付费与履约费用。",
    }


def plan_insight(budget: float, contribution: float, coverage: int | None) -> dict[str, str]:
    if coverage is None:
        decision = "由于单台贡献非正，增加销量不能覆盖正的固定上市投入。"
    else:
        decision = f"在假设单台贡献不变的前提下，至少需要 {coverage:,} 台覆盖该笔指定预算；这不是销量预测，也不是企业整体盈亏平衡。"
    return {
        "finding": f"固定上市预算 {fmt_money(budget)}，直营单台贡献 {fmt_money(contribution)}。",
        "decision": decision,
        "verify": "核查实际预算可支配额度、投放排期、经销渠道分担和销量可达性；预算后余额不等于净利润。",
    }


def dashboard_insights(bundle: dict, frame) -> dict:
    stats = market_insight(frame, bundle["settings"]["retail_gross"])
    promo = promotion_insight(bundle["scenarios"][0], bundle["scenarios"][1], int(bundle["settings"]["scenario_units"]))
    channel = channel_insight(bundle["direct"], bundle["dealer"])
    plan = plan_insight(bundle["budget_total"], bundle["direct"]["contribution"], bundle["coverage_units"])
    return {
        "finding": stats["finding"] + " " + promo["finding"],
        "decision": promo["decision"] + " " + channel["decision"] + " " + plan["decision"],
        "verify": stats["verify"] + " " + promo["verify"],
        "market": stats, "promotion": promo, "channel": channel, "plan": plan,
    }
