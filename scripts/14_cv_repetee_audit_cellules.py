# Audit de calibration orienté cellule du cube : CV répétée imbriquée sur les 1470 employés (toute calibration apprise hors du pli de test)
import pandas as pd, numpy as np, warnings, json; warnings.filterwarnings("ignore")
from sklearn.model_selection import RepeatedStratifiedKFold, StratifiedKFold
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import roc_auc_score, brier_score_loss, log_loss
U="/mnt/user-data/uploads/XP-Cube/data/"
df=pd.read_csv(U+"WA_Fn-UseC_-HR-Employee-Attrition.csv"); y=(df.Attrition=="Yes").astype(int).values
X=pd.get_dummies(df.drop(columns=["Attrition","EmployeeNumber","EmployeeCount","Over18","StandardHours"]),drop_first=True).astype(float).values
df["Poste"]=df.Department+"|"+df.JobRole
df["Anc"]=pd.cut(df.YearsAtCompany,[-1,2,5,10,100],labels=["0-2","3-5","6-10","11+"]).astype(str)
# attributs de cube utilisés par la recalibration (dimensions du cube uniquement, pas de nouvelle information métier)
C=pd.get_dummies(df[["Department","OverTime","JobLevel","Anc","BusinessTravel"]].astype(str)).astype(float).values
lg=lambda p:np.log(np.clip(p,1e-6,1-1e-6)/(1-np.clip(p,1e-6,1-1e-6)))
def base(name):
    if name=="LR": return make_pipeline(StandardScaler(),LogisticRegression(C=0.1,max_iter=3000))
    if name=="RF": return RandomForestClassifier(n_estimators=300,max_depth=8,min_samples_leaf=5,random_state=42,n_jobs=-1)
    return GradientBoostingClassifier(n_estimators=200,max_depth=2,learning_rate=0.05,random_state=42)
def inner_oof(name,Xa,ya,seed):
    o=np.zeros(len(ya)); 
    for a,b in StratifiedKFold(5,shuffle=True,random_state=seed).split(Xa,ya):
        o[b]=base(name).fit(Xa[a],ya[a]).predict_proba(Xa[b])[:,1]
    return o
REP=10; rskf=RepeatedStratifiedKFold(n_splits=5,n_repeats=REP,random_state=42)
pol=["brut","sigmoide","isotonique","CMC"]
P={(m,q):np.zeros((REP,len(y))) for m in ["LR","RF","GB"] for q in pol}
for k,(tr,te) in enumerate(rskf.split(X,y)):
    r=k//5
    for m in ["LR","RF","GB"]:
        po=inner_oof(m,X[tr],y[tr],k); f=base(m).fit(X[tr],y[tr]); pt=f.predict_proba(X[te])[:,1]
        P[(m,"brut")][r,te]=pt
        s=LogisticRegression(C=1e6,max_iter=1000).fit(lg(po).reshape(-1,1),y[tr]); P[(m,"sigmoide")][r,te]=s.predict_proba(lg(pt).reshape(-1,1))[:,1]
        iso=IsotonicRegression(out_of_bounds="clip",y_min=0,y_max=1).fit(po,y[tr]); P[(m,"isotonique")][r,te]=np.clip(iso.predict(pt),1e-4,1-1e-4)
        # CMC : recalibration régularisée par attributs de cube (décalages de log-cotes avec rétrécissement L2)
        Z=lambda p,idx:np.hstack([lg(p).reshape(-1,1),C[idx]])
        c=LogisticRegression(C=0.05,max_iter=3000).fit(Z(po,tr),y[tr]); P[(m,"CMC")][r,te]=c.predict_proba(Z(pt,te))[:,1]
def ece(p,yy,b=10):
    q=np.minimum((p*b).astype(int),b-1); return sum(abs(yy[q==i].mean()-p[q==i].mean())*(q==i).mean() for i in range(b) if (q==i).any())
levels={"Total":[],"Departement":["Department"],"Heures sup":["OverTime"],"Niveau":["JobLevel"],"Anciennete":["Anc"],"Deplacement":["BusinessTravel"],
 "Poste":["Poste"],"Dept x HeuresSup":["Department","OverTime"],"Poste x HeuresSup":["Poste","OverTime"],"Niveau x HeuresSup":["JobLevel","OverTime"],"Dept x Anciennete":["Department","Anc"]}
