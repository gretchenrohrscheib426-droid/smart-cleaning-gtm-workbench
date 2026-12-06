import pytest
from core.calculations import DirectInputs, minimum_units_to_cover
from core.scenarios import compare_price_options, scenario_comparison, plan_at_volumes
from core.validations import BusinessInputError


def test_mandatory_discount_scenario_and_break_even():
    rows=scenario_comparison(DirectInputs(),baseline_units=100,fixed_budget=20000)
    base,disc,cost=rows[:3]
    assert base["单台贡献"]==400
    assert base["总贡献"]==40000
    assert disc["含税售价"]==pytest.approx(2214)
    assert disc["单台贡献"]==pytest.approx(220)
    assert disc["贡献率"]==pytest.approx(.1222222222)
    assert disc["贡献降幅"]==pytest.approx(.45)
    assert disc["覆盖上市投入最低销量"]==91
    assert disc["维持基准总贡献最低销量"]==182
    assert cost["单台贡献"]==280


def test_zero_discount_cost_rise_and_no_delta_reproduce_base():
    rows=scenario_comparison(DirectInputs(),discount=0,cost_increase=0,
                             platform_rate_delta=0,marketing_delta=0)
    assert rows[3]["单台贡献"]==rows[0]["单台贡献"]
    assert rows[3]["贡献率"]==rows[0]["贡献率"]


def test_high_discount_cannot_cover_fixed_budget():
    rows=scenario_comparison(DirectInputs(),discount=1,cost_increase=0)
    custom=rows[3]
    assert custom["含税售价"]==0
    assert custom["单台贡献"]<0
    assert custom["贡献率"] is None
    assert custom["覆盖上市投入最低销量"] is None
    assert custom["维持基准总贡献最低销量"] is None


def test_custom_platform_fee_and_marketing_changes():
    rows=scenario_comparison(DirectInputs(), discount=0,cost_increase=0,
                             platform_rate_delta=.02,marketing_delta=20)
    custom=rows[-1]
    assert custom["平台费率"]==pytest.approx(.12)
    assert custom["单台贡献"]==pytest.approx(340)


def test_marketing_decrease_is_allowed_if_final_cost_not_negative():
    rows=scenario_comparison(DirectInputs(),discount=0,cost_increase=0,marketing_delta=-30)
    assert rows[-1]["单台贡献"]==430


@pytest.mark.parametrize("kwargs", [{"discount":-0.1},{"discount":1.1},
     {"cost_increase":-0.1},{"cost_increase":1.1},
     {"platform_rate_delta":-0.2},{"platform_rate_delta":0.95},
     {"marketing_delta":-101},{"baseline_units":-1},{"fixed_budget":-20}])
def test_invalid_scenario_assumptions(kwargs):
    with pytest.raises((ValueError,BusinessInputError)):
        scenario_comparison(DirectInputs(),**kwargs)


def test_budget_volumes_correct_and_zero_volume():
    rows=plan_at_volumes(400,20000,[0,30,50,100,200])
    assert rows[0]["after_launch_budget"]==-20000
    assert rows[2]["after_launch_budget"]==0
    assert rows[3]["after_launch_budget"]==20000
    assert all(x["coverage_units"]==50 for x in rows)


def test_three_price_options_contribution_monotone_given_no_demand():
    rows=compare_price_options(DirectInputs(),{"低":1999,"中":2460,"高":2699})
    assert len(rows)==3
    assert rows[0]["单台贡献"]<rows[1]["单台贡献"]<rows[2]["单台贡献"]
