# SPDX-License-Identifier: MIT
"""Reproduce T4.Q2 figures from the three original VCDs (Python 3 + matplotlib).

From the repository root:
  python3 notes/t4-q2-evidence/t4-q2-waveforms.py --input build \
      --output notes/t4-q2-evidence
"""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path


def read_vcd(path):
    scopes, definitions, state, samples = [], {}, {}, []
    pending, timestamp, header = {}, None, True

    def finish_frame():
        if timestamp is None:
            return
        state.update(pending)
        clock = definitions.get('TOP.clock')
        reset = definitions.get('TOP.reset')
        if clock and state.get(clock['code']) == 0 and (
            not reset or state.get(reset['code']) == 0
        ):
            samples.append((timestamp, dict(state)))

    with path.open() as stream:
        for raw in stream:
            line = raw.strip()
            if header:
                if line.startswith('$scope '):
                    scopes.append(line.split()[2])
                elif line.startswith('$upscope'):
                    scopes.pop()
                elif line.startswith('$var '):
                    parts = line.split()
                    definitions['.'.join(scopes + [parts[4]])] = {
                        'code': parts[3], 'width': int(parts[2])
                    }
                elif '$enddefinitions' in line:
                    header = False
                continue
            if line.startswith('#'):
                finish_frame()
                timestamp, pending = int(line[1:]), {}
            elif line and line[0] in '01xXzZ':
                pending[line[1:]] = int(line[0]) if line[0] in '01' else None
            elif line and line[0] in 'bB':
                number, code = line.split()
                pending[code] = (
                    None if any(c in number.lower() for c in 'xz')
                    else int(number[1:], 2)
                )
    finish_frame()
    return definitions, samples


PC_NAMES = {
    0x8000005c: 'NOP', 0x80000060: 'NOP',
    0x80000064: 'DEC', 0x80000068: 'ADD', 0x8000006c: 'SW',
    0x80000070: 'BNE', 0x80000074: 'NOP', 0x80000078: 'RET',
}


