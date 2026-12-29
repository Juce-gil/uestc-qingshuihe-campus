"""Extract frame times from native UE CSV captures. Store no machine identifiers, filenames or command lines."""
from pathlib import Path
import sys,csv,json,statistics
def inspect(path):
    with path.open(encoding='utf8') as f:
        rd=csv.DictReader(f)
        rows=list(rd)[:713]
    if len(rows)!=713:raise ValueError('Expected 713 frames')
    stats={'source':'Unreal Engine CSV profiler, DX11, Windows, v-sync off, maximum framerate uncapped',
           'method':'Five third-person views. 45 warm-up frames per view and four trailing transition frames excluded. In-game time advances by 1/30 s per frame. Wall-clock timings from FrameTime only.',
           'views':{}}
    everything=[]
    for j,(name,start,end) in enumerate([('avenue',0,142),('football',142,285),('time_square',285,428),('motto',428,571),('aerial',571,713)]):
        selected=rows[start+45:end-4]
        dur=[float(r['FrameTime']) for r in selected]
        everything.extend(dur)
        avg=statistics.mean(dur)
        stats['views'][name]={'frames':len(dur),'mean_ms':round(avg,2),'median_ms':round(statistics.median(dur),2),
          'p95_ms':round(statistics.quantiles(dur,n=20)[18],2),'equivalent_fps':round(1000/avg,1),
          'average_draws':round(statistics.mean(float(r['RHI/DrawCalls']) for r in selected)),
          'primitives':round(statistics.mean(float(r['RHI/PrimitivesDrawn']) for r in selected)),
          'local_memory_peak_MB':round(max(float(r['GPUMem/LocalUsedMB']) for r in selected))}
    stats['total_samples']=len(everything)
    stats['mean_ms']=round(statistics.mean(everything),3)
    stats['equivalent_fps']=round(1000/statistics.mean(everything),1)
    return stats
if __name__=='__main__':
    for file in sys.argv[1:]:
        path=Path(file)
        report=inspect(path)
        path.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
        print(path.stem,report['mean_ms'],report['equivalent_fps'])
        for n,fields in report['views'].items():print(n,*fields.values())
