import math
from dataclasses import replace
import pytest
from core.calculations import DirectInputs, direct_result, minimum_units_to_cover, minimum_units_for_total, business_balance
from core.validations import BusinessInputError, number, rate, units


def test_mandatory_ecommerce_baseline():
    d=direct_result(DirectInputs())
    assert d["gross_price"] == 2460
    assert d["net_revenue"] == pytest.approx(2000)
    assert d["vat_amount"] == pytest.approx(460)
    assert d["gross_profit"] == pytest.approx(800)
    assert d["gross_margin"] == pytest.approx(.4)
    assert d["platform_fee"] == pytest.approx(200)
    assert d["contribution"] == pytest.approx(400)
    assert d["contribution_margin"] == pytest.approx(.2)
    assert d["cost_ceiling"] == pytest.approx(1200)
    assert minimum_units_to_cover(20000,d["contribution"]) == 50


def test_zero_fee_conditions():
    d=direct_result(DirectInputs(platform_rate=0,logistics=0,variable_marketing=0))
    assert d["contribution"] == pytest.approx(800)
    assert d["contribution_margin"] == pytest.approx(.4)


def test_product_cost_exceeds_revenue_results_in_loss_not_exception():
    d=direct_result(DirectInputs(product_cost=2300))
    assert d["gross_profit"] == -300
    assert d["contribution"] == -700
    assert minimum_units_to_cover(20000,d["contribution"]) is None


def test_budget_zero_edge():
    assert minimum_units_to_cover(0,400)==0
    assert minimum_units_to_cover(0,-1)==0
    assert minimum_units_to_cover(0,0)==0
    assert minimum_units_to_cover(1,0) is None
    assert minimum_units_to_cover(1,-100) is None
    assert minimum_units_to_cover(0.01,0.01)==1


def test_round_up_units_not_understate_need():
    assert minimum_units_to_cover(20000,220)==91
    assert minimum_units_for_total(40000,220)==182
    assert minimum_units_for_total(0,220) is None
    assert minimum_units_for_total(1,-1) is None


@pytest.mark.parametrize("invalid", [-1,float('nan'), float('inf'), None, '', 'abc', True])
def test_invalid_cost_inputs_are_rejected(invalid):
    with pytest.raises(BusinessInputError):
        direct_result(replace(DirectInputs(),product_cost=invalid))


@pytest.mark.parametrize("vat,fee", [(-.01,.1),(1.01,.1),(.23,-.01),(.23,1.1)])
def test_tax_fee_rate_bounds(vat,fee):
    with pytest.raises(BusinessInputError):
        direct_result(DirectInputs(vat_rate=vat,platform_rate=fee))


def test_rate_0_and_100_supported():
    assert direct_result(DirectInputs(vat_rate=0))["net_revenue"]==2460
    assert direct_result(DirectInputs(platform_rate=1))["platform_fee"]==2000
    assert direct_result(DirectInputs(vat_rate=1))["net_revenue"]==1230


def test_price_zero_rejected_in_base_but_supported_in_extreme_discount():
    with pytest.raises(BusinessInputError):
        direct_result(DirectInputs(gross_price=0))
    zero=direct_result(DirectInputs(gross_price=0),allow_zero_gross=True)
    assert zero["net_revenue"]==0
    assert zero["contribution"]==-1400
    assert zero["contribution_margin"] is None
    assert zero["gross_margin"] is None


def test_all_negative_and_missing_quantities_guarded():
    with pytest.raises(BusinessInputError):
        business_balance(400,-2,20000)
    with pytest.raises(BusinessInputError):
        business_balance(400,1.5,20000)
    with pytest.raises(BusinessInputError):
        business_balance(400,10,-20)
    assert business_balance(400,100,20000)["after_launch_budget"]==20000


def test_target_margin_cost_ceiling_can_be_negative():
    d=direct_result(DirectInputs(gross_price=100,product_cost=1200,platform_rate=1,target_contribution_margin=1))
    assert d["cost_ceiling"]<0
    assert not d["cost_ceiling_feasible"]
