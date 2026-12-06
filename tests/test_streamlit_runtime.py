import subprocess
import sys
from pathlib import Path

def test_actual_streamlit_runtime_pages_legacy_sessions_and_callbacks():
    root=Path(__file__).resolve().parents[1]
    proc=subprocess.run([sys.executable,str(root/'scripts/real_ui_check.py')],cwd=root,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=120)
    assert proc.returncode==0, proc.stdout+proc.stderr