def render(variant, rows, first, output):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon

    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10,
                         'svg.fonttype': 'none'})
    begin, end = first - 2, first + 9
    data = rows[begin:end]
    fig, ax = plt.subplots(figsize=(16, 8))
    fig.subplots_adjust(left=.18, right=.985, top=.80, bottom=.15)
    colors = {'DEC': '#64748b', 'ADD': '#0d9488', 'SW': '#2563eb',
              'BNE': '#a855f7', 'NOP': '#94a3b8', 'RET': '#94a3b8'}
    lanes = [
        ('ID instruction', 'id_pc', 'id_valid'),
        ('Hazard stall', 'hazard_stall', None),
        ('EX instruction', 'ex_pc', 'ex_valid'),
        ('EX rs1 (SW only)', 'ex_rs1', 'ex_store'),
        ('MEM instruction', 'mem_pc', 'mem_valid'),
        ('MEM ADD result', 'mem_result', 'mem_add'),
        ('Decode flush', 'decode_flush', None),
        ('EX flush', 'execute_flush', None),
        ('Retired instruction', 'retire_pc', 'retire_valid'),
    ]
    boolean = {'hazard_stall', 'decode_flush', 'execute_flush'}
    for lane, (label, field, valid) in enumerate(lanes):
        y = len(lanes) - 1 - lane
        ax.axhspan(y-.48, y+.48, color='#f8fafc' if lane % 2 == 0 else 'white', zorder=0)
        if field in boolean:
            points_x, points_y = [], []
            for i, row in enumerate(data, begin):
                level = y + (.26 if row[field] else -.26)
                points_x.extend([i, i+1]); points_y.extend([level, level])
            ax.plot(points_x, points_y, color='#c2410c', linewidth=1.8)
        else:
            for cycle, row in enumerate(data, begin):
                if not row[valid]:
                    ax.plot([cycle, cycle+1], [y, y], color='#cbd5e1', linewidth=1)
                    continue
                val = row[field]
                name = PC_NAMES.get(val, '') if field.endswith('_pc') else ''
                label_value = name or f'{val:08x}'
                color = colors.get(name, '#0d9488' if field == 'mem_result' else '#2563eb')
                ax.add_patch(Polygon([
                    (cycle+.01,y), (cycle+.07,y+.29), (cycle+.94,y+.29),
                    (cycle+.99,y), (cycle+.94,y-.29), (cycle+.07,y-.29)
                ], facecolor=color, edgecolor=color, alpha=.12))
                ax.text(cycle+.5, y, label_value, ha='center', va='center',
                        color=color, fontsize=10, fontfamily='DejaVu Sans Mono')
    ax.set_yticks(range(len(lanes)))
    ax.set_yticklabels([x[0] for x in reversed(lanes)])
    ax.set_xticks([i+.5 for i in range(begin,end)])
    ax.set_xticklabels(range(begin,end))
    for i in range(begin,end+1):
        ax.axvline(i, color='#e2e8f0', linewidth=.7, zorder=0)
    ax.set_xlim(begin,end); ax.set_ylim(-.5,len(lanes)-.5)
    ax.tick_params(length=0, pad=10)
    ax.set_xlabel('cycle0 — settled clock-low sample, before the next rising edge', labelpad=14)
    for spine in ax.spines.values():
        spine.set_visible(False)
    title = {'Stall': 'Two stalls resolve the store address dependency',
             'Forward': 'MEM-to-EX forwarding removes both address stalls',
             'EarlyBranch': 'Forwarded address, branch redirect in ID'}[variant]
    fig.text(.035,.945,f'T4.Q2 | {variant}',fontsize=22,weight='bold',color='#0f172a')
    fig.text(.035,.895,title,fontsize=15,color='#334155')
    fig.text(.035,.85,
             'DEC 80000064  |  ADD 80000068  |  SW 8000006c  |  BNE 80000070  |  NOP 80000074',
             fontsize=11,fontfamily='DejaVu Sans Mono',color='#475569')
    foot = {'Stall': 'ID holds SW at cycles 80–81. SW reaches EX at 83 and retires at 84. BNE retires at 85; the next DEC retires at 88.',
            'Forward': 'At cycle 63, ADD is in MEM and SW uses rs1 = 80001d00 in EX. Retire cycles: ADD 63, SW 64, BNE 65, next DEC 68.',
            'EarlyBranch': 'At cycle 56, SW uses 80001d00 in EX while ADD is in MEM. ID redirects BNE at 56; the next DEC retires at 60.'}[variant]
    fig.text(.035,.045,foot,fontsize=10,color='#334155')
    for suffix in ('png','svg'):
        fig.savefig(output/f't4-q2-{variant}-waveform.{suffix}',dpi=180,facecolor='white')
    svg = output/f't4-q2-{variant}-waveform.svg'
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text(encoding='utf-8').splitlines())+'\n', encoding='utf-8')
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=Path('build'))
    parser.add_argument('--output', type=Path, default=Path('notes/t4-q2-evidence'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    summaries = []
    mapping = {
        'id_valid': 'TOP.io_obs_pipe_decode_valid',
        'id_pc': 'TOP.io_obs_pipe_decode_pc',
        'hazard_stall': 'TOP.io_obs_pipe_loadUseStall',
        'ex_valid': 'TOP.io_obs_pipe_execute_valid',
        'ex_pc': 'TOP.io_obs_pipe_execute_pc',
        'ex_rs1': 'TOP.SimTop.cpu.execute.io_rs1_data',
        'ex_latched_rs1': 'TOP.SimTop.cpu.ex_bits_rs1_data',
        'wb_valid': 'TOP.SimTop.cpu.wb_valid',
        'wb_rd': 'TOP.SimTop.cpu.wb_bits_rd',
        'wb_value': 'TOP.SimTop.cpu.wb_bits_value',
        'mem_valid': 'TOP.io_obs_pipe_memory_valid',
        'mem_pc': 'TOP.io_obs_pipe_memory_pc',
        'mem_result': 'TOP.SimTop.cpu.mem_bits_result',
        'decode_flush': 'TOP.io_obs_pipe_decode_flush',
        'execute_flush': 'TOP.io_obs_pipe_execute_flush',
        'retire_valid': 'TOP.io_retire_valid',
        'retire_pc': 'TOP.io_retire_bits_pc',
        'retire_next': 'TOP.io_retire_bits_nextPc',
        'retire_trap': 'TOP.io_retire_bits_trap',
        'mem_access': 'TOP.io_retire_bits_mem_valid',
        'mem_write': 'TOP.io_retire_bits_mem_bits_write',
        'mem_addr': 'TOP.io_retire_bits_mem_bits_addr',
        'mem_data': 'TOP.io_retire_bits_mem_bits_data',
        'exit_valid': 'TOP.io_exit_valid',
    }
    configs = [('Stall',742,80,206,2,2), ('Forward',610,62,156,0,2),
               ('EarlyBranch',547,55,134,0,1)]
    for variant, cycles, first, finish, store_gap, branch_gap in configs:
        path = args.input/f't4-q2-{variant}.vcd'
        definitions, samples = read_vcd(path)
        variant_mapping = dict(mapping)
        if variant != 'Stall':
            variant_mapping.update({
                'forward_mem_valid': 'TOP.SimTop.cpu.ex_rs1_f.io_exMem_valid',
                'forward_mem_rd': 'TOP.SimTop.cpu.ex_rs1_f.io_exMem_bits_rd',
                'forward_mem_value': 'TOP.SimTop.cpu.ex_rs1_f.io_exMem_bits_value',
                'forward_rs1': 'TOP.SimTop.cpu.ex_rs1_f.io_value',
            })
        rows = []
        for i,(timestamp,state) in enumerate(samples):
            row = {k:state.get(definitions[p]['code']) for k,p in variant_mapping.items()}
            row.update(cycle0=i, timestamp=timestamp)
            row['ex_store'] = row['ex_valid'] and row['ex_pc'] == 0x8000006c
            row['mem_add'] = row['mem_valid'] and row['mem_pc'] == 0x80000068
            rows.append(row)
            if row['exit_valid']:
                break
        assert len(rows) == cycles, (variant,len(rows))
        assert {b['timestamp']-a['timestamp'] for a,b in zip(rows,rows[1:])} == {2}
        records = [r for r in rows if r['retire_valid']]
        assert len(records) == 391
        assert not any(r['retire_trap'] for r in records)
        loops = [r for r in records if r['retire_pc'] == 0x80000064]
        stores = [r for r in records if r['retire_pc'] == 0x8000006c]
        branches = [r for r in records if r['retire_pc'] == 0x80000070]
        assert len(loops) == len(stores) == len(branches) == 16
        assert loops[0]['cycle0'] == first
        after = next(r for r in records if r['retire_pc'] == 0x80000074)
        assert after['cycle0'] == finish
        assert sum(first < r['cycle0'] <= finish for r in records) == 64
        positions = {r['cycle0']:i for i,r in enumerate(records)}
        sg = Counter(r['cycle0']-records[positions[r['cycle0']]-1]['cycle0']-1 for r in stores)
        bg = Counter(records[positions[r['cycle0']]+1]['cycle0']-r['cycle0']-1 for r in branches if r['retire_next']==0x80000064)
        assert dict(sg) == {store_gap:16}, sg
        assert dict(bg) == {branch_gap:15}, bg
        assert sum(r['retire_next']==0x80000074 for r in branches) == 1
        assert all(r['mem_access'] and r['mem_write'] and
                   r['mem_addr']==0x80001d04 and r['mem_data']==0x40000e80 for r in stores)
        ex_stores = [r for r in rows if r['ex_store']]
        assert len(ex_stores)==16 and all(r['ex_rs1']==0x80001d00 for r in ex_stores)
        if variant == 'Stall':
            r=rows[82]
            assert r['id_pc']==0x8000006c and not r['hazard_stall']
            assert r['wb_valid'] and r['wb_rd']==11 and r['wb_value']==0x80001d00
        else:
            r=ex_stores[0]
            assert r['ex_latched_rs1']==0 and r['forward_mem_valid']
            assert r['forward_mem_rd']==11
            assert r['forward_mem_value']==r['forward_rs1']==r['ex_rs1']==0x80001d00
        summary = dict(variant=variant,cycles=cycles,instret=391,
                       first_loop_cycle0=first,after_cycle0=finish,interval=finish-first,
                       instructions_in_interval=64,store_gap_histogram=dict(sg),
                       branch_gap_histogram=dict(bg),first_timestamp=rows[0]['timestamp'],
                       excluded_post_exit_samples=len(samples)-len(rows),
                       source_file=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                       checks='PASS')
        summaries.append(summary)
        serializable = []
        for r in rows:
            serializable.append({k:(f'{v:08x}' if k.endswith('_pc') or k in
                                ('ex_rs1','ex_latched_rs1','mem_result','retire_next','mem_addr','mem_data',
                                 'wb_value','forward_mem_value','forward_rs1') else v)
                                 for k,v in r.items()})
        with (args.output/f't4-q2-{variant}-cycles.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f, lineterminator="\n",fieldnames=list(serializable[0]))
            writer.writeheader(); writer.writerows(serializable)
        render(variant,rows,first,args.output)
        (args.output/f't4-q2-{variant}-signal-paths.json').write_text(json.dumps(variant_mapping,indent=2)+'\n')
        print(f'{variant}: PASS; {cycles} cycles, 391 records, interval {finish-first}, store {dict(sg)}, branch {dict(bg)}')
    (args.output/'t4-q2-waveform-summary.json').write_text(json.dumps(summaries,indent=2)+'\n')


if __name__ == '__main__':
    main()
