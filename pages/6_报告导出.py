"""保留原八表Excel结构，同时增加核验状态与实时商业报告。"""
from __future__ import annotations
import pandas as pd
import streamlit as st
from core.export_excel import excel_bytes
from core.reporting import report_markdown
from core.verification import availability_summary
from core.insights import dashboard_insights
from ui import setup, validated_bundle, money, metric_card, explanation, info_boundary

setup("06 · 商业分析报告与导出", "页面当前参数 → 同一Python计算包 → Excel公式/快照 + Markdown文字",
      question="如何生成可追溯的商业分析报告，并核验当前参数、计算与公开来源？")
b = validated_bundle()
counts = availability_summary(pd.DataFrame(b["competitors"]))
insights = dashboard_insights(b, pd.DataFrame(b["competitors"]))
for col, row in zip(st.columns(3), [
    ("公开竞品记录", f"{counts['total']} 款 / 有效{counts['valid']}款", "含历史及待核验报价"),
    ("候选价格情景", f"{len(b['pricing'])} 个", "与当前参数同步"),
    ("直营基准单台贡献", money(b["direct"]["contribution"]), "教学计算快照"),
]):
    with col:
        metric_card(*row)

st.markdown("### 当前情景商业摘要")
explanation(insights)

md = report_markdown(b)
try:
    xlsx = excel_bytes(b)
except Exception as exc:
    st.error(f"Excel导出出现错误：{exc}")
    st.stop()

st.markdown("### 导出当前参数对应的成果")
a, c = st.columns(2, gap="large")
with a:
    st.download_button("下载 Excel · 8张工作表", data=xlsx,
        file_name="Smart_Cleaning_GTM_Poland_Analysis.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True, type="primary")
with c:
    st.download_button("下载 Markdown · 中文商业分析报告", data=md.encode("utf-8-sig"),
        file_name="Smart_Cleaning_GTM_中文分析报告.md", mime="text/markdown",
        use_container_width=True)
st.caption("导出使用当前页面共享的全部参数，不会退回默认值；原始文件不被覆盖。")

with st.expander("查看完整商业报告与原始来源", expanded=True):
    st.markdown(md)
with st.expander("Excel审计说明", expanded=False):
    st.markdown("""
- 保留原八表结构：商品报价、参数、定价、两渠道、促销敏感性、Business Plan、动态结论、来源登记。
- 商品表增加独立核验状态、复核日期与问题说明；有效报价统计与页面保持同一口径。
- 工作簿计算列带Excel公式，Python数值快照是**导出时**的校验记录，修改Excel参数后快照不会自动变化。
- 重新从Streamlit导出，才能同步更新文本结论与Python计算快照；Excel/WPS打开后会尝试重新计算公式。
- 原始价格CSV与SQLite已备份，不会因为更改教学参数而覆写。
    """)
info_boundary()