def audit(p):
    res={}
    for L,cols in levels.items():
        g=df.assign(p=p,v=p*(1-p),O=y).groupby(cols) if cols else df.assign(p=p,v=p*(1-p),O=y).groupby(lambda i:0)
        s=g.agg(N=("O","size"),O=("O","sum"),E=("p","sum"),V=("v","sum")); s=s[(s.N>=30)&(s.E>=5)]
        if len(s)==0: continue
        z=(s.O-s.E)/np.sqrt(s.V)
        res[L]=dict(cells=len(s),abs_delta_rel=((s.O-s.E).abs()/s.N).mean(),z2=(z**2).mean(),part_z196=(z.abs()>1.96).mean())
    return res
rows=[];cell=[]
for (m,q),M in P.items():
    pr=[audit(M[r]) for r in range(REP)]
    rows.append(dict(modele=m,calibration=q,brier=np.mean([brier_score_loss(y,M[r]) for r in range(REP)]),brier_sd=np.std([brier_score_loss(y,M[r]) for r in range(REP)]),
      logloss=np.mean([log_loss(y,M[r]) for r in range(REP)]),auc=np.mean([roc_auc_score(y,M[r]) for r in range(REP)]),auc_sd=np.std([roc_auc_score(y,M[r]) for r in range(REP)]),ece=np.mean([ece(M[r],y) for r in range(REP)])))
    for L in levels:
        v=[a[L] for a in pr if L in a]
        if v: cell.append(dict(modele=m,calibration=q,niveau=L,cellules=np.mean([x["cells"] for x in v]),abs_delta_rel=np.mean([x["abs_delta_rel"] for x in v]),z2=np.mean([x["z2"] for x in v]),part_hors_95=np.mean([x["part_z196"] for x in v])))
# baselines B0 (taux global du pli) et B1 (taux par département du pli)
for nm in ["B0","B1"]:
    M=np.zeros((REP,len(y)))
    for k,(tr,te) in enumerate(rskf.split(X,y)):
        r=k//5
        M[r,te]=y[tr].mean() if nm=="B0" else df.iloc[te].Department.map(pd.Series(y[tr]).groupby(df.Department.values[tr]).mean()).values
    rows.append(dict(modele=nm,calibration="-",brier=np.mean([brier_score_loss(y,M[r]) for r in range(REP)]),brier_sd=np.std([brier_score_loss(y,M[r]) for r in range(REP)]),logloss=np.mean([log_loss(y,M[r]) for r in range(REP)]),auc=np.mean([roc_auc_score(y,M[r]) for r in range(REP)]),auc_sd=0,ece=np.mean([ece(M[r],y) for r in range(REP)])))
    pr=[audit(M[r]) for r in range(REP)]
    for L in levels:
        v=[a[L] for a in pr if L in a]
        if v: cell.append(dict(modele=nm,calibration="-",niveau=L,cellules=np.mean([x["cells"] for x in v]),abs_delta_rel=np.mean([x["abs_delta_rel"] for x in v]),z2=np.mean([x["z2"] for x in v]),part_hors_95=np.mean([x["part_z196"] for x in v])))
G=pd.DataFrame(rows); G.to_csv("out/cv_repetee_global.csv",index=False); Cc=pd.DataFrame(cell); Cc.to_csv("out/cv_repetee_cellules.csv",index=False)
print(G.round(4).to_string()); 
print(Cc.pivot_table(index="niveau",columns=["modele","calibration"],values="abs_delta_rel").round(3)[[("LR","brut"),("LR","sigmoide"),("LR","isotonique"),("LR","CMC"),("B0","-"),("B1","-")]].to_string())
print(Cc.pivot_table(index="niveau",columns=["modele","calibration"],values="z2").round(2)[[("LR","brut"),("LR","sigmoide"),("LR","isotonique"),("LR","CMC"),("B0","-"),("B1","-")]].to_string())
# bootstrap pairé employés : Brier LR brut vs CMC vs B0 (moyenne des 10 répétitions)
rng=np.random.default_rng(0); e=lambda M:((M-y)**2).mean(0)
def bs(a,b):
    d=e(a)-e(b); bb=[d[rng.integers(0,len(y),len(y))].mean() for _ in range(2000)]; return d.mean(),np.percentile(bb,[2.5,97.5])
for a,b in [(("LR","brut"),("LR","CMC")),(("LR","brut"),("LR","sigmoide")),(("LR","brut"),("GB","brut")),(("LR","brut"),("RF","brut")),(("GB","brut"),("GB","isotonique"))]:
    print("dBrier",a,"-",b,[round(x,5) if not hasattr(x,'__len__') else x.round(5) for x in bs(P[a],P[b])])
np.save("out/oof_LR_CMC.npy",P[("LR","CMC")].mean(0)); np.save("out/oof_LR_brut.npy",P[("LR","brut")].mean(0))
