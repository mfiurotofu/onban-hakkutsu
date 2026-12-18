"""Run the offline checks without replacing a developer's index.html."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent


def main():
    subprocess.run([sys.executable, '-m', 'unittest', '-v'], cwd=ROOT, check=True)
    node = shutil.which('node')
    if not node:
        sys.exit('Node.js がないため画面ロジックの検査は未実施です。')
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run([sys.executable, str(ROOT / 'build.py'), 'index.html'],
                       cwd=tmp, check=True)
        subprocess.run([node, str(ROOT / 'test_ui.cjs')], cwd=tmp, check=True)
        # Keep the old regression suite without producing a legacy HTML or JSON file.
        from private_checks import legacy_fixture
        subprocess.run([node, str(ROOT / 'test_ui.cjs'), '--private-fixture'],
                       input=json.dumps(legacy_fixture()).encode(), cwd=tmp, check=True)
    print('Offline checks OK')


if __name__ == '__main__':
    main()
