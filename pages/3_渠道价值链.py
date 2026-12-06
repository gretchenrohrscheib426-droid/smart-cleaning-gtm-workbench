"""两种渠道的品牌经济性，所有图表取自原有纯Python核算引擎。"""
from __future__ import annotations
from dataclasses import replace
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core.calculations import direct_result, dealer_result
from core.reporting import make_direct, make_dealer
from core.scenarios import compare_channel_at_price
from core.insights import channel_insight
from ui import (setup, params, field, money, pct, metric_card,
                render_chart, explanation, validated_bundle, info_boundary, explain_formulas, GREEN, BLUE, RED)

setup("03 · 直营与经销渠道价值链", "消费者价格 ≠ 经销品牌收入 · 成本分担 · 单台品牌贡献",
      question="同样的消费者售价，为何直营与经销模式下品牌收入、贡献不同？")
with st.expander("渠道费率、物流与供货条款 · 调整当前情景", expanded=True):
    a, b = st.columns(2)
    with a:
        st.markdown("**A / 直营平台**")
        field("platform_rate", "平台费率（占不含税收入）", maximum=1, percent=True, step=.01)
        field("direct_logistics", "品牌直营单台物流 PLN", step=10)
        field("direct_promotion", "直营单台变动推广 PLN", step=10)
    with b:
        st.markdown("**B / 经销供货**")
        field("supply_net", "品牌不含税供货价 PLN", step=10)
        field("dealer_logistics", "品牌经销单台物流 PLN", step=10)
        field("dealer_support", "品牌单位渠道推广支持 PLN", step=10)
    st.caption("终端含税价、产品成本及VAT由『新品定价』管理；更改供货价不会改变终端售价。")

b = validated_bundle()
d, c = b["direct"], b["dealer"]
for col, card in zip(st.columns(4), [
    ("直营品牌不含税收入", money(d["net_revenue"]), "模型测算 · 每台"),
    ("经销品牌供货净收入", money(c["brand_revenue"]), "教学合同假设 · 每台"),
    ("直营单台贡献", money(d["contribution"]), "直营渠道模型"),
    ("经销品牌单台贡献", money(c["brand_contribution"]), "经销渠道模型"),
]):
    with col:
        metric_card(*card)

st.markdown("### 品牌价值链拆解 · 金额 PLN/台")
left, right = st.columns(2, gap="large")
waterfalls = [
    ("A · 平台直营品牌", ["品牌不含税收入", "产品成本", "平台费", "物流费用", "变动推广", "单台贡献"],
     [d["net_revenue"], -d["product_cost"], -d["platform_fee"], -d["logistics"], -d["variable_marketing"], 0],
     ["absolute", "relative", "relative", "relative", "relative", "total"]),
    ("B · 经销供货品牌", ["品牌供货收入", "产品成本", "品牌物流", "品牌渠道支持", "单台贡献"],
     [c["brand_revenue"], -c["product_cost"], -c["brand_logistics"], -c["brand_support"], 0],
     ["absolute", "relative", "relative", "relative", "total"]),
]
for col, (name, labels, values, measures) in zip((left, right), waterfalls):
    with col:
        fig = go.Figure(go.Waterfall(x=labels, y=values, measure=measures, orientation="v",
            connector=dict(line=dict(color="#94A3B8")),
            increasing=dict(marker=dict(color=GREEN)),
            decreasing=dict(marker=dict(color="#D99077")),
            totals=dict(marker=dict(color=BLUE))))
        fig.update_layout(title=name, showlegend=False, yaxis_title="品牌金额（PLN/台）", xaxis_tickangle=-25)
        render_chart(fig, height=400)

st.markdown("### 收入归属与成本承担")
compare = pd.DataFrame([
    ("消费者含税价", d["gross_price"], c["consumer_gross"]),
    ("品牌不含税收入", d["net_revenue"], c["brand_revenue"]),
    ("产品成本", d["product_cost"], c["product_cost"]),
    ("平台费", d["platform_fee"], 0),
    ("品牌承担物流", d["logistics"], c["brand_logistics"]),
    ("品牌变动推广/支持", d["variable_marketing"], c["brand_support"]),
    ("品牌单台贡献", d["contribution"], c["brand_contribution"]),
], columns=["指标", "直营平台 · PLN", "经销供货 · PLN"])
st.dataframe(compare, hide_index=True, use_container_width=True,
             column_config={"直营平台 · PLN": st.column_config.NumberColumn(format="%.2f"),
                            "经销供货 · PLN": st.column_config.NumberColumn(format="%.2f")})
st.caption(f"经销商不含税终端收入 {money(c['consumer_net'])}，扣进货价后初步价差 {money(c['dealer_gross_spread'])}；尚未扣经销商自身费用，不能视为净利润。")

st.markdown("### 渠道敏感性：固定供货价下终端促销如何影响品牌？")
a, bcol = st.columns(2)
with a:
    span = st.slider("终端含税价变化范围（±%）", min_value=5, max_value=40, step=5, value=20)
with bcol:
    cost_change = st.slider("品牌产品成本上涨（%）", min_value=0, max_value=50, step=5, value=10)
direct, dealer = make_direct(params()), make_dealer(params())
points = []
for x in range(-span, span + 1, 5):
    row = compare_channel_at_price(direct, dealer, direct.gross_price * (1+x/100))
    points.append((x, row["direct_contribution"], row["dealer_brand_contribution"], row["dealer_spread"]))
result = pd.DataFrame(points, columns=["终端价变化%", "直营单台贡献", "经销品牌单台贡献", "经销商初步价差"])
fig = go.Figure()
fig.add_trace(go.Scatter(x=result["终端价变化%"], y=result["直营单台贡献"], mode="lines+markers", name="直营品牌贡献", line=dict(color=GREEN, width=3)))
fig.add_trace(go.Scatter(x=result["终端价变化%"], y=result["经销品牌单台贡献"], mode="lines+markers", name="经销品牌贡献（固定供货价）", line=dict(color=BLUE, width=3, dash="dash")))
fig.add_hline(y=0, line_color=RED, line_dash="dot")
fig.update_layout(title="终端价格变化与品牌贡献（渠道条款不变）", xaxis_title="终端价格变化（%）", yaxis_title="PLN/台")
render_chart(fig, height=360)
up_d = direct_result(replace(direct, product_cost=direct.product_cost*(1+cost_change/100)))
up_c = dealer_result(replace(dealer, product_cost=dealer.product_cost*(1+cost_change/100)))
st.write(f"产品成本上升 {cost_change}%：直营贡献 {money(up_d['contribution'])}；经销品牌贡献 {money(up_c['brand_contribution'])}。")
if (result["经销商初步价差"] < 0).any():
    st.warning("部分终端促销假设会令经销商初步价差为负；实际应核实促销承担方与合同条款。品牌收入此处保持供货价不变。")

st.markdown("### 渠道判断")
explanation(channel_insight(d, c))
info_boundary()
explain_formulas()
