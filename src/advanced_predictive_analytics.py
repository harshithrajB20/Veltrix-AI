"""Retrospective order-risk experiment; final item records proxy checkout snapshot."""
from pathlib import Path
import numpy as np
import pandas as pd
from sqlalchemy import text
from database import get_engine
import predictive_analytics as base

ROOT = Path(__file__).resolve().parents[1]
base.OUT = ROOT / 'reports/predictive_analytics/advanced'
base.MODELS = ROOT / 'models/predictive_analytics/advanced'
base.OUT.mkdir(parents=True, exist_ok=True)
base.MODELS.mkdir(parents=True, exist_ok=True)

SQL = '''SELECT i.order_id, COUNT(*) AS checkout_items,
 SUM(i.price) AS checkout_price, SUM(i.freight_value) AS checkout_freight,
 COUNT(DISTINCT i.seller_id) AS seller_count,
 COUNT(DISTINCT i.product_id) AS product_count,
 AVG(p.product_weight_g) AS mean_weight,
 AVG(p.product_length_cm*p.product_height_cm*p.product_width_cm) AS mean_volume,
 AVG(CASE WHEN s.seller_state=c.customer_state THEN 0 ELSE 1 END) AS interstate_share,
 COUNT(DISTINCT p.product_category_name) AS category_count
 FROM order_items i JOIN products p ON p.product_id=i.product_id
 JOIN sellers s ON s.seller_id=i.seller_id
 JOIN orders o ON o.order_id=i.order_id
 JOIN customers c ON c.customer_id=o.customer_id
 GROUP BY i.order_id'''

REVIEW_SQL = '''SELECT order_id, MAX(review_answer_timestamp) AS review_available
 FROM reviews GROUP BY order_id'''


def main():
    engine = get_engine()
    try:
        with engine.connect() as conn:
            items = pd.read_sql_query(text(SQL), conn)
            reviews = pd.read_sql_query(text(REVIEW_SQL), conn)
    finally:
        engine.dispose()
    d = pd.read_csv(base.SOURCE/'vw_order_analytics.csv', low_memory=False)
    d = d.merge(items, on='order_id', how='left', validate='one_to_one').merge(reviews, on='order_id', how='left', validate='one_to_one')
    if len(d) != 99441 or not d.order_id.is_unique:
        raise ValueError('Order integrity failed')
    d['purchase'] = pd.to_datetime(d.order_purchase_timestamp)
    d['outcome'] = pd.to_datetime(d.order_delivered_customer_date, errors='coerce')
    d['review_available'] = pd.to_datetime(d.review_available, errors='coerce')
    d['month'] = d.purchase.dt.month
    d['weekday'] = d.purchase.dt.day_of_week
    d['hour'] = d.purchase.dt.hour
    d['promised_days'] = (pd.to_datetime(d.order_estimated_delivery_date, errors='coerce')-d.purchase).dt.total_seconds()/86400
    d.loc[d.promised_days<0,'promised_days'] = np.nan
    d['freight_ratio'] = d.checkout_freight / (d.checkout_price+d.checkout_freight).replace(0,np.nan)
    features = ['customer_state','month','weekday','hour','checkout_items','checkout_price','checkout_freight','seller_count','product_count','mean_weight','mean_volume','interstate_share','category_count','promised_days','freight_ratio']
    for c in features[1:]:
        d[c] = pd.to_numeric(d[c], errors='coerce').replace([np.inf,-np.inf],np.nan)
    late = d[(d.order_status=='delivered') & d.delivery_status.isin(['Late','On Time']) & d.outcome.notna() & (d.outcome>=d.purchase)].copy()
    late['target'] = (late.delivery_status=='Late').astype(int)
    review = d[(d.order_status=='delivered') & d.average_review_score.notna() & d.outcome.notna() & d.review_available.notna() & (d.review_available>=d.purchase)].copy()
    review['target'] = (review.average_review_score<=2).astype(int)
    review['outcome'] = review[['outcome','review_available']].max(axis=1)
    results = [base.classify(late,'late_delivery','target',features),base.classify(review,'negative_review','target',features)]
    result = pd.DataFrame(results)
    result.to_csv(base.OUT/'classification_summary.csv',index=False)
    print('\nADVANCED CLASSIFICATION SUMMARY\n',result.to_string(index=False))
    print('\nFINAL BATCH 5.1 SUMMARY\nFeatures:',len(features),'\nReports:',base.OUT,'\n[SUCCESS] Advanced experiment completed.')

if __name__=='__main__':
    main()
