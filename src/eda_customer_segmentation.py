from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score
from scipy.stats import mannwhitneyu
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'reports/analytics/final_sql'
OUT = ROOT / 'reports/eda_segmentation'
FEATURES = ['recency', 'frequency', 'monetary']

def save(df, name):
    df.to_csv(OUT / (name + '.csv'), index=False)

def chart(name, draw):
    fig, ax = plt.subplots(figsize=(10, 5))
    draw(ax)
    fig.tight_layout()
    fig.savefig(OUT / (name + '.png'), dpi=150)
    plt.close(fig)

def run():
    start = perf_counter()
    OUT.mkdir(parents=True, exist_ok=True)
    orders = pd.read_csv(SOURCE / 'vw_order_analytics.csv')
    rfm = pd.read_csv(SOURCE / 'vw_customer_rfm.csv')
    monthly = pd.read_csv(SOURCE / 'vw_monthly_business.csv').sort_values('sales_month')
    delivered = orders.loc[orders.order_status.eq('delivered')].copy()
    checks = {'order_count': len(orders)==99441, 'order_unique': orders.order_id.is_unique,
              'customer_count': len(rfm)==93358, 'customer_unique': rfm.customer_unique_id.is_unique,
              'rfm_finite': np.isfinite(rfm[FEATURES]).all().all(),
              'rfm_valid': (rfm.recency.ge(1)&rfm.frequency.ge(1)&rfm.monetary.ge(0)).all(),
              'frequency_total': rfm.frequency.sum()==len(delivered),
              'monetary_total': abs(rfm.monetary.sum()-delivered.merchandise_value.sum())<0.01}
    if not all(checks.values()):
        raise ValueError(f'Input validation failed: {checks}')
    save(orders.isna().sum().rename('missing_count').rename_axis('column').reset_index(), 'missing_values')
    cols = ['item_count','merchandise_value','freight_value','recorded_payment','delivery_days','average_review_score']
    numeric = delivered[cols]
    save(numeric.describe().T.rename_axis('feature').reset_index(), 'descriptive_statistics')
    save(numeric.corr(method='spearman').rename_axis('feature').reset_index(), 'spearman_correlation')
    outliers=[]
    for c in cols:
        s=numeric[c].dropna(); q1,q3=s.quantile([.25,.75]); iqr=q3-q1
        lo,hi=q1-1.5*iqr,q3+1.5*iqr
        outliers.append(dict(feature=c,lower_bound=lo,upper_bound=hi,observations=len(s),outliers=int(((s<lo)|(s>hi)).sum())))
    save(pd.DataFrame(outliers),'iqr_outliers')
    late=delivered.loc[delivered.delivery_status.eq('Late'),'average_review_score'].dropna()
    on=delivered.loc[delivered.delivery_status.eq('On Time'),'average_review_score'].dropna()
    test=mannwhitneyu(late,on,alternative='two-sided')
    save(pd.DataFrame([dict(late_n=len(late),on_time_n=len(on),late_mean=late.mean(),on_time_mean=on.mean(),u_statistic=test.statistic,p_value=test.pvalue,rank_biserial=2*test.statistic/(len(late)*len(on))-1)]),'delivery_review_test')
    chart('monthly_sales',lambda ax:(ax.plot(monthly.sales_month,monthly.merchandise_value,marker='o'),ax.tick_params(axis='x',rotation=75),ax.set(title='Delivered merchandise by month',ylabel='BRL')))
    chart('order_value_distribution',lambda ax:(ax.hist(np.log1p(delivered.merchandise_value),bins=50),ax.set(title='Delivered order value distribution',xlabel='log(1 + BRL)')))
    chart('delivery_review_comparison',lambda ax:(ax.bar(['On Time','Late'],[on.mean(),late.mean()]),ax.set(title='Average order review by delivery status',ylim=(0,5),ylabel='Review score')))
    def heat(ax):
        im=ax.imshow(numeric.corr(method='spearman'),vmin=-1,vmax=1,cmap='coolwarm'); ax.set_xticks(range(len(cols)),cols,rotation=45,ha='right'); ax.set_yticks(range(len(cols)),cols); ax.figure.colorbar(im,ax=ax)
    chart('correlation_heatmap',heat)
    # Tie-preserving percentile scores. Frequency is deliberately discrete.
    rfm['r_score']=np.ceil(rfm.recency.rank(method='average',pct=True,ascending=False)*5).astype(int)
    rfm['f_score']=np.select([rfm.frequency.eq(1),rfm.frequency.eq(2),rfm.frequency.eq(3),rfm.frequency.eq(4)],[1,2,3,4],default=5)
    rfm['m_score']=np.ceil(rfm.monetary.rank(method='average',pct=True)*5).astype(int)
    rfm['rfm_score']=rfm.r_score+rfm.f_score+rfm.m_score
    r,f,m=rfm.r_score,rfm.frequency,rfm.m_score
    rfm['segment']=np.select([(r>=4)&(f>=2)&(m>=4),(f>=2)&(r>=3),(r<=2)&((f>=2)|(m>=4)),(r>=4)&(f==1),(r<=2)&(f==1),(m>=4)],['Champions','Repeat Active','High Value Inactive','Recent One-time','Inactive One-time','High Spend'],default='Developing')
    # Log transform and scale to reduce skew; no customer records removed.
    X=StandardScaler().fit_transform(np.log1p(rfm[FEATURES]))
    evaluations=[]; candidates={}
    for k in range(2,7):
        model=KMeans(n_clusters=k,random_state=42,n_init=10)
        labels=model.fit_predict(X)
        score=silhouette_score(X,labels,sample_size=4000,random_state=42)
        evaluations.append(dict(k=k,silhouette=score,inertia=model.inertia_,smallest_cluster=int(np.bincount(labels).min())))
        candidates[k]=labels
    evaluation=pd.DataFrame(evaluations)
    best=int(evaluation.sort_values(['silhouette','k'],ascending=[False,True]).iloc[0].k)
    rfm['cluster']=candidates[best]
    save(evaluation,'cluster_evaluation')
    def profile(key):
        p=rfm.groupby(key).agg(customers=('customer_unique_id','size'),avg_recency=('recency','mean'),avg_frequency=('frequency','mean'),avg_monetary=('monetary','mean'),total_monetary=('monetary','sum')).reset_index()
        p['customer_share']=100*p.customers/len(rfm); p['sales_share']=100*p.total_monetary/rfm.monetary.sum()
        return p
    segments=profile('segment'); clusters=profile('cluster')
    actions={'Champions':'Test loyalty rewards','Repeat Active':'Test cross-selling','High Value Inactive':'Test targeted reactivation','Recent One-time':'Test second-purchase offer','Inactive One-time':'Test low-cost win-back','High Spend':'Test premium recommendations','Developing':'Test relevant product discovery'}
    segments['recommended_action']=segments.segment.map(actions)
    save(segments,'segment_summary'); save(clusters,'cluster_profiles'); save(rfm,'customer_segments')
    chart('segment_population',lambda ax:(ax.barh(segments.segment,segments.customers),ax.set(title='RFM segment population',xlabel='Customers')))
    chart('segment_sales',lambda ax:(ax.barh(segments.segment,segments.total_monetary),ax.set(title='RFM segment merchandise value',xlabel='BRL')))
    chart('silhouette_evaluation',lambda ax:(ax.plot(evaluation.k,evaluation.silhouette,marker='o'),ax.set(title='Sampled silhouette by cluster count',xlabel='K',ylabel='Silhouette')))
    sample=rfm.sample(n=min(6000,len(rfm)),random_state=42)
    chart('cluster_scatter',lambda ax:(ax.scatter(sample.recency,np.log1p(sample.monetary),c=sample.cluster,s=8,alpha=.5,cmap='tab10'),ax.set(title='Customer clusters (sample)',xlabel='Recency days',ylabel='log(1 + monetary)')))
    checks.update({'segment_coverage': segments.customers.sum()==len(rfm),'cluster_coverage': clusters.customers.sum()==len(rfm),'segment_sales': abs(segments.total_monetary.sum()-rfm.monetary.sum())<.01,'cluster_sales': abs(clusters.total_monetary.sum()-rfm.monetary.sum())<.01,'score_bounds': rfm[['r_score','f_score','m_score']].apply(lambda s:s.between(1,5).all()).all(),'cluster_count': rfm.cluster.nunique()==best})
    save(pd.DataFrame([{'check':k,'status':'PASS' if v else 'FAIL'} for k,v in checks.items()]),'validation')
    if not all(checks.values()): raise ValueError(f'Validation failed: {checks}')
    print('\nSEGMENT SUMMARY\n',segments.to_string(index=False))
    print('\nCLUSTER EVALUATION\n',evaluation.to_string(index=False))
    print('\nCLUSTER PROFILES\n',clusters.to_string(index=False))
    print('\nFINAL BATCH 4 SUMMARY')
    print(f'Customers: {len(rfm)}\nDelivered orders: {len(delivered)}\nSelected K: {best}\nValidation: {sum(checks.values())}/{len(checks)}\nElapsed seconds: {perf_counter()-start:.2f}\nReports: {OUT}')
    print('[SUCCESS] EDA and segmentation completed.')

if __name__=='__main__':
    run()
