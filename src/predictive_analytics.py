"""Historical order-risk experiments and monthly sales forecasting."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import joblib
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (precision_score, recall_score, f1_score, fbeta_score, roc_auc_score, average_precision_score, accuracy_score, ConfusionMatrixDisplay)
from sklearn.inspection import permutation_importance
from xgboost import XGBClassifier
from statsmodels.tsa.holtwinters import SimpleExpSmoothing
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'reports/analytics/final_sql'
OUT=ROOT/'reports/predictive_analytics'
MODELS=ROOT/'models/predictive_analytics'
OUT.mkdir(parents=True,exist_ok=True); MODELS.mkdir(parents=True,exist_ok=True)
SEED=42

def metrics(y,p,t):
    pred=p>=t
    return dict(accuracy=accuracy_score(y,pred),precision=precision_score(y,pred,zero_division=0),recall=recall_score(y,pred,zero_division=0),f1=f1_score(y,pred,zero_division=0),f2=fbeta_score(y,pred,beta=2,zero_division=0),roc_auc=roc_auc_score(y,p),average_precision=average_precision_score(y,p))

def classify(data,name,target,features):
    # Fixed chronological cutoffs, with a 60-day outcome maturation gap.
    train=data[(data.purchase<'2018-01-01') & (data.outcome<'2018-03-01')]
    val=data[(data.purchase>='2018-03-01') & (data.purchase<'2018-05-01') & (data.outcome<'2018-07-01')]
    test=data[(data.purchase>='2018-07-01') & (data.purchase<'2018-09-01')]
    for part in (train,val,test):
        if part[target].nunique()!=2: raise ValueError(f'{name}: split lacks both classes')
    X,y=train[features],train[target]; V,z=val[features],val[target]; T,w=test[features],test[target]
    cats=['customer_state']; nums=[c for c in features if c not in cats]
    def prep():
        return ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median')),('scale',StandardScaler())]),nums),('cat',OneHotEncoder(handle_unknown='ignore'),cats)])
    ratio=(y==0).sum()/(y==1).sum()
    candidates={'dummy':DummyClassifier(strategy='prior'),'logistic':LogisticRegression(class_weight='balanced',max_iter=1000),'random_forest':RandomForestClassifier(n_estimators=120,max_depth=12,min_samples_leaf=10,class_weight='balanced_subsample',random_state=SEED,n_jobs=2),'xgboost':XGBClassifier(n_estimators=150,max_depth=4,learning_rate=.07,scale_pos_weight=ratio,random_state=SEED,n_jobs=2,eval_metric='logloss')}
    rows=[]; fitted={}
    for key,est in candidates.items():
        model=Pipeline([('prep',prep()),('model',est)]).fit(X,y)
        p=model.predict_proba(V)[:,1]
        t=max(np.linspace(.05,.95,91),key=lambda t:fbeta_score(z,p>=t,beta=2,zero_division=0))
        rows.append(dict(model=key,threshold=t,**metrics(z,p,t))); fitted[key]=model
    table=pd.DataFrame(rows).sort_values('average_precision',ascending=False)
    table.to_csv(OUT/f'{name}_validation.csv',index=False)
    best=table[table.model!='dummy'].iloc[0]; model=fitted[best.model]; t=float(best.threshold)
    p=model.predict_proba(T)[:,1]; result=dict(task=name,model=best.model,threshold=t,train_rows=len(train),validation_rows=len(val),test_rows=len(test),test_positive_rate=w.mean(),**metrics(w,p,t))
    baseline=metrics(w,fitted['dummy'].predict_proba(T)[:,1],.5)
    result['baseline_average_precision']=baseline['average_precision']
    pd.DataFrame([result]).to_csv(OUT/f'{name}_test.csv',index=False)
    # Importance on validation data, not used for model selection.
    sample=val.sample(min(3000,len(val)),random_state=SEED)
    imp=permutation_importance(model,sample[features],sample[target],scoring='average_precision',n_repeats=3,random_state=SEED,n_jobs=1)
    pd.DataFrame({'feature':features,'importance':imp.importances_mean}).sort_values('importance',ascending=False).to_csv(OUT/f'{name}_importance.csv',index=False)
    ConfusionMatrixDisplay.from_predictions(w,p>=t); plt.title(name); plt.tight_layout(); plt.savefig(OUT/f'{name}_confusion.png',dpi=150); plt.close()
    joblib.dump({'pipeline':model,'threshold':t,'features':features,'task':name},MODELS/f'{name}.joblib')
    return result

def forecast():
    d=pd.read_csv(SOURCE/'vw_monthly_business.csv'); d['month']=pd.to_datetime(d.sales_month).dt.to_period('M')
    s=d.set_index('month').merchandise_value.sort_index().loc['2017-01':'2018-08'].astype(float)
    if len(s)!=20 or s.index.has_duplicates or s.isna().any(): raise ValueError('Expected 20 complete monthly observations')
    def predict(h,method):
        if method=='naive': return float(h.iloc[-1])
        if method=='moving_average': return float(h.iloc[-3:].mean())
        return float(SimpleExpSmoothing(h.to_numpy(), initialization_method='estimated').fit().forecast(1)[0])
    methods=['naive','moving_average','exponential_smoothing']; rows=[]
    for m in methods:
        for i in range(12,len(s)):
            rows.append(dict(method=m,month=str(s.index[i]),actual=s.iloc[i],forecast=predict(s.iloc[:i],m),split='validation' if i<16 else 'test'))
    r=pd.DataFrame(rows); r['absolute_error']=(r.actual-r.forecast).abs(); r.to_csv(OUT/'forecast_backtest.csv',index=False)
    scores=r.groupby(['method','split']).absolute_error.mean().unstack(); scores.to_csv(OUT/'forecast_metrics.csv')
    best=scores.validation.idxmin(); future=predict(s,best)
    pd.DataFrame([{'month':str(s.index[-1]+1),'method':best,'forecast':future}]).to_csv(OUT/'next_month_forecast.csv',index=False)
    plt.figure(figsize=(9,4)); plt.plot(s.index.astype(str),s.values,label='Actual'); plt.scatter(str(s.index[-1]+1),future,label='Forecast'); plt.xticks(rotation=60); plt.legend(); plt.tight_layout(); plt.savefig(OUT/'sales_forecast.png',dpi=150); plt.close()
    print('\nFORECAST SUMMARY\n',scores.to_string(),f'\nSelected: {best}; next historical month estimate: {future:.2f}')

def main():
    d=pd.read_csv(SOURCE/'vw_order_analytics.csv',low_memory=False)
    if len(d)!=99441 or not d.order_id.is_unique: raise ValueError('Order integrity failed')
    d['purchase']=pd.to_datetime(d.order_purchase_timestamp,errors='raise')
    d['outcome']=pd.to_datetime(d.order_delivered_customer_date,errors='coerce')
    d['month']=d.purchase.dt.month; d['weekday']=d.purchase.dt.day_of_week; d['hour']=d.purchase.dt.hour
    # Only purchase-time attributes; final item/payment totals may reflect later changes.
    features=['customer_state','month','weekday','hour']
    late=d[(d.order_status=='delivered') & d.delivery_status.isin(['Late','On Time']) & d.outcome.notna()].copy()
    late['target']=(late.delivery_status=='Late').astype(int)
    # Review timestamps are not in this export: conservative historical proxy,
    # not a fully verified point-in-time review label experiment.
    review=d[(d.order_status=='delivered') & d.average_review_score.notna() & d.outcome.notna()].copy()
    review['target']=(review.average_review_score<=2).astype(int)
    review['outcome']=review.outcome+pd.Timedelta(days=30)
    results=[classify(late,'late_delivery','target',features),classify(review,'negative_review','target',features)]
    pd.DataFrame(results).to_csv(OUT/'classification_summary.csv',index=False)
    print('\nCLASSIFICATION SUMMARY\n',pd.DataFrame(results).to_string(index=False))
    forecast()
    print('\nFINAL BATCH 5 SUMMARY\nClassification tasks: 2\nForecast tasks: 1\nReports:',OUT,'\n[SUCCESS] Predictive analytics completed.')
if __name__=='__main__': main()

