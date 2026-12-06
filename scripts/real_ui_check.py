from pathlib import Path
import json, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from streamlit.testing.v1 import AppTest
checks=[]
def good(a,name):
    assert not a.exception, [x.message for x in a.exception]
    assert len(a.radio)==0
    assert "gtm_mode" not in a.session_state
    for kind in (a.markdown,a.caption,a.info):
        for item in kind:
            assert all(word not in item.value for word in ("工作台模式","HR 展示","完整分析"))
    checks.append(name)

for legacy in [None,"HR 展示","完整分析","unknown"]:
    suffix="fresh" if legacy is None else "legacy:"+legacy
    a=AppTest.from_file(str(ROOT/'app.py'),default_timeout=30)
    if legacy is not None:a.session_state['gtm_mode']=legacy
    a.run();good(a,suffix+' 首页')
    assert len(a.metric)==4
    assert len(a.multiselect)==3
    assert any(m.label=="直营单台贡献" and m.value=="400 PLN" for m in a.metric)
    for path in sorted((ROOT/'pages').glob('*.py')):
        code='import streamlit as st\nfrom ui import init_state, sidebar\ninit_state()\nsidebar()\nexec(compile(open('+repr(str(path))+',encoding="utf-8").read(),'+repr(str(path))+',"exec"))'
        a=AppTest.from_string(code,default_timeout=30)
        if legacy is not None:a.session_state['gtm_mode']=legacy
        a.run();good(a,suffix+' '+path.name)
        expected={"1_":0,"2_":7,"3_":6,"4_":5,"5_":6,"6_":0}[path.name[:2]]
        assert len(a.number_input)==expected
        if path.name.startswith('1_'):
            assert len(a.multiselect)==4
        if legacy is not None:continue
        if path.name.startswith('1_'):
            a.multiselect[0].set_value(['Narwal']).run();good(a,'筛选动态中位数')
            assert any(m.value=='1,499 PLN' for m in a.metric)
            a.multiselect[0].set_value([]).run();good(a,'空筛选提示')
            assert a.info
        if path.name.startswith('2_'):
            a.number_input(key='_gtmw_retail_gross').set_value(3075.).run();good(a,'售价回调')
            assert a.session_state['gtm_params']['retail_gross']==3075.
            # A stale key injected into a live session is removed without changing parameters.
            a.session_state['gtm_mode']='HR 展示'
            a.run();good(a,'旧会话迁移保留现有参数')
            assert a.session_state['gtm_params']['retail_gross']==3075.
            assert len(a.number_input)==7
            a.button[0].click().run();good(a,'恢复默认')
            assert a.session_state['gtm_params']['retail_gross']==2460.
        if path.name.startswith('4_'):
            a.number_input(key='_gtmw_scenario_units').set_value(0).run();good(a,'零销量回调')
            assert a.session_state['gtm_params']['scenario_units']==0
            a.number_input(key='_gtmw_scenario_discount').set_value(1.).run();good(a,'100%折扣')
        if path.name.startswith('5_'):
            for key in ['budget_kol','budget_social','budget_video','budget_event','budget_other']:
                a.number_input(key='_gtmw_'+key).set_value(0.).run()
            good(a,'零预算');assert any(m.value=='0 台' for m in a.metric)
(ROOT/'outputs').mkdir(exist_ok=True)
(ROOT/'outputs/real_ui_check.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
print('PASS',len(checks),'real Streamlit single-workbench checks')
