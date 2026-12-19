# SPDX-License-Identifier: MIT
"""Reproduce T5.Q3 store evidence from the original VCD (Python 3 + matplotlib)."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

EXPECTED_SHA256 = '6da82c98b572bf346a1b5dceff29f2e65271ac2b69c668aeaf164006261c3f00'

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
    parser.add_argument('--input', type=Path, default=Path('build/t5-q3.vcd'))
    parser.add_argument('--output', type=Path, default=Path('notes/t5-q3-evidence'))
    args = parser.parse_args()
    digest = hashlib.sha256(args.input.read_bytes()).hexdigest()
    assert digest == EXPECTED_SHA256, 'This script identifies the original measured VCD'
    args.output.mkdir(parents=True, exist_ok=True)
    defs, samples = read_vcd(args.input)
    paths = {'cycle0':'TOP.SimTop.simctrl.cycle', 'exit_valid':'TOP.io_exit_valid',
             'exit_code':'TOP.io_exit_bits', 'palette_0':'TOP.SimTop.vga.palette_0',
             'data_wait':'TOP.SimTop.cpu.classifier.io_status_data_wait'}
    for n in ('valid','bits_pc','bits_inst','bits_mem_valid','bits_mem_bits_write','bits_mem_bits_addr','bits_mem_bits_data'):
        paths['retire_'+n] = 'TOP.io_retire_'+n
    for n in ('aw_valid','aw_ready','aw_bits_addr','w_valid','w_ready','w_bits_data','w_bits_strb',
              'b_valid','b_ready','b_bits_resp','ar_valid','ar_ready','r_valid','r_ready'):
        paths['d_'+n] = 'TOP.SimTop.checker_1.io_axi_'+n
    for n in ('aw_ready','w_ready','aw_valid','w_valid','b_valid','b_ready'):
        paths['leaf_'+n] = 'TOP.SimTop.shell_3.io_axi_'+n
    for n in ('req_valid','req_ready','req_bits_addr','req_bits_wdata','req_bits_wstrb','resp_valid'):
        paths['device_'+n] = 'TOP.SimTop.shell_3.io_device_'+n
    for n in ('w_low','w_free','w_owner'):
        paths['vga_arbiter_'+n] = 'TOP.SimTop.xbar.arbiter_4.'+n
    paths['d_w_known'] = 'TOP.SimTop.xbar.d_decoder.w_known'
    for i in range(8):
        paths[f'event{i+1}'] = f'TOP.SimTop.cpu.classifier.io_events_{i}'
    for name in ('aw_valid','aw_ready','aw_bits_addr','w_valid','w_ready','w_bits_data','w_bits_strb','b_valid','b_bits_resp'):
        assert defs[paths['d_'+name]]['code'] == defs['TOP.SimTop.d_master.io_axi_'+name]['code']
    assert defs[paths['device_req_valid']]['code'] == defs['TOP.SimTop.vga.io_port_req_valid']['code']
    rows=[]
    for i,(timestamp,sample) in enumerate(samples):
        row={'timestamp':timestamp}
        row.update({k:sample[defs[p]['code']] for k,p in paths.items()})
        assert all(v is not None for v in row.values())
        assert row['cycle0'] == i
        rows.append(row)
    assert len(rows)==1543
    assert rows[0]['timestamp']==3900 and rows[-1]['timestamp']==6984
    assert {b['timestamp']-a['timestamp'] for a,b in zip(rows,rows[1:])}=={2}
    assert [r['cycle0'] for r in rows if r['exit_valid']]==[1507]
    assert rows[1507]['exit_code']==0
    assert sum(r['retire_valid'] for r in rows[:1509])==683

    transactions=[]
    aw=w=None
    for r in rows:
        c=r['cycle0']
        if r['d_b_valid'] and r['d_b_ready']:
            assert aw is not None and w is not None
            a,address=aw
            wc,data,strb=w
            assert r['d_b_bits_resp']==0
            transactions.append(dict(aw_cycle0=a,w_cycle0=wc,address=f'{address:08x}',data=f'{data:08x}',
                                     strb=strb,b_cycle0=c,latency=c-max(a,wc),resp=0,
                                     retire_pc=f'{r["retire_bits_pc"]:08x}' if r['retire_valid'] else ''))
            aw=w=None
        if r['d_aw_valid'] and r['d_aw_ready']:
            assert aw is None
            aw=(c,r['d_aw_bits_addr'])
        if r['d_w_valid'] and r['d_w_ready']:
            assert w is None
            w=(c,r['d_w_bits_data'],r['d_w_bits_strb'])
    assert aw is None and w is None
    assert len(transactions)==312

    summaries={}
    kernel_tx=[]
    specs=[('ram',0x8000005c,0x800000d8,0x800000e4,0x80001e58,2,87,360),
           ('vga',0x8000010c,0x80000188,0x80000194,0x20000040,3,381,782)]
    for name,first,last,after,address,spacing,first_aw,last_cycle in specs:
        stores=[r for r in rows if r['retire_valid'] and first<=r['retire_bits_pc']<=last]
        assert len(stores)==128
        assert all(r['retire_bits_mem_valid'] and r['retire_bits_mem_bits_write'] and
                   r['retire_bits_mem_bits_addr']==address and r['retire_bits_mem_bits_data']==0x123456 for r in stores)
        batches=[stores[i:i+32] for i in range(0,128,32)]
        for batch in batches:
            assert [r['retire_bits_pc'] for r in batch]==list(range(first,last+1,4))
        gaps=[b['cycle0']-a['cycle0'] for batch in batches for a,b in zip(batch,batch[1:])]
        assert len(gaps)==124 and set(gaps)=={spacing}
        spans=[b[-1]['cycle0']-b[0]['cycle0'] for b in batches]
        assert spans==[31*spacing]*4
        controls=[batches[i+1][0]['cycle0']-batches[i][-1]['cycle0'] for i in range(3)]
        assert controls==[spacing+5]*3
        done=next(r['cycle0'] for r in rows if r['retire_valid'] and r['retire_bits_pc']==after)
        assert done==last_cycle
        chosen=[t for t in transactions if first<=int(t['retire_pc'] or '0',16)<=last]
        assert len(chosen)==128
        assert chosen[0]['aw_cycle0']==first_aw
        for t in chosen:
            assert t['aw_cycle0']==t['w_cycle0']
            assert t['address']==f'{address:08x}' and t['data']=='00123456' and t['strb']==15
            assert t['latency']==spacing-1
            assert rows[t['b_cycle0']]['retire_valid']
            kernel_tx.append(dict(target=name,**t))
            if name=='vga':
                q=rows[t['aw_cycle0']+1]
                assert q['device_req_valid'] and q['device_req_ready'] and q['device_resp_valid']
                assert q['device_req_bits_addr']==address and q['device_req_bits_wdata']==0x123456
                assert q['device_req_bits_wstrb']==15
        window=rows[first_aw:done+1]
        events=[sum(r[f'event{i}'] for r in window) for i in range(1,9)]
        assert events==[0,3,0,0,6,3,128*(spacing-1),0]
        instret=sum(r['retire_valid'] for r in window)
        assert instret==137
        assert len(window)==128*spacing+18
        assert len(window)-instret==sum(events[i] for i in (0,2,3,4,5,6,7))
        summaries[name]=dict(stores=128,adjacent_intervals=124,predicted_spacing=spacing,measured_spacing=spacing,
                             spacing_histogram={str(spacing):124},batch_spans=spans,batch_boundary_gaps=controls,
                             first_store_retire=stores[0]['cycle0'],after_retire=done,
                             first_retire_excluded_span=done-stores[0]['cycle0'],
                             first_aw=first_aw,inclusive_full_cycles=len(window),full_instret=instret,
                             inclusive_cycles_per_store=len(window)/128,events_1_to_8=events)
    assert sum(r['device_req_valid'] and r['device_req_ready'] and r['device_req_bits_wstrb']==15
               and r['device_req_bits_addr']==0x20000040 for r in rows)==128
    assert rows[382]['palette_0']==0 and rows[383]['palette_0']==0x123456
    assert all(r['palette_0']==0x123456 for r in rows[383:])
    # Actual data-master pins differ from the original idle-READY prediction at C+2.
    assert [rows[c]['d_aw_ready'] for c in range(381,385)]==[1,0,0,1]
    assert [rows[c]['d_w_ready'] for c in range(381,385)]==[1,0,0,1]
    assert [rows[c]['leaf_aw_ready'] for c in range(381,385)]==[1,0,1,1]
    assert rows[383]['vga_arbiter_w_low']==1 and rows[383]['d_w_known']==0
    assert all((r['d_ar_valid'],r['d_ar_ready'],r['d_r_valid'],r['d_r_ready'])==(0,0,0,1)
               for r in rows[381:385])

    write_csv(args.output/'t5-q3-cycles.csv',list(rows[0]),rows)
    write_csv(args.output/'t5-q3-kernel-writes.csv',list(kernel_tx[0]),kernel_tx)
    handshakes=[dict(offset=r['cycle0']-381,**r) for r in rows[381:385]]
    write_csv(args.output/'t5-q3-device-handshake.csv',list(handshakes[0]),handshakes)
    write_text(args.output/'t5-q3-signal-paths.json',json.dumps(paths,indent=2)+'\n')
    summary=dict(input=args.input.name,input_bytes=args.input.stat().st_size,sha256=digest,
                 head='4f24d3045a8a+',nonce='9c53eaee6858',prediction_commit='4f24d30',
                 source_state='The plus sign records local modifications; HEAD alone does not identify all simulated source.',
                 samples=1543,program_cycles=1509,program_retire_records=683,drain_cycles=34,
                 complete_program_writes=312,kernel=summaries,
                 ready_prediction_correction='At C+2 master AWREADY/WREADY are 0; slave AWREADY/WREADY are 1. VALID is 0.',
                 golden_check='User-supplied SoC RetireLogCheck output: PASS, 683 records, 1509 cycles, exit 0.')
    write_text(args.output/'t5-q3-summary.json',json.dumps(summary,indent=2)+'\n')
    plot(args.output,rows,'ram',87)
    plot(args.output,rows,'vga',381)
    print('PASS: 128 kernel stores per target; RAM 2 and VGA 3 cycles/store.')
    print('PASS: all 128 VGA device requests occur once, one cycle after AW/W; B follows one cycle later.')
    print('Inclusive full windows: RAM 274 / VGA 402 cycles, 137 instructions each.')
    print('Corrected idle-READY prediction at C+2: master 0, slave 1; no VALID, so no transfer.')


def plot(output,rows,target,start):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator
    fields=['d_aw_valid','d_aw_ready','d_w_valid','d_w_ready','d_b_valid','d_b_ready']
    labels=['D AWVALID','D AWREADY','D WVALID','D WREADY','D BVALID','D BREADY']
    if target=='vga':
        fields+=['leaf_aw_ready','leaf_w_ready','device_req_valid','device_req_ready','device_resp_valid']
        labels+=['VGA AWREADY','VGA WREADY','device req.valid','device req.ready','device resp.valid']
    fields+=['target_retire','data_wait']
    labels+=['store retires','data wait event']
    if target=='vga':
        fields+=['palette_0']
        labels+=['PALETTE[0]']
    chosen=rows[start-1:start+7]
    fig,axes=plt.subplots(len(fields),1,figsize=(11.4,9.6 if target=='vga' else 6.4),sharex=True)
    blue,green='#2864aa','#13815d'
    latency=2 if target=='vga' else 1
    address='20000040' if target=='vga' else '80001e58'
    for ax,field,label in zip(axes,fields,labels):
        xs=[r['cycle0']-start for r in chosen]
        if field=='target_retire':
            ys=[int(r['retire_valid'] and r['retire_bits_mem_valid'] and r['retire_bits_mem_bits_write']
                    and r['retire_bits_mem_bits_addr']==int(address,16)) for r in chosen]
        else:
            ys=[r[field] for r in chosen]
        ax.axvspan(0,1,color=green,alpha=.13)
        ax.axvspan(latency,latency+1,color=blue,alpha=.13)
        ax.set_xlim(-1,7)
        ax.set_ylabel(label,rotation=0,ha='right',va='center',labelpad=17,fontsize=9)
        ax.spines[['top','left','right']].set_visible(False)
        ax.xaxis.set_major_locator(MultipleLocator(1))
        ax.grid(axis='x',color='#d7dee5',linewidth=.7)
        if field=='palette_0':
            ax.set_ylim(0,1)
            ax.set_yticks([])
            for x,y in zip(xs,ys):
                ax.text(x+.5,.5,f'{y:06x}',ha='center',va='center',fontfamily='monospace',fontsize=10,color=blue)
        else:
            ax.step(xs+[xs[-1]+1],ys+[ys[-1]],where='post',lw=1.7,color=blue)
            ax.set_ylim(-.18,1.18)
            ax.set_yticks([0,1],labels=['0','1'],fontsize=8)
    unit='cycle' if latency==1 else 'cycles'
    fig.suptitle(f'{"VGA palette" if target=="vga" else "RAM"} stores: AW/W to B = {latency} {unit}; store spacing = {latency+1}',
                 x=.23,y=.99,ha='left',fontsize=12,fontweight='bold')
    fig.text(.23,.945,f'Forward | SYNC_READ=1 | RAM_WAIT=0 | AWADDR=0x{address} | WDATA=0x00123456 | WSTRB=0xf',fontsize=9,color='#4b5966')
    axes[0].text(.5,1.35,f'AW/W handshake: +0                         B handshake / retirement: +{latency} (OKAY)',
                 transform=axes[0].transAxes,ha='center',fontsize=10)
    axes[-1].set_xlabel(f'Cycle offset from first AW/W (global cycle0 = {start} + offset)')
    fig.text(.23,.023,'Clock-low samples before the accepting edge. D = data-master pins; VGA = slave pins after the crossbar.',fontsize=8,color='#4b5966')
    fig.subplots_adjust(left=.23,right=.98,top=.88,bottom=.105,hspace=.10)
    for ext in ('png','svg'):
        fig.savefig(output/f't5-q3-{target}-waveform.{ext}',dpi=180,facecolor='white')
    plt.close(fig)
    svg=output/f't5-q3-{target}-waveform.svg'
    write_text(svg,svg.read_text(encoding='utf-8'))


if __name__=='__main__':
    main()
