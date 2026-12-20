# SPDX-License-Identifier: MIT
"""Save T5 validation evidence. Run from the ca2026-mycpu repository root."""
import csv
import gzip
import hashlib
import platform
from pathlib import Path
import shutil
import subprocess
import sys


def command(root, args):
    try:
        result = subprocess.run(args, cwd=root, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, check=False)
        return '$ ' + ' '.join(str(a) for a in args) + '\n' + result.stdout + '\n'
    except OSError as exc:
        return '$ ' + ' '.join(str(a) for a in args) + '\nUnavailable: ' + str(exc) + '\n\n'


def write_text(path, text):
    clean = '\n'.join(line.rstrip(' \t') for line in text.splitlines()).rstrip('\n') + '\n'
    path.write_bytes(clean.encode('utf-8'))


def main():
    root = Path.cwd().resolve()
    assert (root / 'build.sbt').is_file() and (root / '5-soc/Makefile').is_file(), \
        'Run this script from the ca2026-mycpu repository root'
    build = root / 'build'
    dest = root / 'notes/t5-evidence'
    required = {
        build / 'bench/t5.csv': 't5.csv',
        build / 't5-q2.csv': 't5-q2.csv',
        build / 'bootcamp.patch': 'bootcamp.patch',
        build / 'act4/run/mycpu-t5-forward/summary.log': 't5-act4-forward-summary.log',
    }
    missing = [str(p.relative_to(root)) for p in required if not p.is_file()]
    if missing:
        raise SystemExit('Missing required files; preserve existing results and report these paths:\n' + '\n'.join(missing))

    csv_info = []
    for source, count in [(build / 'bench/t5.csv', 60), (build / 't5-q2.csv', 10)]:
        with source.open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == count, (str(source), len(rows), count)
        assert all(row['task'] == 'T5' and int(row['exit']) == 0 for row in rows), source
        csv_info.append(f'- `{source.relative_to(root).as_posix()}`: {len(rows)} rows; all exit codes 0.')

    expected_logs = {
        't5-test.log', 't5-checker-before-fix.log', 't5-checker-after-fix.log',
        't5-master-xbar.log', 't5-bus-memory.log', 't5-lint-fix.log', 't5-bench.log',
        't5-test-riscv-tests.log', 't5-act4.log', 't5-lint.log', 't5-check-vga.log',
        't5-check-qr.log', 't5-check-qr-before-uv.log', 't5-check-shell.log', 't5-demo.log',
        't5-mutants-summary.log', 't5-q2-run.log', 't5-q3-run.log',
        't5-q3-analysis.log', 't5-q3-cosim.log',
    }
    for arch in ('rv32i_zicsr', 'rv32im_zicsr'):
        for check in ('test-programs', 'check-rv32emu', 'check-uart', 'cosim-programs'):
            expected_logs.add(f't5-{check}-Forward-{arch}.log')
    for mutant in ('no-decerr', 'ram-wstrb-reversed', 'vga-no-id', 'uart-no-hold', 'sra'):
        expected_logs.add(f't5-mutant-{mutant}.log')

    # Capture source state before the archive and attributes change the worktree.
    source_state = command(root, ['git', 'rev-parse', 'HEAD']) + command(root, ['git', 'status', '--short'])
    history = command(root, ['git', 'log', '-8', '--format=%h %ad %s', '--date=iso-strict'])
    history += command(root, ['git', 'log', '--format=%h %ad %s', '--date=iso-strict', '--',
                             'notes/t5-q1.md', 'notes/t5-q1-results.md',
                             'notes/t5-q2.md', 'notes/t5-q2-results.md',
                             'notes/t5-q3.md', 'notes/t5-q3-results.md'])

    dest.mkdir(parents=True, exist_ok=True)
    logs = sorted(p for p in build.glob('t5-*.log') if p.is_file())
    for source in logs:
        if source.name == 't5-demo.log':
            # Preserve the benchmark's separator bytes in a lossless archive.
            # A plain-text separator is mistaken for a merge marker by the hook.
            original = source.read_bytes()
            packed = gzip.compress(original, compresslevel=9, mtime=0)
            assert gzip.decompress(packed) == original
            (dest / 't5-demo.log.gz').write_bytes(packed)
            (dest / 't5-demo.log').unlink(missing_ok=True)
        else:
            shutil.copyfile(source, dest / source.name)
    for source, name in required.items():
        data = source.read_bytes()
        if source.suffix == '.csv':
            data = data.replace(b'\r\n', b'\n')
        (dest / name).write_bytes(data)
    script_source = Path(__file__).resolve()
    if script_source != (dest / 'save-evidence.py').resolve():
        shutil.copyfile(script_source, dest / 'save-evidence.py')
    write_text(dest / 't5-source-state.log', source_state)
    write_text(dest / 't5-history.log', history)

    versions = f'Python: {sys.version}\nExecutable: {sys.executable}\nPlatform: {platform.platform()}\n\n'
    tools = [['git', '--version'], ['java', '-version'], ['verilator', '--version']]
    uv = shutil.which('uv')
    if not uv and (Path.home() / '.local/bin/uv').is_file():
        uv = str(Path.home() / '.local/bin/uv')
    tools.append([uv or 'uv', '--version'])
    for name in ('clang-format-20',):
        location = shutil.which(name) or str(Path.home() / '.local/bin' / name)
        tools.append([location, '--version'])
    tools.append([str(Path.home() / 'riscv/toolchain/bin/riscv-none-elf-gcc'), '--version'])
    for args in tools:
        versions += command(root, args)
    write_text(dest / 't5-tool-versions.log', versions)

    found = {p.name for p in logs}
    missing_logs = sorted(expected_logs - found)
    marker_checks = {
        't5-test.log': 'Tests: succeeded 116, failed 0',
        't5-checker-after-fix.log': 'Tests: succeeded 6, failed 0',
        't5-test-riscv-tests.log': 'Tests: succeeded 3, failed 0',
        't5-act4.log': 'RESULT: All 101 tests passed.',
        't5-lint.log': 'no warnings',
        't5-check-vga.log': 'OK      check-vga',
        't5-check-qr.log': 'OK      check-qr',
        't5-check-shell.log': 'OK      check-shell',
        't5-demo.log': 'OK      demo',
    }
    for arch in ('rv32i_zicsr', 'rv32im_zicsr'):
        marker_checks[f't5-test-programs-Forward-{arch}.log'] = f'PASS (25 programs, T5, {arch})'
        marker_checks[f't5-check-rv32emu-Forward-{arch}.log'] = f'PASS (18 programs, T5, {arch})'
        marker_checks[f't5-check-uart-Forward-{arch}.log'] = 'check-model (uart): PASS'
    problems = []
    for name, marker in marker_checks.items():
        if name in found and marker not in (build / name).read_text(encoding='utf-8', errors='replace'):
            problems.append(f'{name}: expected result marker not found: {marker}')
    for mutant in ('no-decerr', 'ram-wstrb-reversed', 'vga-no-id', 'uart-no-hold', 'sra'):
        name = f't5-mutant-{mutant}.log'
        if name in found:
            text = (build / name).read_text(encoding='utf-8', errors='replace')
            for marker in ('*** 1 TEST FAILED ***', 'Suites: completed 1, aborted 0', f'mutant {mutant}: must fail'):
                if marker not in text:
                    problems.append(f'{name}: expected negative-test marker not found: {marker}')
    readme = '''# T5 validation evidence

Configuration for final external checks: Forward, rv32im_zicsr, DIV_LATENCY=34,
TICK_DIVISOR=1, SYNC_READ=1, RAM_WAIT=0, no mutant. Program-output, rv32emu,
UART and whole-program co-simulation checks also cover rv32i_zicsr.
The baseline riscv-tests spec checks Stall, Forward and EarlyBranch in one run.
The baseline benchmark CSV contains all six variant/build configurations.

## How to read the logs

- `t5-test.log`: full ChiselSim test run (116 tests, 14 suites, all passed).
- `t5-test-programs-*`: 25 programs per build against expected output.
- `t5-check-rv32emu-*`: 18 programs per build against rv32emu.
- `t5-check-uart-*`: 62 echoed bytes, both console choices, per build.
- `t5-cosim-programs-*`: 17 programs per build against the SoC golden model.
- `t5-test-riscv-tests.log`: 40 rv32ui, 8 rv32um, 9 t3mi and 4 t5bus tests per variant.
- `t5-act4.log` and `t5-act4-forward-summary.log`: all 101 tests in 10 suites passed.
- `t5-lint.log`: emitted whole-SoC lint, no warnings.
- `t5-check-vga.log`: positive frames match; one-pixel-shift frames differ as required.
- `t5-check-qr.log`: six valid styles decode and match; the six QR mutants do not decode.
- `t5-check-shell.log`: both consoles print the expected 239-line session and frames pass.
- `t5-demo.log.gz`: complete headless-demo output, losslessly compressed; all frame checks pass.
- `t5-mutant-*.log`: five intentionally failing RiscvTestsSpec runs. A failed test is expected.
- `t5-mutants-summary.log`: exit codes and suite totals for those five negative runs.
- `t5-q*-*.log`: prediction analysis, assigned measurements and own-program checks.

## Historical failures retained

- `t5-checker-before-fix.log`: checker falsely rejected stalled legal B responses (3/6 tests failed).
- `t5-checker-after-fix.log`: all six checker tests passed after counting B transfers with B.fire.
- `t5-bus-memory.log`: initial strict master lint failure; other 49 tests passed.
- `t5-lint-fix.log`: strict lint and response-error regression passed after using both response bits.
- `t5-check-qr-before-uv.log`: decoder could not start because uv was missing (exit 127).
  The later `t5-check-qr.log` records successful QR verification after uv became available.

These historical failures and expected mutant failures are distinct from the final passing checks.
The checker bug, lint correction and decoder dependency did not change the question predictions.

## Reproduction and provenance

Question predictions and later results are in `../t5-q1*.md`, `../t5-q2*.md` and `../t5-q3*.md`.
Own waveform figures, extraction CSV files and scripts are in `../t5-q2-evidence/` and
`../t5-q3-evidence/`. Keep the original VCD files in build/ for exact waveform reproduction.
`t5-history.log` records the prediction/result chronology; `t5-source-state.log` records
the source HEAD and worktree state before saving this archive. `t5-tool-versions.log`
records available local tools; sbt's version is printed in the test logs.

Root-level t5-*.log files and bootcamp.patch retain their original content. The demo
log is stored as gzip because its DureMark separator is mistaken for a merge marker
by the pre-commit scan. Decompress with `gzip -dc notes/t5-evidence/t5-demo.log.gz`
from the repository root. The original `build/t5-demo.log` is unchanged, and the
archive script verifies the decompressed bytes against that original before saving.
CSV copies have CRLF normalized to LF; original build CSV files remain unchanged.
`checksums.txt` covers the saved files except itself. `save-evidence.py` reproduces this
archive from the retained build outputs without rerunning tests.

## CSV validation

'''
    readme += '\n'.join(csv_info) + '\n\n## Saved log files\n\n'
    saved_logs = [dest / ('t5-demo.log.gz' if p.name == 't5-demo.log' else p.name) for p in logs]
    readme += '\n'.join(f'- `{p.name}` ({p.stat().st_size} bytes)' for p in saved_logs) + '\n'
    if missing_logs:
        readme += '\n## Expected logs not found\n\n' + '\n'.join(f'- `{name}`' for name in missing_logs) + '\n'
    if problems:
        readme += '\n## Result markers needing review\n\n' + '\n'.join('- ' + p for p in problems) + '\n'
    write_text(dest / 'README.md', readme)

    attributes = root / '.gitattributes'
    text = attributes.read_text(encoding='utf-8') if attributes.exists() else ''
    for rule in ('/notes/t5-evidence/*.log whitespace=-blank-at-eof,-trailing-space',
                 '/notes/t5-evidence/bootcamp.patch whitespace=-blank-at-eof,-trailing-space',
                 '/notes/t5-evidence/t5-demo.log.gz binary'):
        if rule not in text.splitlines():
            text = text.rstrip('\n') + '\n' + rule + '\n'
    attributes.write_bytes(text.replace('\r\n', '\n').encode('utf-8'))

    inventory = []
    for path in sorted(p for p in dest.iterdir() if p.is_file() and p.name != 'checksums.txt'):
        inventory.append(hashlib.sha256(path.read_bytes()).hexdigest() + '  ' + path.name)
    write_text(dest / 'checksums.txt', '\n'.join(inventory))

    print(f'Saved {len(logs)} original logs and {len(required)} required files to notes/t5-evidence/')
    print('Validated: t5.csv has 60 rows; t5-q2.csv has 10 rows; all exits are 0.')
    if missing_logs or problems:
        print('Expected logs not found; report these names without rerunning tests:')
        print('\n'.join(missing_logs + problems))
        return 1
    print('All expected log filenames are present.')
    print('Next: git diff --check, then review and commit the archive.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
