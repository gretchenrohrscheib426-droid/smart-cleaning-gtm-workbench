# 波兰智能清洁新品 GTM 商业分析工作台

Smart Cleaning GTM Pricing & Business Planning Workbench

基于六款公开竞品报价与明确教学假设的交互式分析：市场研究、新品定价、直营/经销价值链、促销敏感性、Business Plan及Excel/Markdown导出。

GitHub 仓库：https://github.com/gretchenrohrscheib426-droid/smart-cleaning-gtm-workbench

## 在线访问

当前尚未完成云端部署。此处仅在取得平台真实网址并通过匿名浏览器验收后更新。

## 本地运行

普通CPython 3.13（不要使用free-threaded解释器）。依赖版本为Streamlit1.68.0、Pandas2.3.3、NumPy2.5.5、Plotly6.9.0、OpenPyXL3.1.5，与原工作台一致。

```powershell
py -3.13 setup_environment.py
.\.venv-v2\Scripts\python.exe -m streamlit run app.py
```

Windows也可依次双击安装环境.bat和启动工作台.bat。Linux可以使用普通venv安装requirements.txt，执行python -m streamlit run app.py。

## 数据与计算边界

data/competitors.csv与SQLite包含6款Narwal、Ecovacs、Roborock公开网页报价；source_register.csv、verification_register.csv与独立audit记录保存链接、日期、库存证据及核验状态。
报价仅描述特定页面样本，不代表波兰市场规模、份额或平均成交价。成本、供货价、预算、销量及平台费等内部经营参数均为教学假设，无企业内部真实经营或客户数据。标准VAT23%为公开税务参考，具体交易须核实。
有效报价须通过币种、日期、证据及价格一致性检查，30天或已知活动过期后需重新核验，未核验报价不会冒充实时价格。

默认模型：净收入2000、直营贡献400、经销贡献350 PLN；固定预算覆盖50台；降价10%贡献220、预算覆盖91、维持原100台总贡献需182台。均为条件测算，不是销售预测或经营业绩。

## 云端部署配置

平台：免费的Streamlit Community Cloud（https://share.streamlit.io/）。仓库已创建；公网URL待平台部署确认，不使用付费API、服务器或域名。
Branch: main；Main file path: app.py；Advanced settings → Python version: 3.13；不需要Secrets或packages.txt。
运行依赖仅requirements.txt中的5项；测试另用requirements-test.txt。公开仓库不包含本地环境、缓存、备份、个人材料或历史输出。
部署后在Settings → Sharing确认Who can view this app为This app is public and searchable，并在未登录的新浏览器会话验收。

## SQLite、会话和导出

随仓库提供的数据库只读查询；数据库缺失时从CSV建立内存SQLite，无需写入仓库或永久磁盘。用户只能修改其独立session_state情景，不写回公开报价；云端重启后恢复默认参数。
Excel通过BytesIO和download_button在内存生成，Markdown同样使用当前会话参数；不同访客不会写入共享导出文件。

## 测试与维护

```sh
python -m pip install -r requirements-test.txt
python -m compileall -q app.py ui.py core pages tests scripts
python -m pytest -q
```

提交代码到部署分支将触发Community Cloud更新；依赖更新需重新安装。请先运行测试，避免修改经过验证的财务口径。
缺模块：核对根目录requirements.txt；数据找不到：保持core、pages、data大小写和文件名，勿单独上传app.py；数据库权限错误：查询使用只读或内存回退，无需持久化共享写入；启动失败：核对Python3.13并查看Manage app日志；休眠后点击唤醒并等待重新启动，再用匿名会话复验。

部署状态、Python/依赖安装、首页六页、参数、下载及匿名访问均应以实际执行记录为准。
