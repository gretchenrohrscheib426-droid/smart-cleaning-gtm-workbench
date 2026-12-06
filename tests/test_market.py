import pytest
from core.market import price_statistics


def test_numpy_summary_only_for_six_referenced_prices():
    v=price_statistics([1499,1699,1799,2199,2699,2699])
    assert v["n"]==6
    assert v["mean"]==2099
    assert v["median"]==1999
    assert v["q25"]>=1499
    assert v["q75"]<=2699


def test_empty_price_list_cannot_be_falsely_interpreted():
    assert price_statistics([])["median"] is None
    assert price_statistics([None])["n"] == 0


def test_negative_price_rejected():
    with pytest.raises(ValueError):
        price_statistics([-1,10])
