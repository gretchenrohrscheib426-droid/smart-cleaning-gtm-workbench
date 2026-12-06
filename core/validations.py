"""商业输入的集中式边界检查，拒绝无效值但容许负贡献作为分析结果。"""
import math


class BusinessInputError(ValueError):
    """不符合数值/业务口径的输入。"""


def number(value: object, field: str, *, allow_zero: bool = True) -> float:
    if value is None or isinstance(value, bool) or (isinstance(value, str) and not value.strip()):
        raise BusinessInputError(f"{field}：缺失或不合法的数值")
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise BusinessInputError(f"{field}：必须是数值") from exc
    if not math.isfinite(result):
        raise BusinessInputError(f"{field}：不能为无穷大或 NaN")
    if result < 0 or (not allow_zero and result == 0):
        raise BusinessInputError(f"{field}：{'必须大于零' if not allow_zero else '不能为负数'}")
    return result


def rate(value: object, field: str, *, max_value: float = 1.0) -> float:
    result = number(value, field)
    if result > max_value:
        raise BusinessInputError(f"{field}：不能超过 {max_value:.0%}")
    return result


def units(value: object, field: str = "销量") -> int:
    result = number(value, field)
    if not result.is_integer():
        raise BusinessInputError(f"{field}：必须为整数台数")
    return int(result)


def validate_supply(brand_supply_net: float, customer_net: float) -> None:
    if brand_supply_net > customer_net + 1e-8:
        raise BusinessInputError(
            "经销商不含税采购价高于不含税终端零售价；应调整供货价或终端价。"
            "如需讨论倒挂促销，请在敏感性测算中单独解释经销商负价差。"
        )
