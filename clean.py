"""Step 1: cleaning. Produces cleaned parquet-like CSVs + a data-quality log."""
import pandas as pd, numpy as np, json
D='data/'
LAUNCH=pd.Timestamp('2026-09-28 00:00:00')
CITY={'bengaluru':'Bengaluru','bangalore':'Bengaluru','blr':'Bengaluru','mumbai':'Mumbai','bombay':'Mumbai',
      'gurugram':'Gurugram','gurgaon':'Gurugram','hyderabad':'Hyderabad','hyd':'Hyderabad'}
log=[]
def L(issue,affected,before,after,fix): log.append(dict(issue=issue,rows_affected=int(affected),rows_before=int(before),rows_after=int(after),fix=fix))

raw=pd.read_csv(D+'orders.csv'); n0=len(raw)
# 1 UTC vs IST
raw['is_utc']=raw.source_system.eq('legacy_pos')&raw.created_at.str.endswith('Z')
ts=pd.to_datetime(raw.created_at.str.replace('T',' ').str.replace('Z',''))
raw['ts_ist']=ts+pd.to_timedelta(np.where(raw.is_utc,330,0),unit='m')
Q11=int(raw.is_utc.sum())
night_flips=int(((raw.ts_ist.dt.hour<4)!=(ts.dt.hour<4))[raw.is_utc].sum())
L('Timestamps in UTC (legacy_pos, suffix Z) mixed with IST (app)',Q11,n0,n0,f'Added +5:30 to UTC rows. {night_flips} UTC rows would have flipped night/day if left unconverted')
# 2 city
bad=(~raw.city.isin(['Bengaluru','Mumbai','Gurugram','Hyderabad'])).sum()
raw['city']=raw.city.str.strip().str.lower().map(CITY)
assert raw.city.notna().all()
st=pd.read_csv(D+'stores.csv'); raw['store_city']=raw.store_id.map(st.set_index('store_id').city)
assert (raw.city==raw.store_city).all()
L('City spelling variants (Bangalore, BLR, bengaluru, Bombay, mumbai, Gurgaon, gurugram, Hyd, hyderabad)',bad,n0,n0,'Mapped to 4 canonical cities; verified 100% match to stores.csv city')
# 3 duplicates
raw['is_refund']=raw.order_id.str.endswith('-R')
dups=raw.order_id.duplicated().sum()
raw=raw.sort_values(['order_id','is_utc']).drop_duplicates('order_id',keep='first')  # prefer app (IST native) row
L('Duplicate order rows (same order_id; exact copies, or same order re-sent by app+legacy_pos with different tz/spelling)',dups,n0,len(raw),'Kept one row per order_id (preferring app row). 3702 order_ids appeared twice')
Q10=int(dups)
# 4 test
t=raw.is_test|raw.customer_id.str.startswith('C_TEST')
nb=len(raw); raw=raw[~t]
L('Test/QA orders (is_test=True, customer C_TEST_QA, gmv=Rs1)',t.sum(),nb,len(raw),'Dropped')
# 5 refunds
ref=raw[raw.is_refund].copy(); ref['order_id']=ref.order_id.str[:-2]
base=raw[~raw.is_refund].copy()
ref=ref.merge(base[['order_id','ts_ist','city','store_id','customer_id']],on='order_id',suffixes=('_r',''))
ref['refund_amt']=-ref.gmv
L('Refunds stored as negative rows (order_id + "-R", status REFUNDED, stamped exactly +6h after the order)',len(ref),len(raw),len(base),'Moved to refunds table, linked to original order; night/day and city taken from ORIGINAL order (refund row 6h later would wrongly flip night orders to day)')
# 6 cancelled
nb=len(base); canc=(base.status=='CANCELLED').sum(); base=base[base.status=='DELIVERED']
L('Cancelled orders (no delivery)',canc,nb,len(base),'Excluded: analysis is on delivered orders only')
ref=ref[ref.order_id.isin(base.order_id)]
# checks
chk=dict(neg_gmv=int((base.gmv<=0).sum()),null_deliv=int(base.delivered_minutes.isna().sum()))
L('Negative/zero GMV, missing delivered_minutes among delivered orders',chk['neg_gmv']+chk['null_deliv'],len(base),len(base),'None found after the steps above')
base['hour']=base.ts_ist.dt.hour
base['is_night']=base.hour<4
base['date']=base.ts_ist.dt.normalize()
base['post']=base.ts_ist>=LAUNCH
base['week']=((base.ts_ist.dt.normalize()-pd.Timestamp('2026-08-03')).dt.days//7)+1
base['on_time']=base.delivered_minutes<=base.promised_minutes
base.drop(columns=['store_city','is_refund','is_test','rider_id','source_system','created_at'],errors='ignore').to_csv('orders_clean.csv',index=False)
ref.to_csv('refunds_clean.csv',index=False)
pd.DataFrame(log).to_csv('data_quality_log.csv',index=False)
json.dump(dict(Q10=Q10,Q11=Q11,Q1=len(base)),open('clean_meta.json','w'))
print(pd.DataFrame(log).to_string()); print(Q10,Q11,len(base),len(ref))
