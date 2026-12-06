"""固定上市预算、覆盖销量及不同销量情景的品牌贡献。"""
from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from core.config import BUDGET_FIELDS
from core.calculations import business_balance, minimum_units_to_cover
from core.insights import plan_insight
from ui import (setup, field, params, money, metric_card, explanation,
                render_chart, validated_bundle, info_boundary, explain_formulas, BLUE, GREEN, RED)

setup("05 · Business Plan 与上市预算", "上市固定费用 · 销量情景 · 预算覆盖门槛",
      question="当前单位经济性需要多少台才能覆盖指定上市投入？")
with st.expander("编辑固定上市预算 · PLN", expanded=True):
    left, right = st.columns(2)
    for i, (key, label) in enumerate(BUDGET_FIELDS.items()):
        with (left if i % 2 == 0 else right):
            field(key, label, step=500)
    field("scenario_units", "当前销量情景（台，非预测）", int_value=True, maximum=1000000, step=10)
st.caption("KOL、社媒、视频与线下费用是固定上市预算；单台变动推广费已在直营贡献中扣除，不能重复扣除。")

b = validated_bundle()
p = b["settings"]
unit = b["direct"]["contribution"]
budget = b["budget_total"]
cover = b["coverage_units"]
for col, card in zip(st.columns(3), [
    ("固定上市投入总额", money(budget), "五项预算汇总"),
    ("直营单台贡献", money(unit), "已扣单台变动费"),
    ("覆盖上市预算需销量", "无法覆盖" if cover is None else f"{cover:,} 台", "模型反推门槛 · 非预测"),
]):
    with col:
        metric_card(*card)

left, right = st.columns([1, 1.4], gap="large")
with left:
    st.markdown("### 预算结构")
    budgets = pd.DataFrame([{"用途": label, "预算 PLN": float(p[key])} for key, label in BUDGET_FIELDS.items()])
    st.dataframe(budgets, hide_index=True, use_container_width=True,
                 column_config={"预算 PLN": st.column_config.NumberColumn(format="%.0f")})
    if budget > 0:
        fig = go.Figure(go.Pie(labels=budgets["用途"], values=budgets["预算 PLN"], hole=.58,
                               marker=dict(colors=[BLUE, GREEN, "#64748B", "#D6A34E", "#A5B4FC"])))
        fig.update_layout(title="上市固定预算构成", showlegend=True)
        render_chart(fig, height=340)
    else:
        st.info("预算为 0 PLN，因此不显示没有意义的占比图。")
with right:
    st.markdown("### 销量与贡献覆盖")
    current = int(p["scenario_units"])
    dynamic = max((cover or 50), current, 1)
    quantities = sorted(set([0, current, int(dynamic*.5), int(dynamic*.75), dynamic, int(dynamic*1.25), int(dynamic*1.5)]))
    rows = [business_balance(unit, q, budget) for q in quantities]
    frame = pd.DataFrame(rows)
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(x=frame["units"], y=frame["total_contribution"], name="累计总贡献", mode="lines+markers", line=dict(color=GREEN,width=3)))
    fig2.add_trace(go.Scatter(x=frame["units"], y=frame["after_launch_budget"], name="预算后余额", mode="lines+markers", line=dict(color=BLUE,width=2,dash="dash")))
    fig2.add_hline(y=0, line_color=RED, line_dash="dot")
    fig2.add_hline(y=budget, line_color="#C68E42", line_dash="dash", annotation_text="固定上市预算")
    fig2.update_layout(title="单位贡献恒定时的销量情景", xaxis_title="情景销量（台）", yaxis_title="PLN")
    render_chart(fig2, height=345)
    st.dataframe(frame.rename(columns={"units": "情景销量", "unit_contribution": "单台贡献", "total_contribution": "总贡献",
                                     "fixed_budget": "固定预算", "after_launch_budget": "预算后余额", "coverage_units": "覆盖门槛"}),
                 hide_index=True, use_container_width=True)

st.markdown("### 固定预算敏感性")
shifts = []
for factor in (.5, .75, 1, 1.25, 1.5, 2):
    revised = budget*factor
    shifts.append({"预算倍率": f"{factor:.0%}", "固定预算 PLN": revised,
                   "覆盖该预算需销量": minimum_units_to_cover(revised, unit)})
st.dataframe(pd.DataFrame(shifts), hide_index=True, use_container_width=True,
             column_config={"固定预算 PLN": st.column_config.NumberColumn(format="%.0f")})

st.markdown("### 上市经营判断")
explanation(plan_insight(budget, unit, cover))
st.caption("这里的『预算后余额』仅为单位贡献汇总减去指定固定上市预算，未纳入其它固定经营开支、税金和研发费用；并非企业净利润。")
info_boundary()
explain_formulas()
