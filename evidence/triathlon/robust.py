from stride import *
if __name__=='__main__':
    seeds=[61869,61874,61025,61031,61860,61861,61863,61865,61873,61030,61032,61034]
    for s in seeds:init(s)
    with mp.get_context('fork').Pool(7) as pool,open('robust.jsonl','x') as f:
        def compare(pop,ss):
            rs=pool.map(run,[(v,s) for v in pop for s in ss],chunksize=1)
            group=[]
            for j,v in enumerate(pop):
                rows=rs[j*len(ss):(j+1)*len(ss)]
                vals=[r[0] for r in rows]
                rank=[sum(r[3]>=12 and r[4]<.44 and r[5]<.6 for r in rows),.42*np.mean(vals)+.58*min(vals)]
                group.append([rank,v,rows])
            group.sort(reverse=True);print(json.dumps(group),file=f,flush=True)
            print(group[0][0],np.round([r[2] for r in group[0][-1]],2),flush=True)
            return group
        pop=[r[1] for r in json.load(open('stride_eval.json'))]
        rr=compare(pop,seeds)
        rng=np.random.default_rng(4679)
        for g in range(4):
            pop=[r[1] for r in rr[:3]]+[(rr[i%3][1]+rng.normal(size=len(indices))*.18).tolist() for i in range(11)]
            rr=compare(pop,seeds[:4]+seeds[4+g:7+g])
        final=compare([r[1] for line in open('robust.jsonl') for r in json.loads(line)[:3]],seeds)
        Path('relay5.py').write_text(emit(final[0][1]))
