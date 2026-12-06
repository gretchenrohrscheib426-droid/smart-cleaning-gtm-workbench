"""纯 Python 可测试财务引擎；所有货币数值单位均为 PLN/台。"""
from dataclasses import dataclass, replace
from math import ceil
from .validations import number, rate, units, validate_supply


@dataclass(frozen=True)
class DirectInputs:
    gross_price: float = 2460.0
    vat_rate: float = 0.23
    product_cost: float = 1200.0
    platform_rate: float = 0.10
    logistics: float = 100.0
    variable_marketing: float = 100.0
    target_contribution_margin: float = 0.20

    def checked(self, *, allow_zero_retail: bool = False) -> "DirectInputs":
        number(self.gross_price, "含税终端售价", allow_zero=allow_zero_retail)
        rate(self.vat_rate, "VAT", max_value=1)
        number(self.product_cost, "产品成本")
        rate(self.platform_rate, "平台费用率", max_value=1)
        number(self.logistics, "单台物流费用")
        number(self.variable_marketing, "单台变动推广费用")
        rate(self.target_contribution_margin, "目标贡献率", max_value=1)
        return self


@dataclass(frozen=True)
class DealerInputs:
    consumer_gross_price: float = 2460.0
    vat_rate: float = 0.23
    brand_supply_net: float = 1650.0
    product_cost: float = 1200.0
    brand_logistics: float = 50.0
    brand_promotion_support: float = 50.0

    def checked(self, *, allow_negative_dealer_spread: bool = False) -> "DealerInputs":
        number(self.consumer_gross_price, "经销商零售含税售价", allow_zero=False)
        rate(self.vat_rate, "VAT")
        number(self.brand_supply_net, "品牌不含税供货价")
        number(self.product_cost, "产品成本")
        number(self.brand_logistics, "品牌承担物流")
        number(self.brand_promotion_support, "品牌渠道支持")
        if not allow_negative_dealer_spread:
            validate_supply(self.brand_supply_net, self.consumer_gross_price / (1 + self.vat_rate))
        return self


def direct_result(inputs: DirectInputs, *, allow_zero_gross: bool = False) -> dict:
    inputs.checked(allow_zero_retail=allow_zero_gross)
    revenue_net = inputs.gross_price / (1 + inputs.vat_rate)
    vat_amount = inputs.gross_price - revenue_net
    gross_profit = revenue_net - inputs.product_cost
    platform_fee = revenue_net * inputs.platform_rate
    contribution = gross_profit - platform_fee - inputs.logistics - inputs.variable_marketing
    cost_ceiling = revenue_net * (1 - inputs.platform_rate - inputs.target_contribution_margin) - inputs.logistics - inputs.variable_marketing
    return {
        "gross_price": inputs.gross_price,
        "vat_rate": inputs.vat_rate,
        "vat_amount": vat_amount,
        "net_revenue": revenue_net,
        "product_cost": inputs.product_cost,
        "gross_profit": gross_profit,
        "gross_margin": gross_profit / revenue_net if revenue_net > 0 else None,
        "platform_rate": inputs.platform_rate,
        "platform_fee": platform_fee,
        "logistics": inputs.logistics,
        "variable_marketing": inputs.variable_marketing,
        "contribution": contribution,
        "contribution_margin": contribution / revenue_net if revenue_net > 0 else None,
        "target_margin": inputs.target_contribution_margin,
        "cost_ceiling": cost_ceiling,
        "cost_ceiling_feasible": cost_ceiling >= 0,
    }


def dealer_result(inputs: DealerInputs, *, allow_negative_dealer_spread: bool = False) -> dict:
    inputs.checked(allow_negative_dealer_spread=allow_negative_dealer_spread)
    consumer_net = inputs.consumer_gross_price / (1 + inputs.vat_rate)
    contribution = inputs.brand_supply_net - inputs.product_cost - inputs.brand_logistics - inputs.brand_promotion_support
    dealer_spread = consumer_net - inputs.brand_supply_net
    return {
        "consumer_gross": inputs.consumer_gross_price,
        "consumer_net": consumer_net,
        "consumer_vat": inputs.consumer_gross_price - consumer_net,
        "brand_revenue": inputs.brand_supply_net,
        "product_cost": inputs.product_cost,
        "brand_logistics": inputs.brand_logistics,
        "brand_support": inputs.brand_promotion_support,
        "brand_contribution": contribution,
        "brand_contribution_margin": contribution / inputs.brand_supply_net if inputs.brand_supply_net > 0 else None,
        "dealer_gross_spread": dealer_spread,
        "dealer_spread_negative": dealer_spread < 0,
        "dealer_spread_note": "仅扣除经销商不含税采购价；未扣除经销商其他费用，非净利润",
    }


def minimum_units_to_cover(fixed_budget: float, unit_contribution: float) -> int | None:
    """固定预算为零时需要0台。正预算且单位贡献非正时无法覆盖。"""
    number(fixed_budget, "固定上市投入")
    if fixed_budget == 0:
        return 0
    if unit_contribution <= 0:
        return None
    return ceil((fixed_budget - 1e-10) / unit_contribution)


def minimum_units_for_total(target_total: float, unit_contribution: float) -> int | None:
    """已知正的目标总贡献，至少销售多少台。非正目标不作销量预测。"""
    if target_total <= 0 or unit_contribution <= 0:
        return None
    return ceil((target_total - 1e-10) / unit_contribution)


def price_result(inputs: DirectInputs, gross_price: float) -> dict:
    return direct_result(replace(inputs, gross_price=number(gross_price, "候选价格", allow_zero=False)))


def cost_scenario(inputs: DirectInputs, cost_multiplier: float) -> dict:
    number(cost_multiplier, "成本倍数")
    return direct_result(replace(inputs, product_cost=inputs.product_cost * cost_multiplier))


def business_balance(unit_contribution: float, units_count: int, fixed_budget: float) -> dict:
    quantity = units(units_count)
    budget = number(fixed_budget, "固定上市预算")
    total = unit_contribution * quantity
    return {
        "units": quantity,
        "unit_contribution": unit_contribution,
        "total_contribution": total,
        "fixed_budget": budget,
        "after_launch_budget": total - budget,
        "coverage_units": minimum_units_to_cover(budget, unit_contribution),
    }
