"""定价价格带、可实现成本上限与单位收益敏感性。"""
from __future__ import annotations
from dataclasses import replace
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core.calculations import direct_result
from core.scenarios import compare_price_options
from core.reporting import make_direct
from core.insights import fmt_money, fmt_pct
from core.verification import enrich_competitors
from core.database import query_competitors
from core.market import price_statistics
from core.verification import effective_sample
from ui import setup, params, field, money, pct, metric_card, render_chart, explanation, info_boundary, explain_formulas, validated_bundle, GREEN, BLUE, RED

setup("02 · 新品定价分析", "三档候选价 · 毛利与贡献 · 产品成本上限 · 敏感性",
      question="不同含税售价对单台贡献意味着什么？成本约束能否满足目标？")
with st.expander("调整新品价格、产品成本与目标贡献率", expanded=True):
    a, b, c = st.columns(3)
    with a:
        field("retail_gross", "当前新品含税售价 PLN", minimum=1, step=10)
        field("low_price", "低价方案 PLN", minimum=1, step=10)
    with b:
        field("unit_cost", "假设单台产品成本 PLN", minimum=0, step=10)
        field("mid_price", "中间方案 PLN", minimum=1, step=10)
    with c:
        field("vat_rate", "波兰VAT假设（0.23=23%）", maximum=1, percent=True, step=.01)
        field("target_margin", "目标贡献率（0.20=20%）", maximum=1, percent=True, step=.01)
        field("high_price", "高价方案 PLN", minimum=1, step=10)
    st.caption("平台费、直营物流和单台推广费请到『渠道价值链』页调整；所有页面共享同一参数。")

bundle = validated_bundle()
p = bundle["settings"]
d = bundle["direct"]
rows = bundle["pricing"]
df = pd.DataFrame(rows)
for col, item in zip(st.columns(3), rows):
    with col:
        metric_card(item["方案"], money(item["单台贡献"]), f"含税价 {money(item['含税售价'])} · 贡献率 {pct(item['贡献率'])}")

left, right = st.columns([1.3, 1], gap="large")
with left:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df["方案"], y=df["单台贡献"], name="单台贡献",
                         marker_color=[BLUE, GREEN, "#64748B"], text=df["单台贡献"], texttemplate="%{text:,.0f}"))
    fig.add_trace(go.Scatter(x=df["方案"], y=df["产品毛利"], name="产品毛利", mode="lines+markers",
                             line=dict(color="#D69E38", width=3)))
    fig.add_hline(y=0, line_dash="dash", line_color=RED)
    fig.update_layout(title="候选价对毛利与单台贡献的影响", yaxis_title="PLN/台")
    render_chart(fig, height=345)
with right:
    st.markdown("**目标贡献率下的成本上限**")
    for item in rows:
        feasible = item["目标贡献率下成本上限"] >= 0
        st.write(f"{item['方案']}：上限 **{money(item['目标贡献率下成本上限'])}**" + ("" if feasible else " · 当前目标不可行"))
    if any(x["目标贡献率下成本上限"] < 0 for x in rows):
        st.warning("至少一个候选定价无非负成本可满足目标，需要重新评估目标贡献率或费用。")
    st.caption("候选价用于比较固定成本和费率下的单位经济性；没有价格弹性不能计算最优市场价。")

st.markdown("### 候选价格 · 统一模型结果")
st.dataframe(df, use_container_width=True, hide_index=True,
             column_config={"含税售价": st.column_config.NumberColumn(format="%.0f PLN"),
                            "单台贡献": st.column_config.NumberColumn(format="%.2f PLN"),
                            "目标贡献率下成本上限": st.column_config.NumberColumn(format="%.2f PLN"),
                            "贡献率": st.column_config.NumberColumn(format="%.2f"),
                            "毛利率": st.column_config.NumberColumn(format="%.2f")})

st.markdown("### 售价与产品成本交叉敏感性")
prices = [d["gross_price"] * r for r in (0.85, 0.925, 1.0, 1.075, 1.15)]
costs = [d["product_cost"] * r for r in (0.9, 0.95, 1.0, 1.05, 1.1)]
data = [[direct_result(replace(make_direct(p), gross_price=gross, product_cost=cost))["contribution"] for gross in prices] for cost in costs]
fig2 = go.Figure(go.Heatmap(z=data, x=[f"{x:,.0f}" for x in prices], y=[f"{y:,.0f}" for y in costs],
                             colorscale="RdYlGn", zmid=0, text=[[f"{v:,.0f}" for v in row] for row in data],
                             texttemplate="%{text}", colorbar=dict(title="PLN")))
fig2.update_layout(title="价格 × 成本 → 直营单台贡献（PLN）", xaxis_title="新品含税售价 PLN", yaxis_title="产品成本 PLN")
render_chart(fig2, height=340)

market = effective_sample(enrich_competitors(query_competitors()))
market_stats = price_statistics(market["reference_price"])
hi = max(rows, key=lambda x: x["单台贡献"])
analysis = {
    "finding": f"三档候选价中，{hi['方案']}在其他假设不变时单台贡献最高（{money(hi['单台贡献'])}）；有效竞品报价中位价 {money(market_stats['median'])}。",
    "decision": "较高的单位贡献不必然产生最高总贡献；必须考虑转化率、用户价值和渠道差异。需要分别满足成本上限与合理定位。",
    "verify": "获取需求弹性、目标市场定位、功能配置差异、退货和保修费用，才能评估真实定价取舍。",
}
st.markdown("### 商业解读")
explanation(analysis)
info_boundary()
explain_formulas()
