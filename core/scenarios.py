"""定价、促销、成本、渠道与固定预算情景。全部数值为条件测算，非真实销量预测。"""
from dataclasses import replace
import math
from .validations import BusinessInputError
from .calculations import (
    DirectInputs, DealerInputs, direct_result, dealer_result,
    minimum_units_for_total, minimum_units_to_cover, business_balance,
)
from .validations import rate, units, number


def compare_price_options(inputs: DirectInputs, prices: dict[str, float]) -> list[dict]:
    rows = []
    for label, gross in prices.items():
        result = direct_result(replace(inputs, gross_price=gross))
        rows.append({"方案": label, "含税售价": gross, "不含税收入": result["net_revenue"],
                     "产品毛利": result["gross_profit"], "毛利率": result["gross_margin"],
                     "平台费用": result["platform_fee"], "单台贡献": result["contribution"],
                     "贡献率": result["contribution_margin"], "目标贡献率下成本上限": result["cost_ceiling"]})
    return rows


def scenario_comparison(inputs: DirectInputs, *, baseline_units: int = 100, fixed_budget: float = 20000,
                        discount: float = 0.10, cost_increase: float = 0.10,
                        platform_rate_delta: float = 0, marketing_delta: float = 0) -> list[dict]:
    rate(discount, "促销折扣率")
    rate(cost_increase, "成本上涨率")
    # 平台费率变化使用绝对百分点（+0.02表示上升2pp）
    if isinstance(marketing_delta, bool) or not isinstance(marketing_delta, (int, float)) or not math.isfinite(marketing_delta):
        raise BusinessInputError("推广费用变化必须为有限数值")
    number(inputs.variable_marketing + marketing_delta, "变化后单台推广费用")
    if not -1 <= platform_rate_delta <= 1:
        raise ValueError("平台费率变化必须在-100pp 至+100pp之间")
    rate(inputs.platform_rate + platform_rate_delta, "变化后平台费率")
    n = units(baseline_units)
    budget = number(fixed_budget, "固定上市投入")
    base = direct_result(inputs)
    cases = {
        "基准": inputs,
        "降价10%": replace(inputs, gross_price=inputs.gross_price * 0.90),
        "成本上涨10%": replace(inputs, product_cost=inputs.product_cost * 1.10),
        "自定义综合情景": replace(inputs, gross_price=inputs.gross_price * (1 - discount),
                                  product_cost=inputs.product_cost * (1 + cost_increase),
                                  platform_rate=inputs.platform_rate + platform_rate_delta,
                                  variable_marketing=inputs.variable_marketing + marketing_delta),
    }
    out = []
    baseline_total = base["contribution"] * n
    for name, current in cases.items():
        # 100%折扣时允许零售价：贡献率无分母，返回None，不做除零。
        zero_retail = current.gross_price == 0
        value = direct_result(current, allow_zero_gross=zero_retail)
        contribution = value["contribution"]
        out.append({
            "情景": name,
            "含税售价": 0.0 if zero_retail else value["gross_price"],
            "产品成本": value["product_cost"],
            "平台费率": value["platform_rate"],
            "变动推广费": value["variable_marketing"],
            "单台贡献": contribution,
            "贡献率": None if zero_retail else value["contribution_margin"],
            "贡献变化": contribution - base["contribution"],
            "贡献降幅": (base["contribution"] - contribution) / base["contribution"] if base["contribution"] > 0 else None,
            "测算销量": n,
            "总贡献": contribution * n,
            "维持基准总贡献最低销量": minimum_units_for_total(baseline_total, contribution),
            "覆盖上市投入最低销量": minimum_units_to_cover(budget, contribution),
            "扣除固定预算余额": contribution * n - budget,
        })
    return out


def compare_channel_at_price(direct: DirectInputs, dealer: DealerInputs, retail_gross: float) -> dict:
    dr = direct_result(replace(direct, gross_price=retail_gross))
    dl = dealer_result(replace(dealer, consumer_gross_price=retail_gross), allow_negative_dealer_spread=True)
    return {"gross_price": retail_gross, "direct_contribution": dr["contribution"],
            "dealer_brand_contribution": dl["brand_contribution"],
            "dealer_spread": dl["dealer_gross_spread"]}


def plan_at_volumes(unit_contribution: float, budget: float, quantities: list[int]) -> list[dict]:
    return [business_balance(unit_contribution, qty, budget) for qty in quantities]
