from dataclasses import replace
import pytest
from core.calculations import DealerInputs, DirectInputs, dealer_result, direct_result
from core.scenarios import compare_channel_at_price
from core.validations import BusinessInputError


def test_dealer_mandatory_case_and_correct_brand_income():
    d=dealer_result(DealerInputs())
    assert d["consumer_net"]==pytest.approx(2000)
    assert d["brand_revenue"]==1650
    assert d["product_cost"]==1200
    assert d["brand_contribution"]==350
    assert d["dealer_gross_spread"]==350
    assert d["dealer_spread_note"]
    assert d["brand_contribution_margin"]==pytest.approx(350/1650)


def test_price_change_does_not_automatically_change_brand_supply_income():
    full=dealer_result(DealerInputs())
    reduced=dealer_result(DealerInputs(consumer_gross_price=2214))
    assert reduced["consumer_net"]==pytest.approx(1800)
    assert reduced["brand_revenue"]==full["brand_revenue"]==1650
    assert reduced["brand_contribution"]==350
    assert reduced["dealer_gross_spread"]==pytest.approx(150)


def test_dealer_negative_spread_is_explicit_flag_in_sensitivity():
    d=dealer_result(DealerInputs(consumer_gross_price=1500),allow_negative_dealer_spread=True)
    assert d["dealer_spread_negative"] is True
    assert d["brand_contribution"]==350
    assert d["dealer_gross_spread"]<0


def test_unreasonable_supply_price_rejected_for_baseline():
    with pytest.raises(BusinessInputError,match="高于"):
        dealer_result(DealerInputs(brand_supply_net=2100))


def test_dealer_cost_higher_than_brand_supply_has_negative_contribution():
    d=dealer_result(DealerInputs(product_cost=1800))
    assert d["brand_contribution"]==-250


def test_both_channel_product_cost_effect_symmetry():
    d=direct_result(DirectInputs())
    c=dealer_result(DealerInputs())
    d2=direct_result(DirectInputs(product_cost=1320))
    c2=dealer_result(DealerInputs(product_cost=1320))
    assert d["contribution"]-d2["contribution"]==120
    assert c["brand_contribution"]-c2["brand_contribution"]==120


def test_channel_price_sensitivity_does_not_double_deduct_dealer_discount():
    case=compare_channel_at_price(DirectInputs(),DealerInputs(),2214)
    assert case["direct_contribution"]==pytest.approx(220)
    assert case["dealer_brand_contribution"]==350
    assert case["dealer_spread"]==pytest.approx(150)


@pytest.mark.parametrize("bad", [None,"",-1,float("nan"),float("inf")])
def test_dealer_bad_supply_inputs(bad):
    with pytest.raises(BusinessInputError):
        dealer_result(DealerInputs(brand_supply_net=bad))
