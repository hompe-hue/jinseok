# ILLUSTRATIVE Monte Carlo; trip distribution is an assumption
import numpy as np
from reserve_check import dc,E1
rng=np.random.default_rng(1);N=1500;dt=5.
def trips(n):
    out=[]
    for _ in range(n):
        P=[];C=[]
        v=rng.uniform(90,120);k=0
        for _s in range(rng.integers(3,8)):
            Lf=rng.uniform(5,25);n1=int(Lf/v*3600/dt);P+= [dc(v,0)]*n1
            if rng.random()<.5:
                H=rng.uniform(100,600);g=rng.choice([.03,.04,.05]);n2=int(H/np.sin(np.arctan(g))/1000/v*3600/dt)
                P+=[dc(v,g)]*n2; g2=-g; pw=dc(v,g2); P+=[max(pw*.8 if pw<0 else pw,-40)]*n2
        out.append((np.array(P),rng.uniform(20,40)))
    return out
def run(tr,rule,par,Escale=1.,Pg=26,floor=5):
    viol=0;gen=0;end=0;load=0;st=0;sh=[]
    E=E1*Escale
    for P,s0 in tr:
        s=s0;on=False;f=P[0];mn=s
        need=np.zeros(len(P))
        if rule=='preview': # look ahead par minutes: max cumulative deficit with generator on
            c=np.r_[0,np.cumsum((P-Pg)*dt/3600)];w=int(par*60/dt)
            for i in range(0,len(P)):
                need[i]=max(0,c[i:i+w+1].max()-c[i])/E
        for i,p in enumerate(P):
            f+=(p-f)*dt/60
            x= par if rule=='fixed' else floor+1+ (need[i] if rule=='preview' else max(0,f-Pg)*par/60/E)
            if not on and s<x: on=True;st+=1
            elif on and s>x+3: on=False
            pg=Pg if on else 0;gen+=pg*dt/3600;s-=(p-pg)*dt/3600/E;mn=min(mn,s)
        viol+=mn<floor;end+=s;sh.append(floor-mn)
    n=len(tr);return round(100*viol/n,1),round(gen/n,2),round(end/n,1),round(st/n,2)
if __name__=='__main__':
    tr=trips(N)
    for Es in(1.,.35):
        print('pack kWh',58*Es)
        for r,ps in(('fixed',(6,8,10,12,15,20,25,30)),('load',(5,10,20)),('preview',(5,10,15,30))):
            for p in ps:print(r,p,run(tr,r,p,Es))
