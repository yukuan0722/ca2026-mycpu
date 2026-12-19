# SPDX-License-Identifier: MIT
"""Reproduce T5.Q2 evidence from the supplied tail VCD (Python 3 + matplotlib)."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

EXPECTED_SHA256 = 'ef6bb477d654a1f78e454387acfd5c172e052084edd1e9cb2224629e5a211b4d'  # Filled with the original input digest when packaging.


def read_vcd(path):
    scopes, defs, state, samples, pending = [], {}, {}, [], {}
    timestamp, header = None, True

    def flush_frame():
        if timestamp is None:
            return
        state.update(pending)
        if state.get(defs['TOP.clock']['code']) == 0 and state.get(defs['TOP.reset']['code']) == 0:
            samples.append((timestamp, dict(state)))

    with path.open(encoding='utf-8') as f:
        for raw in f:
            line = raw.strip()
            if header:
                if line.startswith('$scope '):
                    scopes.append(line.split()[2])
                elif line.startswith('$upscope'):
                    scopes.pop()
                elif line.startswith('$var '):
                    p = line.split()
                    defs['.'.join(scopes + [p[4]])] = {'code': p[3], 'width': int(p[2])}
                elif '$enddefinitions' in line:
                    header = False
                continue
            if line.startswith('#'):
                flush_frame()
                timestamp, pending = int(line[1:]), {}
            elif line and line[0] in '01xzXZ':
                pending[line[1:]] = int(line[0]) if line[0] in '01' else None
            elif line and line[0] in 'bB':
                bits, code = line.split()
                pending[code] = None if any(c in bits.lower() for c in 'xz') else int(bits[1:], 2)
    flush_frame()
    return defs, samples


def write_text(path, text):
    clean = '\n'.join(line.rstrip(' \t') for line in text.splitlines()).rstrip('\n')+'\n'
    path.write_bytes(clean.encode('utf-8'))


def write_csv(path, fields, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('build/t5-q2-tail.vcd'))
    parser.add_argument('--output', type=Path, default=Path('notes/t5-q2-evidence'))
    args = parser.parse_args()
    digest = hashlib.sha256(args.input.read_bytes()).hexdigest()
    assert digest == EXPECTED_SHA256, 'Input differs from the measured VCD identified in this package'
    args.output.mkdir(parents=True, exist_ok=True)
    defs, samples = read_vcd(args.input)

    paths = {
        'cycle0': 'TOP.SimTop.simctrl.cycle',
        'retire_valid': 'TOP.io_retire_valid',
        'retire_pc': 'TOP.io_retire_bits_pc',
        'retire_inst': 'TOP.io_retire_bits_inst',
        'retire_rd': 'TOP.io_retire_bits_rd',
        'retire_value': 'TOP.io_retire_bits_rdValue',
        'retire_mem_valid': 'TOP.io_retire_bits_mem_valid',
        'retire_mem_write': 'TOP.io_retire_bits_mem_bits_write',
        'retire_mem_addr': 'TOP.io_retire_bits_mem_bits_addr',
        'exit_valid': 'TOP.io_exit_valid',
    }
    for side, checker, channel in [('i', 0, 'read'), ('d', 1, 'read_1')]:
        for name in ('ar_valid', 'ar_ready', 'ar_bits_addr', 'r_valid', 'r_ready', 'r_bits_data', 'r_bits_resp'):
            paths[f'{side}_{name}'] = f'TOP.SimTop.checker_{checker}.io_axi_{name}'
        for name in ('fresh', 'count', 'io_data', 'kept'):
            paths[f'{side}_{name}'] = f'TOP.SimTop.ram.{channel}.{name}'
        # Check the checker's observed bus really aliases this master.
        for name in ('ar_valid', 'ar_ready', 'ar_bits_addr', 'r_valid', 'r_bits_data', 'r_bits_resp'):
            assert defs[paths[f'{side}_{name}']]['code'] == defs[f'TOP.SimTop.{side}_master.io_axi_{name}']['code']

    rows = []
    for offset, (timestamp, sample) in enumerate(samples):
        row = {'tail_offset': offset, 'timestamp': timestamp}
        row.update({name: sample[defs[path]['code']] for name, path in paths.items()})
        assert all(v is not None for v in row.values()), 'Unknown selected signal'
        assert row['cycle0'] == 11792800 + offset
        rows.append(row)
    assert len(rows) == 1094
    assert {b['timestamp'] - a['timestamp'] for a, b in zip(rows, rows[1:])} == {2}
    assert [r['tail_offset'] for r in rows if r['exit_valid']] == [1058]
    assert rows[1059]['retire_valid'] and rows[1059]['retire_mem_valid'] and rows[1059]['retire_mem_write']
    run_last = 11793859  # Last retiring cycle; cycles=11793860 in the harness output.

    tx, partial = [], []
    for side in ('i', 'd'):
        pending = None
        for r in rows:
            if r[f'{side}_r_valid'] and r[f'{side}_r_ready']:
                # A response belonging to an AR before trace-start would be omitted.
                if pending is not None:
                    start, address = pending
                    assert r['cycle0'] - start == 3
                    assert 0x80000000 <= address < 0x80400000
                    assert r[f'{side}_r_bits_resp'] == 0
                    assert all(q[f'{side}_r_ready'] for q in rows[start-11792800:r['tail_offset']+1])
                    tx.append({'side': side, 'ar_cycle0': start, 'address': f'{address:08x}',
                               'r_cycle0': r['cycle0'], 'latency': 3,
                               'data': f'{r[f"{side}_r_bits_data"]:08x}', 'resp': 0,
                               'during_program': int(r['cycle0'] <= run_last)})
                pending = None
            if r[f'{side}_ar_valid'] and r[f'{side}_ar_ready']:
                assert pending is None, 'More than one outstanding read'
                pending = (r['cycle0'], r[f'{side}_ar_bits_addr'])
        if pending is not None:
            partial.append({'side':side,'ar_cycle0':pending[0],'address':f'{pending[1]:08x}'})

    assert Counter(t['side'] for t in tx) == {'i': 312, 'd': 69}
    assert Counter(t['side'] for t in tx if t['during_program']) == {'i': 300, 'd': 69}
    fetch = next(t for t in tx if t['side'] == 'i' and t['ar_cycle0'] == 11792825)
    load = next(t for t in tx if t['side'] == 'd' and t['ar_cycle0'] == 11792831)
    assert fetch['address'] == '80001e3c' and fetch['data'] == '0007c783'
    assert load['address'] == '80002ffc' and load['data'] == '33323130'
    retire = rows[34]
    assert retire['retire_valid'] and retire['retire_pc'] == 0x80001e3c
    assert retire['retire_inst'] == 0x0007c783 and retire['retire_value'] == 0x32
    assert retire['retire_rd'] == 15 and retire['retire_mem_addr'] == 0x80002ffe

    write_csv(args.output/'t5-q2-cycles.csv', list(rows[0]), rows)
    write_csv(args.output/'t5-q2-read-transactions.csv', list(tx[0]), tx)
    write_text(args.output/'t5-q2-signal-paths.json', json.dumps(paths, indent=2)+'\n')

    summary = {
        'input': args.input.name, 'sha256': digest, 'input_bytes': args.input.stat().st_size,
        'stamp': 'id=Q36141210 head=b7c817509c82+ nonce=ac25e96745cf pred=T5.Q2@b7c817509c',
        'source_state': 'The plus sign records local changes; HEAD alone does not identify all simulated source.',
        'trace_start_cycle0': 11792800, 'sample_count': len(rows), 'first_timestamp': rows[0]['timestamp'],
        'last_timestamp': rows[-1]['timestamp'], 'last_program_cycle0': run_last,
        'clock_low_samples': True, 'raw_timestamp_units_per_cycle': 2,
        'complete_reads': {'i': 312, 'd': 69}, 'program_reads': {'i': 300, 'd': 69},
        'post_program_reads': {'i': 12, 'd': 0}, 'latency_histogram': {'3': len(tx)},
        'incomplete_at_trace_end': partial,
        'fetch_example': fetch, 'load_example': load,
        'waveform_scope': 'Program tail after all four benchmark regions, not the Q HPM measurement window.',
    }
    write_text(args.output/'t5-q2-summary.json', json.dumps(summary, indent=2)+'\n')

    baseline = [1513668,825502,133824,108706,0,56218,217412,108706,171972,34]
    predicted = [3508616,825502,133824,108706,0,56218,217412,1759710,515916,34]
    measured = [3018943,825502,133824,108706,0,56218,217412,1270071,515916,0]
    keys = ['hpm_cycles','hpm_instret'] + [f'hpm{i}' for i in range(1,9)]
    comparison = [dict(field=k,baseline=b,predicted=p,measured=m,error=m-p)
                  for k,b,p,m in zip(keys,baseline,predicted,measured)]
    # Event 2 counts transfers, rather than a partition of lost cycles.
    assert measured[0]-measured[1] == sum(measured[i] for i in (2,4,5,6,7,8,9))
    assert measured[0]-predicted[0] == (1270071-1759710)+(0-34) == -489673
    write_csv(args.output/'t5-q2-comparison.csv', list(comparison[0]), comparison)
    plot(args.output, rows, 'i', fetch)
    plot(args.output, rows, 'd', load)
    print('PASS: 381 complete RAM reads have AR-to-R latency 3; figures and CSV files written.')
    print('Program-only tail: 300 instruction reads and 69 data reads; 12 instruction reads follow program end.')


def plot(output, rows, side, tx):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator

    start = tx['ar_cycle0']-11792800
    chosen = rows[start-1:start+6]
    fields = ['ar_valid','ar_ready','ar_bits_addr','r_valid','r_ready','fresh','count','io_data','kept','r_bits_data']
    labels = ['ARVALID','ARREADY','ARADDR','RVALID','RREADY','RAM fresh','wait counter','sync RAM data','saved word','RDATA']
    fig, axes = plt.subplots(len(fields), 1, figsize=(10.4,7.8), sharex=True,
                             gridspec_kw={'height_ratios':[1,1,1.25,1,1,1,1,1.25,1.25,1.25]})
    green, blue = '#13815d', '#2864aa'
    for ax, field, label in zip(axes, fields, labels):
        ys = [r[f'{side}_{field}'] for r in chosen]
        xs = [r['cycle0']-tx['ar_cycle0'] for r in chosen]
        ax.set_xlim(-1,6)
        ax.axvspan(0,1,color=green,alpha=.12)
        ax.axvspan(3,4,color=blue,alpha=.12)
        ax.set_ylabel(label,rotation=0,ha='right',va='center',labelpad=17,fontsize=9)
        ax.spines[['top','right','left']].set_visible(False)
        ax.xaxis.set_major_locator(MultipleLocator(1))
        ax.grid(axis='x',color='#d7dee5',linewidth=.7)
        if field in ('ar_valid','ar_ready','r_valid','r_ready','fresh'):
            ax.step(xs+[xs[-1]+1],ys+[ys[-1]],where='post',color=blue,lw=1.8)
            ax.set_ylim(-.18,1.18)
            ax.set_yticks([0,1],labels=['0','1'],fontsize=8)
        else:
            ax.set_ylim(0,1)
            ax.set_yticks([])
            for x,y,r in zip(xs,ys,chosen):
                valid = (field=='count' or
                         (field=='ar_bits_addr' and r[f'{side}_ar_valid']) or
                         (field=='io_data' and r[f'{side}_fresh']) or
                         (field=='kept' and 2<=x<=3) or
                         (field=='r_bits_data' and r[f'{side}_r_valid']))
                text = (str(y) if field=='count' else f'{y:08x}') if valid else '--'
                ax.text(x+.5,.5,text,ha='center',va='center',fontsize=9,
                        color=blue if valid else '#87929d',fontfamily='monospace')
    fig.suptitle(f'{"Instruction fetch" if side=="i" else "Data load"}: AR 0x{tx["address"]}  /  R 0x{tx["data"]}',
                 x=.20,y=.98,ha='left',fontsize=12,fontweight='bold')
    axes[0].text(.5,1.2,'AR handshake: +0                         R handshake: +3  (OKAY)',
                 transform=axes[0].transAxes,ha='center',fontsize=10)
    axes[-1].set_xlabel(f'Cycle offset from AR handshake (global cycle0 = {tx["ar_cycle0"]:,} + offset)')
    fig.text(.20,.945,'Forward | RV32IM + Zicsr | SYNC_READ=1 | RAM_WAIT=2 | RREADY=1',fontsize=9,color='#4b5966')
    fig.text(.20,.025,'Clock-low samples before the accepting edge. Each column is one cycle; -- means not valid for this transfer.',fontsize=8,color='#4b5966')
    fig.subplots_adjust(left=.20,right=.98,top=.88,bottom=.10,hspace=.10)
    name='fetch' if side=='i' else 'load'
    fig.savefig(output/f't5-q2-{name}-waveform.png',dpi=180,facecolor='white')
    fig.savefig(output/f't5-q2-{name}-waveform.svg',facecolor='white')
    plt.close(fig)
    svg=output/f't5-q2-{name}-waveform.svg'
    write_text(svg,svg.read_text(encoding='utf-8'))


if __name__ == '__main__':
    main()
