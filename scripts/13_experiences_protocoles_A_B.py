import pandas as pd, numpy as np, json, warnings; warnings.filterwarnings("ignore")
from sklearn.model_selection import StratifiedKFold, cross_val_predict, GridSearchCV
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.dummy import DummyClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import *
U="/mnt/user-data/uploads/XP-Cube/data/"
df=pd.read_csv(U+"WA_Fn-UseC_-HR-Employee-Attrition.csv"); sp=pd.read_csv(U+"split_70_30_cr3.csv")
df=df.merge(sp,on="EmployeeNumber"); y=(df.Attrition=="Yes").astype(int)
X=pd.get_dummies(df.drop(columns=["Attrition","EmployeeNumber","EmployeeCount","Over18","StandardHours","Jeu"]),drop_first=True).astype(float)
tr=(df.Jeu=="Apprentissage").values; te=~tr
print("train",tr.sum(),"test",te.sum(),"yes test",y[te].sum(),"nvars",X.shape[1])
Xtr,ytr,Xte,yte=X[tr],y[tr],X[te],y[te]
cv=StratifiedKFold(5,shuffle=True,random_state=42)
models={"Dummy":DummyClassifier(strategy="prior"),
 "LR":(make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000)),{"logisticregression__C":[0.01,0.1,1,10]}),
 "RF":(RandomForestClassifier(n_estimators=300,random_state=42,n_jobs=-1),{"max_depth":[4,8,None],"min_samples_leaf":[1,5]}),
 "GB":(GradientBoostingClassifier(random_state=42),{"n_estimators":[100,200],"max_depth":[2,3],"learning_rate":[0.05,0.1]})}
def met(yt,p,thr=0.5):
    h=(p>=thr).astype(int)
    return dict(acc=accuracy_score(yt,h),prec=precision_score(yt,h,zero_division=0),rec=recall_score(yt,h),f1=f1_score(yt,h),auc=roc_auc_score(yt,p),prauc=average_precision_score(yt,p),brier=brier_score_loss(yt,p))
rows=[];P={}
for name,m in models.items():
    if name=="Dummy": est=m.fit(Xtr,ytr); cvauc=np.nan; best={}
    else:
        g=GridSearchCV(m[0],m[1],scoring="roc_auc",cv=cv,n_jobs=-1).fit(Xtr,ytr); est=g.best_estimator_; cvauc=g.best_score_; best=g.best_params_
    # protocole A : modele brut, seuil 0.5
    pA=est.predict_proba(Xte)[:,1]; P[name+"_brut"]=pA
    r=met(yte,pA); r.update(model=name,protocole="A/B brut",cv_auc_train=cvauc,params=str(best)); rows.append(r)
    if name!="Dummy":
        for meth in ["sigmoid","isotonic"]:
            c=CalibratedClassifierCV(est,method=meth,cv=5).fit(Xtr,ytr)   # calibration sur le train uniquement
            p=c.predict_proba(Xte)[:,1]; P[name+"_"+meth]=p
            r=met(yte,p); r.update(model=name,protocole="B "+meth,cv_auc_train=cvauc,params=str(best)); rows.append(r)
R=pd.DataFrame(rows); R.to_csv("out/comparaison_modeles.csv",index=False)
print(R[["model","protocole","acc","prec","rec","f1","auc","prauc","brier"]].round(3).to_string())
# intervalle bootstrap AUC test pour LR brut
rng=np.random.default_rng(42); pb=P["LR_brut"]; a=[]
for _ in range(1000):
    i=rng.integers(0,len(yte),len(yte)); 
    if yte.values[i].sum()>0: a.append(roc_auc_score(yte.values[i],pb[i]))
print("AUC LR IC95 bootstrap",np.percentile(a,[2.5,97.5]).round(3))
# O-E par cellule (Test uniquement), niveaux de hierarchie
T=df[te].copy(); T["O"]=yte.values
base=ytr.mean(); T["B0"]=base
dep=df[tr].groupby("Department").Attrition.apply(lambda s:(s=="Yes").mean()); T["B1"]=T.Department.map(dep)
for k,v in P.items(): T["E_"+k]=v
T["Poste"]=T.Department+"|"+T.JobRole
out=[]
for lvl,cols in [("Total",[]),("Departement",["Department"]),("Poste",["Poste"]),("Dept x HeuresSup",["Department","OverTime"]),("Poste x HeuresSup",["Poste","OverTime"])]:
    G=T.groupby(cols) if cols else T.groupby(lambda i:0)
    for pol in ["B0","B1","E_LR_brut","E_LR_sigmoid","E_LR_isotonic","E_RF_brut","E_RF_isotonic","E_GB_brut","E_GB_isotonic"]:
        s=G.agg(N=("O","size"),O=("O","sum"),E=(pol,"sum"))
        ok=s[(s.N>=30)&(s.E>=5)]
        d=(ok.O-ok.E).abs()
        out.append(dict(niveau=lvl,politique=pol,cellules_total=len(s),cellules_fiables=len(ok),absDelta_median=d.median() if len(ok) else np.nan,absDelta_moy=d.mean() if len(ok) else np.nan,
                        delta_relatif_median=((ok.O-ok.E).abs()/ok.N).median() if len(ok) else np.nan))
C=pd.DataFrame(out); C.to_csv("out/ecart_O_E_par_niveau.csv",index=False)
print(C.round(3).to_string())
T[["EmployeeNumber"]+[c for c in T if c.startswith("E_")]].to_csv("out/scores_test_70_30.csv",index=False)
