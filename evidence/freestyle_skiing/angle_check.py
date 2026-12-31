"""Diagnose how pitch at ski contact depends on the release decision."""
import json
import sys

for path in sys.argv[1:]:
    data=[r for r in map(json.loads,open(path)) if 'open' in r and 'impact' in r]
    print('seed score omega rem p_est real_rem p_impact omega_impact')
    for r in sorted(data,key=lambda x:x['open'][4]):
        t,p,h,v,om,rem,est=r['open']
        td,pd,od,*_=r['impact']
        print(r['seed'],r['raw'],*(round(x,3) for x in (om,rem,est,td-t,pd,od)))
