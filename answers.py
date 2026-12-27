import pandas as pd, numpy as np, json
D='data/'
o=pd.read_csv('orders_clean.csv',parse_dates=['ts_ist','date']); r=pd.read_csv('refunds_clean.csv',parse_dates=['ts_ist'])
meta=json.load(open('clean_meta.json')); cs=json.load(open(D+'cost_sheet.json'))
rc=pd.read_csv(D+'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
st=pd.read_csv(D+'stores.csv')
s=o[o.post].copy()                                  # since launch
r=r.merge(o[['order_id','is_night','post','hour']],on='order_id'); rs=r[r.post]
A={}
A['Q1']=meta['Q1']; A['Q10']=meta['Q10']; A['Q11']=meta['Q11']
# Q2
g=s.groupby('city').gmv.sum(); rf=rs.groupby('city').refund_amt.sum()
q2=(g-rf).sort_values(ascending=False).round(2); A['Q2']=q2.to_dict()
# Q3
A['Q3']=round(100*s.is_night.mean(),2); A['night_orders']=int(s.is_night.sum()); A['day_orders']=int((~s.is_night).sum())
# Q4
A['Q4']=s.groupby('is_night').gmv.mean().round(2).rename({True:'night',False:'day'}).to_dict()
# Q5
A['Q5']=(100*s.groupby('is_night').on_time.mean()).round(2).rename({True:'night',False:'day'}).to_dict()
# Q6 margin
s['net_rev']=cs['gross_margin_on_goods']*(s.gmv-s.discount)+s.delivery_fee
s['rider']=s.hour.map(rc); s['pack']=cs['packaging_cost_per_order']
nights=(pd.Timestamp('2026-11-22')-pd.Timestamp('2026-09-28')).days+1
ne=st[st.night_enabled]
store_cost_total=cs['night_store_cost_per_store_per_night_inr']*len(ne)*nights
A['nights']=nights; A['night_stores']=len(ne); A['night_store_cost_total']=store_cost_total
def margin(df,store_cost):
    return (df.net_rev.sum()-df.rider.sum()-df.pack.sum()-store_cost)/len(df)
nn=s[s.is_night]; dd=s[~s.is_night]
A['Q6']={'night':round(margin(nn,store_cost_total),2),'day':round(margin(dd,0),2)}
A['Q6_build']={k:dict(net_rev=round(x.net_rev.mean(),2),rider=round(x.rider.mean(),2),pack=7.0,
     store=round(sc/len(x),2)) for k,x,sc in [('night',nn,store_cost_total),('day',dd,0)]}
# Q7 city
cm={}
for c,x in nn.groupby('city'):
    sc=cs['night_store_cost_per_store_per_night_inr']*len(ne[ne.city==c])*nights
    cm[c]=round(margin(x,sc),2)
A['Q7']=cm; A['Q7_worst']=min(cm,key=cm.get)
# Q8
k=nn.groupby('customer_id').size(); A['Q8']=round(100*(k>=2).mean(),2); A['Q8_n']=[int(len(k)),int((k>=2).sum())]
# Q9
gm=s.groupby('is_night').gmv.sum(); rr=rs.groupby('is_night').refund_amt.sum()
A['Q9']=(100*rr/gm).round(2).rename({True:'night',False:'day'}).to_dict()
json.dump(A,open('answers.json','w'),indent=1,default=float)
print(json.dumps(A,indent=1,default=float))
# sensitivity: night orders at non-night stores
nn2=nn.merge(st[['store_id','night_enabled']],on='store_id')
print('night orders at non-enabled stores',(~nn2.night_enabled).sum(), 'of',len(nn2))
print('margin if only night-enabled stores orders', round(margin(nn2[nn2.night_enabled],store_cost_total),2))
print('Q6 net of refunds sens: night', round((nn.net_rev.sum()-rs[rs.is_night].refund_amt.sum()*0.22-nn.rider.sum()-nn.pack.sum()-store_cost_total)/len(nn),2))
# margin by hour & city
s['store_alloc']=0.0
hc=s.groupby(['city','hour']).apply(lambda x:pd.Series(dict(orders=len(x),net_rev=x.net_rev.mean(),rider=x.rider.mean(),cm_pre_store=(x.net_rev-x.rider-x.pack).mean())),include_groups=False).round(2)
print(hc.groupby('hour').mean().T.round(1).to_string())
