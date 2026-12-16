"""Hermes CPython 3.14 host prerequisites and post-registration verification."""
import json
import os
from pathlib import Path
import subprocess


def host_runtime(python, checkout, profile):
    # venv/bin/python is usually a symlink. Do not resolve it to its base interpreter.
    code = """
import importlib.metadata as metadata, json, platform, sys, sysconfig
from pathlib import Path
if sys.platform != 'darwin' or platform.machine() != 'arm64' or sysconfig.get_config_var('Py_GIL_DISABLED'):
    raise SystemExit('Hermes requires standard Apple Silicon CPython.')
if sys.version_info[:2] == (3,13):
    print('null')
elif sys.version_info[:2] == (3,14):
    if sys.prefix == sys.base_prefix:
        raise SystemExit('Select the Python executable in the dedicated Hermes virtual environment.')
    from contextlib import redirect_stdout
    with redirect_stdout(sys.stderr):
        import hermes_cli.main, aiohttp, dateutil, pydantic, urllib3, yarl
    if not Path(hermes_cli.main.__file__).resolve().is_relative_to(Path(sys.argv[1])):
        raise SystemExit('Hermes must be installed from the selected checkout into that environment.')
    expected = {'hindsight-client':'1.2.1','hindsight-embed':'1.2.1','aiohttp-retry':'2.9.1'}
    try:
        ready = all(metadata.version(k)==v for k,v in expected.items())
    except metadata.PackageNotFoundError:
        ready = False
    print(json.dumps({'sdk':sysconfig.get_path('purelib') if ready else None}))
else:
    raise SystemExit('Select a standard arm64 Hermes CPython 3.14 environment or a previously configured 3.13 environment.')
"""
    result = subprocess.check_output([python,'-IB','-c',code,str(checkout)],
        env=dict(os.environ,HERMES_HOME=str(profile)))
    return json.loads(result)


def check_provider(root, profile, python, checkout, sdk):
    code = """
from pathlib import Path
import os, sys
root, profile, checkout, sdk = map(Path,sys.argv[1:])
sys.path[:0]=[str(root/'core/src'),str(checkout),str(sdk)]
import hermes_cli.main
from plugins.memory import find_provider_dir, load_memory_provider
directory=find_provider_dir('hindsight')
if not directory or directory.resolve()!=(profile/'plugins/hindsight').resolve():
    raise SystemExit('Hermes did not select the registered Hindsight provider directory.')
provider=load_memory_provider('hindsight',register_skills=False)
if provider is None:
    raise SystemExit('Hermes could not load the Hindsight provider.')
from memory_core import policy
if not Path(policy.__file__).name.endswith('.cpython-314-darwin.so'):
    raise SystemExit('Hermes loaded an unexpected Core binary.')
print('Hermes CPython 3.14 provider and Core verified')
"""
    subprocess.run([python,'-IB','-c',code,root,profile,checkout,sdk],
                   env=dict(os.environ,HERMES_HOME=str(profile)),check=True)
