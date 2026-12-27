import json, pandas as pd, numpy as np, streamlit as st, plotly.express as px
st.set_page_config(page_title="Zippto Night Owl", layout="wide")
COST=dict(gm=0.22,pack=7.0,store=2300.0)
RC=pd.read_csv('data/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
STORES=pd.read_csv('data/stores.csv')
LAUNCH_WEEK=9; NIGHTS_PER_WEEK=7

@st.cache_data
def load():
    o=pd.read_csv('data/orders_clean.csv.gz',parse_dates=['date'])
    o['band']=pd.cut(o.hour,[-1,3,11,17,23],labels=['Night 00-04','Morning 04-12','Afternoon 12-18','Evening 18-24'])
    o['net_rev']=COST['gm']*(o.gmv-o.discount)+o.delivery_fee
    o['cm_pre']=o.net_rev-o.hour.map(RC)-COST['pack']
    return o
o=load()

st.title("Zippto Night Owl: are late-night orders making or losing money?")
st.caption("Cleaned delivered orders (UTC→IST, deduped, test removed). Margin = 22%×(GMV−discount)+delivery fee − rider − ₹7 packaging − night store cost (₹2,300 per night-enabled store per night, incl. empty store-nights).")

c1,c2,c3,c4=st.columns(4)
scope=c1.radio("Period",["Since launch (28 Sep)","All 16 weeks"],horizontal=False)
cities=c2.multiselect("City",sorted(o.city.unique()),default=sorted(o.city.unique()))
bands=c3.multiselect("Hour band",list(o.band.cat.categories),default=list(o.band.cat.categories))
groups=c4.multiselect("Experiment group",['free_delivery','control'],default=['free_delivery','control'])
wk=st.slider("Week (1 = week of 3 Aug)",1,16,(LAUNCH_WEEK if scope.startswith('Since') else 1,16))

f=o[o.city.isin(cities)&o.band.isin(bands)&o.experiment_group.isin(groups)&o.week.between(*wk)]
if scope.startswith('Since'): f=f[f.post]

def store_cost(df_scope, night_orders_scope):
    """night store cost for the selection: stores x nights in selected post-launch weeks, scaled by the share of night orders kept by the filters"""
    if 'Night 00-04' not in bands: return 0.0
    lo=max(wk[0],LAUNCH_WEEK); hi=wk[1]
    if hi<lo: return 0.0
    nights=(hi-lo+1)*NIGHTS_PER_WEEK - (0 if hi<16 else 0)
    ns=STORES[(STORES.night_enabled)&STORES.city.isin(cities)].shape[0]
    full=o[o.post&o.city.isin(cities)&o.is_night&o.week.between(lo,hi)].shape[0]
    return COST['store']*ns*nights*(night_orders_scope/full if full else 0)

def metrics(df):
    n=len(df)
    if n==0: return dict(orders=0,gmv=0,aov=0,cm=np.nan,rep=np.nan,ot=np.nan,refund=np.nan)
    sc=store_cost(df,int(df.is_night.sum()))
    k=df.groupby('customer_id').size()
    return dict(orders=n,gmv=df.gmv.sum(),aov=df.gmv.mean(),cm=(df.cm_pre.sum()-sc)/n,
                rep=100*(k>=2).mean(),ot=100*df.on_time.mean(),refund=100*df.refund_amt.sum()/df.gmv.sum())
m=metrics(f)
k1,k2,k3,k4,k5,k6=st.columns(6)
k1.metric("Orders",f"{m['orders']:,}"); k2.metric("GMV",f"₹{m['gmv']/1e6:,.1f}M"); k3.metric("AOV",f"₹{m['aov']:,.0f}")
k4.metric("Margin / order",f"₹{m['cm']:,.1f}"); k5.metric("Repeat rate (2+ orders)",f"{m['rep']:.1f}%"); k6.metric("On-time %",f"{m['ot']:.1f}%")
st.caption("Repeat rate here = share of customers in the selection with ≥2 orders. For the question-8 night repeat rate, filter Period=Since launch and Hour band=Night only.")

tab1,tab2,tab3=st.tabs(["Trend & hour band","City → store drill-down","Night vs day side by side"])
with tab1:
    w=f.groupby('week').agg(orders=('gmv','size'),gmv=('gmv','sum')).reset_index()
    a,b=st.columns(2)
    a.plotly_chart(px.bar(w,x='week',y='orders',title='Orders by week'),width='stretch')
    h=f.groupby('hour').agg(orders=('gmv','size'),cm_pre_store=('cm_pre','mean')).reset_index()
    b.plotly_chart(px.bar(h,x='hour',y='cm_pre_store',title='Margin per order BEFORE night store cost, by hour (₹)'),width='stretch')
with tab2:
    city=st.selectbox("Drill into city",['All']+sorted(f.city.unique()))
    g=f if city=='All' else f[f.city==city]
    rows=[]
    for sid,x in g.groupby('store_id'):
        night=x[x.is_night]; sc=COST['store']*(1 if STORES.set_index('store_id').night_enabled[sid] else 0)*((max(wk[0],LAUNCH_WEEK)<=wk[1])*(wk[1]-max(wk[0],LAUNCH_WEEK)+1)*7 if 'Night 00-04' in bands else 0)
        rows.append(dict(store=sid,city=x.city.iloc[0],orders=len(x),night_orders=len(night),AOV=x.gmv.mean(),
                         margin_per_order=(x.cm_pre.sum()-sc)/len(x),on_time=100*x.on_time.mean()))
    t=pd.DataFrame(rows).sort_values('margin_per_order')
    st.dataframe(t.round(1),width='stretch',hide_index=True)
    if len(t): st.plotly_chart(px.bar(t,x='store',y='margin_per_order',color='city',title='Margin per order by store (₹, store cost included)'),width='stretch')
with tab3:
    base=o[o.city.isin(cities)&o.experiment_group.isin(groups)&o.week.between(*wk)]
    if scope.startswith('Since'): base=base[base.post]
    out=[]
    for name,d in [('Night',base[base.is_night]),('Day',base[~base.is_night])]:
        mm=metrics(d); out.append(dict(band=name,orders=mm['orders'],AOV=mm['aov'],margin_per_order=mm['cm'],on_time=mm['ot'],refund_rate=mm['refund'],repeat=mm['rep']))
    st.dataframe(pd.DataFrame(out).round(2),width='stretch',hide_index=True)
    if scope.startswith('Since'):
        ex=pd.read_csv('data/experiment_weekly.csv')
        st.subheader("Experiment: night orders per user, free delivery vs control (weekly lift, 95% CI)")
        st.plotly_chart(px.line(ex,x='week',y=['lift_pct','lo','hi'],title='Weekly lift of free delivery (%) – fades to ~0 by week 16'),width='stretch')
