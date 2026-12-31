import re,sys,json
from pathlib import Path
root=Path(__file__).resolve().parent
def export(s,dwell):
    out=''
    for key,src in [('Swim',s),('Cycle',(root/'parents/cycle.py').read_text()),('Run',(root/'parents/run.py').read_text())]:
        src=re.sub(r'\bP\b',key+'Params',src.replace('SubmittedPolicy',key)).replace("if o['gun_fired'][0]:","if o['stage_time'][0]>"+str(dwell)+":")
        out+=src+'\n'
    return out+'''
class SubmittedPolicy(AthletePolicy):
    name="Relay"
    def reset(self,meta):
        self.legs=Swim(),Cycle(),Run()
        for leg in self.legs:leg.reset(meta)
    def act(self,o):
        return self.legs[int(np.argmax(o['stage']))].act(o)
'''
if __name__=='__main__':
    (root/sys.argv[2]).write_text(export(Path(sys.argv[1]).read_text(),float(sys.argv[3])))
