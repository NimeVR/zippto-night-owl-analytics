import pandas as pd, numpy as np, json
from scipy import stats
D='data/'
o=pd.read_csv('orders_clean.csv',parse_dates=['ts_ist','date']); ex=pd.read_csv(D+'experiment_assignment.csv'); cu=pd.read_csv(D+'customers.csv')
cs=json.load(open(D+'cost_sheet.json')); rc=pd.read_csv(D+'cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
ex=ex.merge(cu,on='customer_id'); ex['tenure']=(pd.Timestamp('2026-09-28')-pd.to_datetime(ex.signup_date)).dt.days
R={}
R['sizes']=ex.experiment_group.value_counts().to_dict()
R['assigned_unique']=int(ex.customer_id.nunique()); R['assigned_at']=ex.assigned_at.unique().tolist()
# SRM
n=ex.experiment_group.value_counts(); R['srm_p']=float(stats.chisquare(n.values).pvalue)
# balance
R['city_chi2_p']=float(stats.chi2_contingency(pd.crosstab(ex.city,ex.experiment_group))[1])
R['tenure_mean']=ex.groupby('experiment_group').tenure.mean().round(1).to_dict()
R['tenure_p']=float(stats.ttest_ind(*[g.tenure for _,g in ex.groupby('experiment_group')]).pvalue)
pre=o[~o.post&o.is_night.eq(False)].groupby('customer_id').size()   # pre-launch day orders as covariate
ex['pre_orders']=ex.customer_id.map(pre).fillna(0)
R['pre_orders_mean']=ex.groupby('experiment_group').pre_orders.mean().round(3).to_dict()
R['pre_orders_p']=float(stats.ttest_ind(*[g.pre_orders for _,g in ex.groupby('experiment_group')]).pvalue)
# outcomes since launch
s=o[o.post].copy()
s['net_rev']=cs['gross_margin_on_goods']*(s.gmv-s.discount)+s.delivery_fee
s['cm']=s.net_rev-s.hour.map(rc)-cs['packaging_cost_per_order']
s=s.merge(ex[['customer_id','experiment_group']],on='customer_id',how='inner')
nn=s[s.is_night]
cnt=nn.groupby('customer_id').size()
ex['night_orders']=ex.customer_id.map(cnt).fillna(0); ex['converted']=(ex.night_orders>0).astype(int)
ex['night_gmv']=ex.customer_id.map(nn.groupby('customer_id').gmv.sum()).fillna(0)
ex['night_cm']=ex.customer_id.map(nn.groupby('customer_id').cm.sum()).fillna(0)
ex['day_orders']=ex.customer_id.map(s[~s.is_night].groupby('customer_id').size()).fillna(0)
def ci_diff(a,b):  # a=treat, b=control; Welch
    d=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)); return d,d-1.96*se,d+1.96*se,float(stats.ttest_ind(a,b,equal_var=False).pvalue)
T=ex[ex.experiment_group=='free_delivery']; C=ex[ex.experiment_group=='control']
out={}
for m in ['night_orders','converted','day_orders','night_gmv']:
    d,lo,hi,p=ci_diff(T[m],C[m]); out[m]=dict(treat=T[m].mean(),control=C[m].mean(),diff=d,lo=lo,hi=hi,p=p,lift_pct=100*d/C[m].mean())
# lift CI via bootstrap on night orders per user
rng=np.random.default_rng(0); bt=[]; t=T.night_orders.values; c=C.night_orders.values
for _ in range(2000): bt.append(rng.choice(t,len(t)).mean()/rng.choice(c,len(c)).mean()-1)
out['night_orders']['lift_ci_boot']=[100*np.percentile(bt,2.5),100*np.percentile(bt,97.5)]
# conversion z-test
cnv=[T.converted.sum(),C.converted.sum()]; nobs=[len(T),len(C)]
p1,p2=cnv[0]/nobs[0],cnv[1]/nobs[1]; pp=sum(cnv)/sum(nobs); z=(p1-p2)/np.sqrt(pp*(1-pp)*(1/nobs[0]+1/nobs[1])); out['converted']['z_p']=float(2*(1-stats.norm.cdf(abs(z))))
# order-level AOV and margin (night orders)
nt=nn[nn.experiment_group=='free_delivery']; nc=nn[nn.experiment_group=='control']
for m in ['gmv','cm']:
    d,lo,hi,p=ci_diff(nt[m],nc[m]); out['night_order_'+m]=dict(treat=nt[m].mean(),control=nc[m].mean(),diff=d,lo=lo,hi=hi,p=p)
out['fee']={'treat':nt.delivery_fee.mean(),'control':nc.delivery_fee.mean()}
# store cost per assigned user: night margin after allocating store cost proportional (total cost fixed) 
nights=56; sc=2300*16*nights
out['night_orders_total']={'treat':int(len(nt)),'control':int(len(nc))}
out['night_cm_pre_store_total']={'treat':nt.cm.sum(),'control':nc.cm.sum()}
out['night_cm_per_user_pre_store']={'treat':T.night_cm.mean(),'control':C.night_cm.mean()}
d,lo,hi,p=ci_diff(T.night_cm,C.night_cm); out['night_cm_per_user_diff']=dict(diff=d,lo=lo,hi=hi,p=p)
R['effects']=out
# novelty: weekly night orders per user by group
nn=nn.copy(); nn['wk']=nn.week
n_g=ex.experiment_group.value_counts()
wk=nn.groupby(['wk','experiment_group']).size().unstack().div(n_g).dropna()
wk['lift_pct']=100*(wk.free_delivery/wk.control-1)
# CI per week
rows=[]
for w,g in nn.groupby('wk'):
    cn=g.groupby('customer_id').size().reindex(ex.customer_id).fillna(0).values
    gr=ex.experiment_group.values; a=cn[gr=='free_delivery']; b=cn[gr=='control']
    d=a.mean()-b.mean(); se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b))
    rows.append(dict(week=int(w),treat=a.mean(),control=b.mean(),lift_pct=100*d/b.mean(),lo=100*(d-1.96*se)/b.mean(),hi=100*(d+1.96*se)/b.mean(),p=float(stats.ttest_ind(a,b,equal_var=False).pvalue)))
wkdf=pd.DataFrame(rows); wkdf.to_csv('experiment_weekly.csv',index=False)
sl=stats.linregress(wkdf.week,wkdf.lift_pct); R['novelty_slope_pct_per_week']=sl.slope; R['novelty_slope_p']=sl.pvalue
R['first3_lift']=float(wkdf.lift_pct.head(3).mean()); R['last3_lift']=float(wkdf.lift_pct.tail(3).mean())
ex.to_csv('experiment_user_level.csv',index=False)
json.dump(R,open('experiment.json','w'),indent=1,default=float)
print(json.dumps(R,indent=1,default=float)); print(wkdf.round(3).to_string())
