import pandas as pd, numpy as np, json, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import A4; from reportlab.lib import colors; from reportlab.lib.units import cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
A=json.load(open('answers.json')); E=json.load(open('experiment.json')); X=E['effects']; S=json.load(open('scenarios.json'))
dq=pd.read_csv('data_quality_log.csv'); wk=pd.read_csv('experiment_weekly.csv')
o=pd.read_csv('orders_clean.csv',parse_dates=['ts_ist']); s=o[o.post].copy()
rc=pd.read_csv('data/cost_rider_by_hour.csv').set_index('hour').rider_cost_per_order
s['cm']=0.22*(s.gmv-s.discount)+s.delivery_fee-s.hour.map(rc)-7
s['band']=pd.cut(s.hour,[-1,3,11,17,23],labels=['Night 00-04','Morning 06-12','Afternoon 12-18','Evening 18-24'])
st=pd.read_csv('data/stores.csv')
rows=[]
for (c,b),x in s.groupby(['city','band'],observed=True):
    sc=2300*4*56 if b=='Night 00-04' else 0
    rows.append(dict(city=c,band=b,orders=len(x),cm=(x.cm.sum()-sc)/len(x)))
hb=pd.DataFrame(rows); hb.to_csv('margin_by_city_band.csv',index=False)
piv=hb.pivot(index='city',columns='band',values='cm').round(1)
# charts
fig,ax=plt.subplots(1,2,figsize=(10,3.4))
b=A['Q6_build']; labels=['Net revenue','Rider','Packaging','Night store','Margin']
for i,(k,col) in enumerate([('night','#c0392b'),('day','#2e7d32')]):
    v=[b[k]['net_rev'],-b[k]['rider'],-7,-b[k]['store'],A['Q6'][k]]
    ax[0].bar(np.arange(5)+i*0.38,v,0.38,label=k,color=col)
ax[0].set_xticks(np.arange(5)+0.19); ax[0].set_xticklabels(labels,fontsize=8); ax[0].axhline(0,color='k',lw=.6); ax[0].legend(); ax[0].set_title('Per-order margin build-up (Rs)',fontsize=9)
q7=A['Q7']; ax[1].bar(list(q7),list(q7.values()),color=['#c0392b' if v<0 else '#2e7d32' for v in q7.values()]); ax[1].set_title('Night margin per order by city (Rs)',fontsize=9)
for i,(k,v) in enumerate(q7.items()): ax[1].text(i,v,f'{v:.1f}',ha='center',va='top' if v<0 else 'bottom',fontsize=8)
plt.tight_layout(); plt.savefig('fig1.png',dpi=160); plt.close()
fig,ax=plt.subplots(1,2,figsize=(10,3.4))
ax[0].plot(wk.week,wk.lift_pct,marker='o'); ax[0].fill_between(wk.week,wk.lo,wk.hi,alpha=.2); ax[0].axhline(0,color='k',lw=.6)
ax[0].set_title('Free-delivery lift in night orders/user, by week (95% CI)',fontsize=9); ax[0].set_xlabel('week (9 = launch)')
g=pd.read_csv('/dev/stdin') if False else None
sd=s[s.is_night].groupby('store_id').size()/56; ci=s[s.is_night].groupby('store_id').cm.sum()
ax[1].scatter(sd.values,(ci-2300*56).values/s[s.is_night].groupby('store_id').size().values,c='#c0392b'); ax[1].axhline(0,color='k',lw=.6); ax[1].axvline(47.2,ls='--',color='gray')
ax[1].set_title('Store: orders per night vs margin/order (break-even ~47.2)',fontsize=9); ax[1].set_xlabel('night orders per store-night')
plt.tight_layout(); plt.savefig('fig2.png',dpi=160); plt.close()

