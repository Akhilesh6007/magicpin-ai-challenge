"""Record local verification evidence without network or business execution."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {'.venv', '.venv-check', '.git', '__pycache__', '.pytest_cache', '.ruff_cache', '.audit-cache'}


def inventory():
    return sorted(p for p in ROOT.rglob('*') if not EXCLUDED.intersection(p.relative_to(ROOT).parts))


def main():
    checks = {}
    commands = {
        'pytest': [sys.executable, '-m', 'pytest', '-q'],
        'ruff': [sys.executable, '-m', 'ruff', 'check', '.'],
        'pip_check': [sys.executable, '-m', 'pip', 'check'],
        'installed_versions': [sys.executable, '-m', 'pip', 'freeze'],
        'git_status': ['git', 'status', '--short'],
        'git_diff': ['git', 'diff', '--check'],
    }
    for label, command in commands.items():
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        checks[label] = {'exit_code': result.returncode, 'output': result.stdout + result.stderr}
    sources = ['challenge-brief.md', 'challenge-testing-brief.md', 'engagement-design.md',
               'engagement-research.md', 'judge_simulator.py', 'dataset/generate_dataset.py',
               'dataset/merchants_seed.json', 'dataset/customers_seed.json',
               'dataset/triggers_seed.json', 'examples/api-call-examples.md',
               'examples/case-studies.md']
    sources += [p.relative_to(ROOT).as_posix() for p in sorted((ROOT / 'dataset/categories').glob('*.json'))]
    checks['organizer_sources'] = {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if (ROOT / name).is_file() else 'MISSING at initial and final inspection'
        for name in sources
    }
    syntax_errors = []
    secret_hits = []
    for path in inventory():
        if path.is_file() and path.suffix == '.py':
            try:
                compile(path.read_text(encoding='utf-8'), str(path), 'exec')
            except (SyntaxError, UnicodeError) as error:
                syntax_errors.append(str(error))
        if path.is_file() and path.suffix in {'.py', '.md', '.txt', '.yaml', '.toml'}:
            content = path.read_text(encoding='utf-8')
            # Report only filenames, never matched credential values.
            pattern = r'AIza[\w-]{35}|sk-[A-Za-z0-9]{32,}|' + '-----BEGIN ' + 'PRIVATE KEY-----'
            if re.search(pattern, content):
                secret_hits.append(path.relative_to(ROOT).as_posix())
    checks['syntax_errors'] = syntax_errors
    checks['secret_pattern_hits'] = secret_hits
    (ROOT / 'docs/verification-results.json').write_text(json.dumps(checks, indent=2), encoding='utf-8')
    (ROOT / 'docs/installed-versions.txt').write_text(checks['installed_versions']['output'], encoding='utf-8')
    print(json.dumps({key: value['exit_code'] for key, value in checks.items()
                      if isinstance(value, dict) and 'exit_code' in value}))
    print(f'Syntax errors: {len(syntax_errors)}; credential pattern hits: {len(secret_hits)}')


if __name__ == '__main__':
    main()
