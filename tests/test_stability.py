from datetime import date, timedelta
import pandas as pd
import pytest
from core.config import DEFAULTS
from core.reporting import build_bundle, report_markdown
from core.database import query_competitors
from core.verification import enrich_competitors, read_verifications, effective_sample, PENDING
from core.validations import BusinessInputError

def test_zero_volume_report_has_no_positive_target_and_no_crash():
    b=build_bundle({**DEFAULTS,"scenario_units":0})
    assert "不计算补量门槛" in report_markdown(b)
    assert b["scenarios"][1]["维持基准总贡献最低销量"] is None

@pytest.mark.parametrize("value",[-1,float("nan"),float("inf"),True])
def test_each_budget_component_is_validated(value):
    with pytest.raises(BusinessInputError):
        build_bundle({**DEFAULTS,"budget_other":value})

@pytest.mark.parametrize("field,value",[("checked_reference_price",1),("verified_on",""),("verified_on","2099-01-01"),("verified_on","2000-01-01"),("price_evidence",""),("stock_evidence",""),("source_url","")])
def test_unsubstantiated_valid_status_is_demoted(field,value):
    checks=read_verifications()
    checks.loc[checks["id"].eq("N01"),field]=value
    frame=enrich_competitors(query_competitors(),checks)
    assert frame.loc[frame["id"].eq("N01"),"verification_status"].iloc[0]==PENDING
    assert "N01" not in set(effective_sample(frame)["id"])

def test_expired_promotion_is_not_effective():
    raw=query_competitors()
    raw.loc[raw["id"].eq("E01"),"promotion_period"]="2000-01-01 至 2000-01-02"
    frame=enrich_competitors(raw)
    assert "E01" not in set(effective_sample(frame)["id"])

def test_infinite_or_foreign_price_is_not_effective():
    frame=enrich_competitors(query_competitors())
    frame.loc[frame["id"].eq("N01"),"reference_price"]=float("inf")
    frame.loc[frame["id"].eq("R01"),"currency"]="EUR"
    assert not set(effective_sample(frame)["id"]) & {"N01","R01"}
