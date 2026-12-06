"""Windows V2 environment setup. Never reuses or removes the original .venv."""
from pathlib import Path
import os
import subprocess
import sys
import sysconfig

ROOT = Path(__file__).resolve().parent
ENV = ROOT / '.venv-v2'
PY = ENV / 'Scripts' / 'python.exe'

def compatible(executable):
    probe = subprocess.run([str(executable), '-c', 'import sys,sysconfig; sys.exit(not ((3,11)<=sys.version_info[:2]<=(3,13) and not sysconfig.get_config_var("Py_GIL_DISABLED")))'], capture_output=True)
    return probe.returncode == 0

def run(args, log):
    print('RUN:', subprocess.list2cmdline(list(map(str,args))), flush=True)
    proc = subprocess.Popen(list(map(str,args)), cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8', errors='replace', env={**os.environ, 'PYTHONUTF8':'1'})
    for line in proc.stdout:
        print(line, end='', flush=True)
        log.write(line)
        log.flush()
    if proc.wait():
        raise RuntimeError('Command failed. See outputs/install_environment.log; check network, pip index and compatible wheels.')

def main():
    if not compatible(sys.executable):
        raise RuntimeError('Use standard CPython 3.11/3.12/3.13, not python3.13t.exe. Existing Python installations are preserved.')
    (ROOT/'outputs').mkdir(exist_ok=True)
    with (ROOT/'outputs/install_environment.log').open('a',encoding='utf-8') as log:
        if not PY.exists():
            if ENV.exists():
                raise RuntimeError('.venv-v2 exists but has no Python. Preserve/rename it before retrying.')
            run([sys.executable,'-m','venv',ENV],log)
        if not compatible(PY):
            raise RuntimeError('.venv-v2 is incompatible; preserve/rename it before creating a new environment.')
        req = 'requirements-lock.txt' if (ROOT/'requirements-lock.txt').exists() else 'requirements.txt'
        run([PY,'-m','pip','install','--only-binary=:all:','-r',req],log)
        run([PY,'-m','pip','check'],log)
        run([PY,'-c','import streamlit,pandas,numpy,plotly,openpyxl; print("Dependencies OK", pandas.__version__, streamlit.__version__)'],log)
        print('READY. PyCharm interpreter:',PY)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print('[ERROR]',exc,flush=True)
        sys.exit(1)
