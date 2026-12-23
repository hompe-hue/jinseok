import re,subprocess,ctypes as C,numpy as np,json,zipfile,xml.etree.ElementTree as E
import pandas as pd
def body(name):
    s=zipfile.ZipFile(f'/mnt/user-data/outputs/EREV_Cases_20261223/{name}.proj').read('project.xml').decode()
    i=s.index('/* '+name.split('_')[3]+':');j=s.index('</str>',i);return E.fromstring('<a>'+s[i:j]+'</a>').text
T=json.load(open('tables.json'));P=json.load(open('proto/PACK_INPUTS.json'));u=P['curves']['IdleVoltage'];r=P['curves']['OhmicResistanceDischarge']
zipfile.ZipFile('/mnt/user-data/uploads/CRUISEM/EREV_Request26_MS720.fmu').extract('sources/EREV_Request26.c','fmu')
src=open('fmu/sources/EREV_Request26.c').read();core=src[src.index('enum { OFF'):src.index('API String fmi2GetTypesPlatform')]
R='/home/claude/hompe-hue/jinseok/research/erev_progress/raw/120kmh_4pct_600s_S0/BMS.csv.gz'
d=pd.read_csv(R,skiprows=[1]);d.columns=[c.split(' (')[0].replace('In/','') for c in d.columns]
arr=np.c_[d['Motor DC Actual']*1e3,d['Drive Load In'],d['Motor Torque Max'],d['Motor Speed'],d['Motor Total Loss']*1e3 if d['Motor Total Loss'].max()<100 else d['Motor Total Loss']]
arr.astype('<f8').tofile('in.bin')
def tab(v):return '{'+','.join(repr(float(x)) for x in v)+'}'
def run(name,lim):
    t=T[lim];c='''#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#define min(a,b) fmin(a,b)
#define max(a,b) fmax(a,b)
static void ctl(double realTime,double*a,double*y){%s}
#undef min
#undef max
%s
static double X[]=%s,OV[]=%s,XR[]=%s,RV[]=%s,XT[]=%s,TV[]=%s;
static double ip(double*x,double*v,int n,double q){int l=0,h=n-1;if(q<=x[0])return v[0];while(h-l>1){int m=(l+h)/2;if(x[m]>q)h=m;else l=m;}return v[l]+(v[h]-v[l])*(q-x[l])/(x[h]-x[l]);}
int main(){static double D[72001][5];FILE*f=fopen("in.bin","rb");fread(D,8,72001*5,f);Bench b;defaults(&b);double soc=16,y[45]={0},a[11],sh=0,shm=0,maxd=0,E=0,prev=0,t1=-1;int n=0,ch=0;
for(int k=0;k<360000;k++){double t=k*.002;int i=k/5;double w=(k%%5)/5.0,q[5];for(int j=0;j<5;j++)q[j]=D[i][j]*(1-w)+D[i+1][j]*w;
double av=ip(XT,TV,%d,soc)*1e3,g=delivered(&b);double o=ip(X,OV,%d,soc),R=ip(XR,RV,%d,soc);double pl=q[0]+400;double pb=pl-g;if(pb>av+1000){sh+=.002;if(pb-av>shm)shm=pb-av;if(t1<0)t1=t;}if(pb>av)pb=av;
a[0]=pb+g-400;a[1]=400;a[2]=70000;a[3]=o;a[4]=soc;a[5]=q[1];a[6]=q[2];a[7]=q[3];a[8]=0;a[9]=av;a[10]=q[4];ctl(t,a,y);if(y[0]!=prev){if(ch++<6)printf("  t=%%.3f req=%%g soc=%%.2f margin=%%.1f\\n",t,y[0],soc,y[19]/1e3);prev=y[0];}
b.voltage=o;b.request=y[0];b.load=pl;b.charge=70000;b.time=t+.002;sample(&b,t+.002,.002);E+=delivered(&b)*.002/3.6e6;if(fabs(y[20]-delivered(&b))>maxd)maxd=fabs(y[20]-delivered(&b));
double I=2*pb/(o+sqrt(o*o-4*R*pb));soc-=I*.002/36/180;n=b.starts;}
printf("%s %s end SOC %%.3f starts %%d gen %%.3f kWh short %%.1fs from %%.1f max %%.1fkW est-vs-source max diff %%.0fW\\n",soc,n,E,sh,t1,shm/1e3,maxd);}'''%(body(name),core,tab(u['soc_percent']),tab(u['value']),tab(r['soc_percent']),tab(r['value']),tab(t['soc']),tab(t['kW']),len(t['soc']),len(u['value']),len(r['value']),name,lim)
    open('t.c','w').write(c);subprocess.run(['gcc','-O2','-w','t.c','-lm','-o','t'],check=True);print(subprocess.run(['./t'],capture_output=True,text=True).stdout)
for n,l in(('E_120_4_S3','M0'),('E_120_4_S4','M0'),('E_120_4_S0_LimA','A'),('E_120_4_S2_LimA','A'),('E_120_4_S3_LimA','A'),('E_120_4_S4_LimA','A')):
    run(n,l)