ss=getSampleStyleSheet(); N=ParagraphStyle('n',parent=ss['Normal'],fontSize=9,leading=12); H=ParagraphStyle('h',parent=ss['Heading2'],fontSize=12,spaceBefore=8,spaceAfter=4)
T=ParagraphStyle('t',parent=ss['Title'],fontSize=17)
def P(t,st=N): return Paragraph(t,st)
def tbl(data,widths=None,fs=8):
    data=[[Paragraph(str(c),ParagraphStyle('c',parent=N,fontSize=fs,leading=fs+2)) for c in r] for r in data]
    t=Table(data,colWidths=widths,repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eaf6')),('GRID',(0,0),(-1,-1),.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP')])); return t
f=lambda x:f'{x:,.2f}'
q2=', '.join(f'{i+1}. {k} Rs {v/1e6:.2f}M' for i,(k,v) in enumerate(A['Q2'].items()))
ans=[['#','Question','Answer','Query'],
['1','Delivered orders after cleaning (16 wks)',f"{A['Q1']:,}",'sql/01_answers.sql Q1'],
['2','Net GMV by city since launch (ranked)',q2,'Q2'],
['3','Night share of orders since launch',f"{A['Q3']}% ({A['night_orders']:,} of {A['night_orders']+A['day_orders']:,})",'Q3'],
['4','AOV night / day',f"Night Rs {A['Q4']['night']} / Day Rs {A['Q4']['day']}",'Q4'],
['5','On-time % night / day',f"Night {A['Q5']['night']}% / Day {A['Q5']['day']}%",'Q5'],
['6','Contribution margin per order night / day',f"Night Rs {A['Q6']['night']} / Day Rs {A['Q6']['day']}",'Q6'],
['7','City with most negative night margin / order',f"{A['Q7_worst']} (Rs {A['Q7'][A['Q7_worst']]}); Gurugram {A['Q7']['Gurugram']}, Mumbai {A['Q7']['Mumbai']}, Bengaluru {A['Q7']['Bengaluru']}",'Q7'],
['8','Night repeat rate (2+ of customers with 1+)',f"{A['Q8']}% ({A['Q8_n'][1]:,} of {A['Q8_n'][0]:,})",'Q8'],
['9','Refund rate night / day',f"Night {A['Q9']['night']}% / Day {A['Q9']['day']}%",'Q9'],
['10','Duplicate order rows removed',f"{A['Q10']:,}",'Q10'],
['11','Raw rows stamped in UTC',f"{A['Q11']:,}",'Q11'],
['12','Night orders per assigned user, free vs control',f"Free {X['night_orders']['treat']:.4f} / Control {X['night_orders']['control']:.4f}; lift {X['night_orders']['lift_pct']:.1f}% (95% CI {X['night_orders']['lift_ci_boot'][0]:.1f} to {X['night_orders']['lift_ci_boot'][1]:.1f}%)",'Q12']]
story=[P('Zippto Night Owl: are late-night orders making or losing money?',T),
P('<b>Answer in one line:</b> as run today, night delivery loses money (Rs %s per order, about Rs %.1f lakh over 8 weeks) while day orders earn Rs %s. The loss is a fixed store-cost problem, not a bad-order problem: before store cost a night order earns about Rs %.0f. Bengaluru is almost break-even, Gurugram and Hyderabad lose about Rs 50 per order, and the free-delivery test adds orders that fade to zero while costing Rs 25 per order.'%(A['Q6']['night'],abs(A['Q6']['night'])*A['night_orders']/1e5,A['Q6']['day'],A['Q6_build']['night']['net_rev']-58-7)),
P('Definitions: night = 00:00-03:59 IST; since launch = on/after 28 Sep 2026 IST (56 nights: 28 Sep to 22 Nov); cleaned delivered orders only. Margin = 22% x (GMV - discount) + delivery fee - rider cost (by IST hour) - Rs 7 packaging - night store cost (Rs 2,300 x 16 night-enabled stores x 56 nights = Rs 20.6 lakh, including store-nights with no orders, spread over all night orders). Refunds are not deducted from margin (cost sheet defines net revenue without them); deducting 22% of refunded GMV would make night Rs -24.4.',N),
P('1. Data quality (M1)',H),
tbl([['Issue','Rows affected','Before','After','Fix']]+[[r.issue,f'{r.rows_affected:,}',f'{r.rows_before:,}',f'{r.rows_after:,}',r.fix] for r in dq.itertuples()],[4.6*cm,1.7*cm,1.6*cm,1.6*cm,7.5*cm],7),
P('Key traps: (a) 102,224 legacy_pos rows are UTC; 17,710 of them change between night and day once converted, so skipping this would badly misstate the night share. (b) Duplicates are not all exact copies: only 1,133 are identical rows, 1,547 order_ids were sent by both app and legacy_pos with different time zone and city spelling, so de-duplicating on order_id (not on full row) is required. (c) Refund rows are stamped exactly 6 hours after the order, so a 23:30 order is refunded at 05:30 and must be classified from the original order. (d) Test orders (C_TEST_QA, GMV Rs 1) are 917 raw rows, 900 after de-duplication.',N),
P('2. The 12 questions (M3)',H), tbl(ans,[0.7*cm,4.6*cm,8.2*cm,3.5*cm],7.5),
P('All queries are in sql/01_answers.sql (DuckDB on the raw CSVs, via sql/00_clean.sql) and were verified to give identical results to the pandas pipeline (clean.py, answers.py).',N),
PageBreak(),P('3. Unit economics (M2)',H),
tbl([['Rs per order','Night','Day'],['Net revenue',f"{A['Q6_build']['night']['net_rev']}",f"{A['Q6_build']['day']['net_rev']}"],['Rider cost',f"-{A['Q6_build']['night']['rider']}",f"-{A['Q6_build']['day']['rider']}"],['Packaging','-7.00','-7.00'],['Night store cost (Rs 20.6 lakh / %s night orders)'%f"{A['night_orders']:,}",f"-{A['Q6_build']['night']['store']}",'0'],['<b>Contribution margin</b>',f"<b>{A['Q6']['night']}</b>",f"<b>{A['Q6']['day']}</b>"]],[7*cm,3*cm,3*cm]),Spacer(1,6),
Image('fig1.png',17*cm,5.8*cm),
P('Margin per order by city and hour band (Rs, since launch; night includes its city store cost):',N),
tbl([['City']+list(piv.columns)]+[[c]+[f'{v:.1f}' for v in piv.loc[c]] for c in piv.index],[3*cm,3*cm,3*cm,3*cm,3*cm]),
P('<b>Are night orders margin-positive? No, not after store cost.</b> Night orders have lower net revenue (Rs 114 vs 139: smaller baskets at Rs 475 vs 575, and a lower fee as half the users get free delivery) and a Rs 58 rider rate vs Rs 34, but before store cost they still earn Rs 48.7. The Rs 70 per order store cost is what turns them negative. Break-even is about 47 night orders per store-night at the current blended fee (free delivery for half the users) and about 37 at a full Rs 25 fee; stores average 33 (Bengaluru 44-46, Mumbai 39-41, Gurugram and Hyderabad 22-24). No single store clears break-even by more than Rs 637 over 8 weeks (SBEN01).',N),
P('Night orders are not low quality: on-time is 80.3% vs 66.6% for day, repeat rate is 85.7%, refund rate is higher at 2.72% vs 1.81%.',N),
P('4. Experiment readout (M4, Q12)',H),
P(f"<b>Randomisation:</b> 21,098 free-delivery and 20,902 control users, all assigned 28 Sep, no repeated customers. Sample ratio test p = {E['srm_p']:.2f} (OK). City mix p = {E['city_chi2_p']:.2f} (OK). Pre-launch day orders per user 3.41 vs 3.41, p = {E['pre_orders_p']:.2f} (OK). Tenure differs by 3 days of about 255 (p = {E['tenure_p']:.3f}); statistically detectable but practically negligible and unrelated to outcomes, so I did not adjust.",N),
tbl([['Metric (since launch, per assigned user)','Free delivery','Control','Difference (95% CI)','p'],
['Night orders per user (Q12)',f"{X['night_orders']['treat']:.4f}",f"{X['night_orders']['control']:.4f}",f"+{X['night_orders']['diff']:.3f} ({X['night_orders']['lo']:.3f} to {X['night_orders']['hi']:.3f}); lift {X['night_orders']['lift_pct']:.1f}%, bootstrap CI {X['night_orders']['lift_ci_boot'][0]:.1f} to {X['night_orders']['lift_ci_boot'][1]:.1f}%",'<0.001'],
['Conversion (any night order)',f"{100*X['converted']['treat']:.2f}%",f"{100*X['converted']['control']:.2f}%",f"+{100*X['converted']['diff']:.2f} pts ({100*X['converted']['lo']:.2f} to {100*X['converted']['hi']:.2f})",f"{X['converted']['p']:.2f}"],
['Night AOV (per order)',f"Rs {X['night_order_gmv']['treat']:.0f}",f"Rs {X['night_order_gmv']['control']:.0f}",f"+{X['night_order_gmv']['diff']:.1f} ({X['night_order_gmv']['lo']:.1f} to {X['night_order_gmv']['hi']:.1f})",f"{X['night_order_gmv']['p']:.2f}"],
['Night margin per order, before store cost',f"Rs {X['night_order_cm']['treat']:.1f}",f"Rs {X['night_order_cm']['control']:.1f}",f"{X['night_order_cm']['diff']:.1f} ({X['night_order_cm']['lo']:.1f} to {X['night_order_cm']['hi']:.1f})",'<0.001'],
['Night margin per user, before store cost',f"Rs {X['night_cm_per_user_pre_store']['treat']:.1f}",f"Rs {X['night_cm_per_user_pre_store']['control']:.1f}",f"{X['night_cm_per_user_diff']['diff']:.1f} ({X['night_cm_per_user_diff']['lo']:.1f} to {X['night_cm_per_user_diff']['hi']:.1f})",'<0.001'],
['Day orders per user',f"{X['day_orders']['treat']:.3f}",f"{X['day_orders']['control']:.3f}",f"+{X['day_orders']['diff']:.3f} ({X['day_orders']['lo']:.3f} to {X['day_orders']['hi']:.3f})",f"{X['day_orders']['p']:.2f}"]],[4.6*cm,2.2*cm,2.2*cm,6.7*cm,1.3*cm],7.5),
Spacer(1,4),Image('fig2.png',17*cm,5.8*cm),
P(f"<b>Reading:</b> free delivery raises night frequency by about 15% (statistically solid), but almost all of it is existing night users ordering more, not new users (conversion +0.35 pts, CI includes zero), with no effect on basket size or daytime orders. It costs the Rs 25 fee on every night order, so margin per user falls by about Rs 12.5 (CI -14.2 to -10.8) before any store cost. <b>Novelty effect:</b> the lift falls from +36.6% in week 9 to +7.5% in week 15 and 0.0% in week 16 (trend {E['novelty_slope_pct_per_week']:.1f} pts per week, p = {E['novelty_slope_p']:.3f}); the 15% average overstates the long-run effect, which may be near zero.",N),
P('<b>Could this be wrong?</b> Yes: (1) one 8-week window, so I cannot tell whether the week-16 zero is permanent or noise (week 16 CI is -7.5% to +7.4%); (2) users are randomised but stores are shared, so there is no interference in cost, yet extra free-delivery orders may have crowded out nothing; (3) the tenure imbalance noted above; (4) many tests were run on one dataset, so the secondary p-values are indicative; (5) Q12 divides by all assigned users as required, which includes users that never ordered at night.',N),
P('<b>Scenarios (night contribution after store cost, 8 weeks):</b> as is Rs %s; if free delivery had not been run Rs %s (+Rs %s); Bengaluru + Mumbai only without free delivery Rs +%s.'%(f"{S['Bengaluru+Mumbai+Gurugram+Hyderabad']['actual']:,.0f}",f"{S['Bengaluru+Mumbai+Gurugram+Hyderabad']['no_free_delivery']:,.0f}",f"{S['Bengaluru+Mumbai+Gurugram+Hyderabad']['no_free_delivery']-S['Bengaluru+Mumbai+Gurugram+Hyderabad']['actual']:,.0f}",f"{S['Bengaluru+Mumbai']['no_free_delivery']:,.0f}"),N),
P('5. Dashboard (M5)',H),P('Streamlit app (app.py) with filters for city, hour band, week and experiment group, KPI tiles (orders, GMV, AOV, margin per order, repeat rate, on-time %), weekly and hourly charts, a city to store drill-down, and a night vs day table with the experiment lift chart. Its numbers match the answer table (for example Night only + since launch shows 29,343 orders, margin Rs -21.5, on-time 80.3%). Link: <b>https://zippto-night-owl-analytics-enyy23y9zreemdyu275mas.streamlit.app/</b>.',N),
PageBreak(),
P('CFO MEMO',T),
P('<b>To:</b> CFO &nbsp; <b>Re:</b> Zippto Night Owl: keep, fix or cut? &nbsp; <b>Data:</b> orders 28 Sep to 22 Nov 2026, cleaned delivered orders',N),
P('<b>Decision.</b> Do not cut nights everywhere, and do not keep them as is. (1) End the free-delivery offer now. (2) Pause night delivery in Gurugram and Hyderabad (8 stores). (3) Keep Bengaluru and Mumbai nights for one more 4-week cycle at the full Rs 25 fee with a clear gate: about 37 night orders per store-night, which is break-even at that fee (without the free-delivery lift Bengaluru would run about 43, Mumbai about 37), or close the weakest stores.',N),
P('<b>Evidence.</b>',N),
P(f"1. <b>Nights lose money after the fixed store cost.</b> Night margin is Rs {A['Q6']['night']} per order (about Rs 6.3 lakh lost over 8 weeks on 29,343 orders) vs Rs +{A['Q6']['day']} on day orders. Before store cost a night order earns Rs 48.7; the Rs 20.6 lakh of store cost (Rs 70 per order) causes the loss. Break-even is about 37 orders per store-night at a Rs 25 fee (47 at the current blended fee) against 33 today. The CFO is right on today's numbers, but the problem is utilisation, not bad orders.",N),
P(f"2. <b>The loss is concentrated.</b> Gurugram (Rs {A['Q7']['Gurugram']}) and Hyderabad (Rs {A['Q7']['Hyderabad']}) run 22-24 orders per store-night and account for Rs 5.3 lakh of the Rs 6.3 lakh loss. Bengaluru (Rs {A['Q7']['Bengaluru']}) is almost break-even. Night users are valuable: 85.7% of night customers order at night again, on-time is 80.3% vs 66.6% for day.",N),
P(f"3. <b>Free delivery buys a fading lift at a real price.</b> Night orders per user +{X['night_orders']['lift_pct']:.0f}% on average, but +37% in week 9 down to 0% in week 16, with no extra day orders and no new night buyers (conversion +0.35 pts, not significant). Each order gives up Rs 25; margin per user falls Rs 12.5 (CI 10.8 to 14.2). Without it the 8-week night loss would have been Rs 3.7 lakh instead of Rs 6.3 lakh.",N),
P('<b>Growth\'s habit claim</b> is partly true (repeat is high) but the habit is not created by the free fee; the free-fee lift disappeared.',N),
P('<b>Risks.</b> (a) Only 8 weeks and one launch cycle; Bengaluru and Mumbai may still grow. (b) Pausing 2 cities removes about Rs 5.3 lakh of loss but may hurt the brand there; the data show no daytime spill-over (day orders +0.9%, not significant), so the day risk looks small. (c) Store cost is a flat Rs 2,300 and rider rates are assumed from the sheet; if store cost can be cut (shorter hours, fewer stores), break-even moves. (d) Rider capacity and on-time at night could fall if volume is pushed up. (e) The week-16 zero effect is one week of data. Review after 4 weeks.',N),
PageBreak(),P('6. AI judgment (M7)',H),
P('<b>Where AI helped.</b> Claude was used as a pair programmer for: profiling the raw CSVs, writing the cleaning pipeline, writing the DuckDB queries and re-implementing every number in pandas to cross-check, drafting the experiment tests (z-test, Welch t-test, bootstrap), building the Streamlit app and drafting this report.',N),
P('<b>How I checked it.</b> Every answer is produced twice, in pandas (answers.py) and in independent SQL (sql/01_answers.sql), and they match exactly. The dashboard is tested against the same numbers (night only since launch gives 29,343 orders, margin Rs -21.5). Cleaning counts were checked by hand: 340,249 raw - 3,702 duplicates - 900 test - 10,005 refund rows - 8,661 cancelled = 316,981.',N),
P('<b>Where AI was wrong (examples caught while working).</b> (1) The first plan assumed a refund row has the same timestamp as its order and could be classified from its own time; checking showed refund rows are stamped exactly +6 hours later, which would move late-evening refunds to the night band. (2) The first DuckDB script let DuckDB auto-detect created_at as a timestamp, which silently mis-parsed the mixed UTC/IST text and failed; the column had to be forced to text. (3) The first plan treated duplicates as exact copies; only 1,133 of 3,702 are exact, the rest differ in city spelling and time zone, so row-level de-duplication would have missed 2,569 of them. <b>What I personally ran and verified:</b> I reproduced the full pipeline locally on macOS (clean.py, answers.py, experiment.py, DuckDB SQL queries, and build_report.py), resolved a Python 3.9 compatibility failure in reportlab 5.1.0 by pinning reportlab&lt;5, confirmed identical outputs across pandas and sql/01_answers.sql (316,981 delivered orders, night margin Rs -21.52, refund-adjusted sensitivity Rs -24.36, week-16 lift -0.03%), and verified the dashboard filters live in Streamlit.',N),
P('7. Bonus and limits',H),
P('<b>Bonus 1, do night users order more in the day?</b> No evidence. Causal check using the experiment: free-delivery users placed +0.033 day orders per user (CI -0.026 to +0.091, p = 0.28). Comparing night buyers with non-night buyers (before vs after launch) is selection-biased and shows -0.015 vs +0.038 day orders (p = 0.09), so I do not use it. <b>Bonus 2, 4-week night demand forecast (weeks 17-20):</b> weekly night orders fell from 3,946 (wk 9) to about 3,540-3,640 and have been flat since week 13, so the forecast is about 3,570 per week (about 14,300 over 4 weeks) if free delivery continues, or about 3,440 per week (about 13,800) if everyone is on the Rs 25 fee. A straight-line trend (13,433) is shown only as a low case, because the decline came from the fading novelty lift, which has already reached zero. Not done: ask-the-data chat. Assumptions to state in the walkthrough: store cost is spread over all night orders in each scope (all night orders are at night-enabled stores, checked); refunds are not deducted from margin; hour 4 and 5 have no orders since launch.',N)]
SimpleDocTemplate('Zippto_Night_Owl_Report.pdf',pagesize=A4,leftMargin=1.6*cm,rightMargin=1.6*cm,topMargin=1.4*cm,bottomMargin=1.4*cm).build(story)
print(hb.round(1).to_string()); print(piv)
