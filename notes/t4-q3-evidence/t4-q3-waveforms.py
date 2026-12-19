# SPDX-License-Identifier: MIT
# Parser is prepended below when packaging; Python 3 + matplotlib required.
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

def read_vcd(path):
    scopes, defs, state, samples = [], {}, {}, []
    pending = {}
    timestamp = None
    header = True
    def flush_frame():
        if timestamp is None:
            return
        state.update(pending)
        ck = defs.get('TOP.clock')
        rst = defs.get('TOP.reset')
        if ck and state.get(ck['code']) == 0 and (not rst or state.get(rst['code']) == 0):
            samples.append((timestamp, dict(state)))
    with Path(path).open() as f:
        for raw in f:
            s = raw.strip()
            if header:
                if s.startswith('$scope '):
                    scopes.append(s.split()[2])
                elif s.startswith('$upscope'):
                    scopes.pop()
                elif s.startswith('$var '):
                    p = s.split()
                    defs['.'.join(scopes + [p[4]])] = {'code': p[3], 'width': int(p[2])}
                elif '$enddefinitions' in s:
                    header = False
                continue
            if s.startswith('#'):
                flush_frame()
                timestamp = int(s[1:])
                pending = {}
            elif s and s[0] in '01xzXZ':
                pending[s[1:]] = int(s[0]) if s[0] in '01' else None
            elif s and s[0] in 'bB':
                value, code = s.split()
                pending[code] = None if any(c in value.lower() for c in 'xz') else int(value[1:], 2)
    flush_frame()
    return defs, samples


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--input',type=Path,default=Path('build'))
    ap.add_argument('--output',type=Path,default=Path('notes/t4-q3-evidence'))
    a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    mapping={}
    for stage in ('decode','execute','memory'):
        for field in ('valid','pc'):
            mapping[f'{stage}_{field}']=f'TOP.io_obs_pipe_{stage}_{field}'
    mapping.update({
        'serial_wait':'TOP.SimTop.cpu.serial_wait',
        'behind_serial':'TOP.SimTop.cpu.behind_serial',
        'hazard':'TOP.io_obs_pipe_loadUseStall',
        'retire_valid':'TOP.io_retire_valid',
        'retire_pc':'TOP.io_retire_bits_pc',
        'retire_val':'TOP.io_retire_bits_rdValue',
        'trap':'TOP.io_retire_bits_trap',
        'exit':'TOP.io_exit_valid',
    })
    mapping.update({f'event_{j+1}':f'TOP.SimTop.cpu.classifier.io_events_{j}' for j in range(8)})
    names={0x8000006c:'CSRR',0x80000070:'ADD',0x80000074:'DEC',0x80000078:'NOP',0x8000007c:'NOP',0x80000080:'BNE',0x80000084:'AFTER'}
    summary=[]
    for variant,n,L,A,other,flush in [('Stall',883,77,235,32,30),('Forward',740,65,223,32,30),('EarlyBranch',694,61,219,47,15)]:
        path=a.input/f't4-q3-{variant}.vcd'
        defs,samples=read_vcd(path)
        rows=[]
        for i,(t,s) in enumerate(samples):
            r={k:s[defs[p]['code']] for k,p in mapping.items()}
            r.update(cycle0=i,timestamp=t);rows.append(r)
            if r['exit']:break
        assert len(rows)==n
        assert {b['timestamp']-c['timestamp'] for c,b in zip(rows,rows[1:])}=={2}
        records=[r for r in rows if r['retire_valid']]
        assert len(records)==476 and not any(r['trap'] for r in records)
        reads=[r for r in records if r['retire_pc']==0x8000006c]
        assert len(reads)==16 and all(r['retire_val']==7 for r in reads)
        assert reads[0]['cycle0']==L
        assert next(r['cycle0'] for r in records if r['retire_pc']==0x80000084)==A
        assert all(b['cycle0']-c['cycle0']==10 for c,b in zip(reads,reads[1:]))
        pos={r['cycle0']:i for i,r in enumerate(records)}
        assert all(records[pos[r['cycle0']]+1]['cycle0']-r['cycle0']==3 for r in reads)
        window=rows[L+1:A+1]
        events=[sum(r[f'event_{j}'] for r in window) for j in range(1,9)]
        assert events==[0,15,0,0,flush,0,0,other],events
        assert sum(r['retire_valid'] for r in window)==96 and A-L==158
        for r in rows:
            assert r['retire_valid']+sum(r[f'event_{j}'] for j in (1,4,5,6,7,8))==1
        with (a.output/f't4-q3-{variant}-cycles.csv').open('w',newline='') as f:
            writer=csv.DictWriter(f, lineterminator="\n",fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
        summary.append(dict(variant=variant,cycles=n,instret=476,start=L,finish=A,interval=158,instructions=96,cpi=158/96,events=events,excluded_drain=len(samples)-len(rows),source=path.name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),checks='PASS'))
        lanes=[('ID','decode_pc','decode_valid'),('EX','execute_pc','execute_valid'),('MEM','memory_pc','memory_valid'),('serial_wait','serial_wait',None),('behind_serial','behind_serial',None),('hazard request','hazard',None),('event 4: load-use','event_4',None),('event 5: flush','event_5',None),('event 8: other','event_8',None),('Retired','retire_pc','retire_valid')]
        fig,ax=plt.subplots(figsize=(16,9));fig.subplots_adjust(left=.17,right=.99,top=.80,bottom=.15)
        begin,end=L-2,L+12
        for idx,(label,key,valid) in enumerate(lanes):
            y=len(lanes)-idx-1
            ax.axhspan(y-.48,y+.48,color='#f1f5f9' if idx%2==0 else 'white')
            if valid:
                for c in range(begin,end):
                    r=rows[c]
                    if r[valid]:
                        name=names.get(r[key],f'{r[key]:08x}')
                        color={'CSRR':'#0f766e','ADD':'#2563eb','BNE':'#9333ea'}.get(name,'#64748b')
                        ax.add_patch(Rectangle((c+.025,y-.27),.95,.54,facecolor=color,alpha=.12))
                        ax.text(c+.5,y,name,ha='center',va='center',fontsize=9,color=color)
                    else:ax.plot([c,c+1],[y,y],color='#cbd5e1',lw=1)
            else:
                xs=[];ys=[]
                for c in range(begin,end):
                    xs.extend([c,c+1]);ys.extend([y+(.25 if rows[c][key] else -.25)]*2)
                ax.plot(xs,ys,color='#c2410c',lw=1.6)
        for c in range(begin,end+1):ax.axvline(c,color='#e2e8f0',lw=.6,zorder=0)
        ax.set_xlim(begin,end);ax.set_ylim(-.5,len(lanes)-.5)
        ax.set_yticks(range(len(lanes)));ax.set_yticklabels([x[0] for x in reversed(lanes)])
        ax.set_xticks([c+.5 for c in range(begin,end)]);ax.set_xticklabels(range(begin,end))
        ax.set_xlabel('cycle0 | settled clock-low samples, before rising edge',labelpad=15)
        ax.tick_params(length=0,pad=8)
        for sp in ax.spines.values():sp.set_visible(False)
        fig.text(.035,.94,f'T4.Q3 | {variant}',fontsize=23,weight='bold')
        fig.text(.035,.89,'CSR serialization: issue waits and retirement event classification',fontsize=15)
        fig.text(.035,.85,'CSRR 8000006c | ADD 80000070 | DEC 80000074 | BNE 80000080 | AFTER 80000084',fontsize=11)
        fig.text(.035,.055,f'Window (first CSRR, AFTER]: 158 cycles / 96 instructions | other {other}, flush {flush}, load-use 0',fontsize=11)
        fig.text(.035,.025,'ID control signals and MEM event pulses refer to different pipeline cycles. Invalid stage PCs are hidden.',fontsize=10)
        for ext in ('png','svg'):fig.savefig(a.output/f't4-q3-{variant}-waveform.{ext}',dpi=180,facecolor='white')
        plt.close(fig)
        svg=a.output/f't4-q3-{variant}-waveform.svg'
        svg.write_text('\n'.join(l.rstrip() for l in svg.read_text(encoding='utf-8').splitlines())+'\n',encoding='utf-8')
        print(f'{variant}: PASS; other={other}, flush={flush}, load-use=0; CPI={158/96:.6f}')
    (a.output/'t4-q3-summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    (a.output/'t4-q3-signal-paths.json').write_text(json.dumps(mapping,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()
