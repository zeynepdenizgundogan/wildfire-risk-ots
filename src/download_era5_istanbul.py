"""Istanbul hucreleri icin ERA5 saatlik verisini indirir (calisma klasorunde era/ olusturur)."""
import fsspec,h5py,numpy as np,os,calendar,time
from concurrent.futures import ProcessPoolExecutor,as_completed
B='https://nsf-ncar-era5.s3.amazonaws.com/'
LAT=(41.25,41.0); LON0=28.75; NLON=5
jobs=[]
for y,m in [(2024,10),(2024,11),(2024,12)]+[(2025,m) for m in range(1,13)]:
    ym=f'{y}{m:02d}'; last=calendar.monthrange(y,m)[1]; n=(y+(m==12), m%12+1); nx=f'{n[0]}{n[1]:02d}'
    for c in ('128_167_2t','128_168_2d','128_165_10u','128_166_10v'):
        jobs.append((c,ym,f'e5.oper.an.sfc/{ym}/e5.oper.an.sfc.{c}.ll025sc.{ym}0100_{ym}{last}23.nc'))
    for c in ('128_142_lsp','128_143_cp'):
        for a,b in ((ym+'0106',ym+'1606'),(ym+'1606',nx+'0106')):
            jobs.append((c,a,f'e5.oper.fc.sfc.accumu/{ym}/e5.oper.fc.sfc.accumu.{c}.ll025sc.{a}_{b}.nc'))
def run(j):
    c,t,k=j; out=f'era/{c}_{t}.npz'
    if os.path.exists(out): return 'skip'
    for att in range(4):
        try:
            f=h5py.File(fsspec.filesystem('https',client_kwargs={'trust_env':True}).open(B+k,block_size=2**18,cache_type='readahead'),'r')
            i=int(np.argmin(abs(f['latitude'][:]-LAT[0]))); j0=int(np.argmin(abs(f['longitude'][:]-LON0)))
            v=[n for n in f if f[n].ndim>=3][0]; a=f[v][...,i:i+2,j0:j0+NLON]
            tm=f['time'][:] if 'time' in f else f['forecast_initial_time'][:][:,None]+f['forecast_hour'][:][None,:]
            np.savez(out[:-4]+'.tmp.npz',a=a,t=tm); os.replace(out[:-4]+'.tmp.npz',out); return 'ok'
        except Exception as e: err=repr(e); time.sleep(3*2**att)
    return 'FAIL '+k+err
if __name__=='__main__':
    os.makedirs("era", exist_ok=True)
    with ProcessPoolExecutor(12) as ex:
        fs={ex.submit(run,j):j for j in jobs}
        for n,x in enumerate(as_completed(fs),1): print(n,len(jobs),fs[x][:2],x.result(),flush=True)
