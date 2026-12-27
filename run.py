import duckdb, pandas as pd, numpy as np
from scipy import stats
db=duckdb.connect()
db.execute(open('sql/01_clean.sql').read())
md='# Answer table\n'
for block in open('sql/02_questions.sql').read().split('-- Q')[1:]:
    num,q=block.split('\n',1)
    res=db.sql(q.strip().rstrip(';')).df().to_string(index=False)
    md+=f'\n## Q{num}\n```\n{res}\n```\n```sql\n{q.strip()}\n```\n'
open('answers.md','w').write(md); print(md.split('```sql')[0]); 
for b in md.split('## ')[1:]: print(b.split('```sql')[0])

print(db.sql("""select (select count(*) from raw) raw,(select count(*) from dedup) dedup,
(select count(*) from raw where trim(city)<>city or city not in ('Mumbai','Bengaluru','Gurugram','Hyderabad')) bad_city,
(select count(*) from dedup where is_test) test,(select count(*) from dedup where status='REFUNDED' and not is_test) refunds,
(select count(*) from dedup where status='CANCELLED' and not is_test) cancelled,(select count(*) from orders) clean,
(select max(ts) from orders) mx,(select count(*) from store_nights) store_nights""").df().T)

o=db.sql('select * from orders').df()
o.drop(columns=['net_revenue']).assign(net_revenue=o.net_revenue.round(3))[['city','store_id','customer_id','ts','week','experiment_group','gmv','refund','on_time','net_revenue','rider_cost']].to_parquet('data/clean.parquet',compression='zstd')
db.sql('select store_id,city,night_date,cost from store_nights').df().to_parquet('data/store_nights.parquet')

# margin by band and city
o['band']=pd.cut(o.ts.dt.hour,[-1,3,11,16,21,23],labels=['00-04 Night','04-12','12-17','17-22','22-24']).astype(str)
p=o[o.since_launch].assign(var=lambda x:x.net_revenue-x.rider_cost-7)
sn=db.sql('select city,sum(cost) c from store_nights group by 1').df().set_index('city').c
t=p.groupby(['band','city']).agg(n=('var','size'),v=('var','sum'),rev=('net_revenue','mean'),rider=('rider_cost','mean'),aov=('gmv','mean')).reset_index()
t['store']=np.where(t.band=='00-04 Night',t.city.map(sn),0); t['cm']=(t.v-t.store)/t.n
t.to_csv('margin_by_band_city.csv',index=False); print(t.round(2).to_string())
n=p[p.night]; print('night var/order',n['var'].mean(),'rev',n.net_revenue.mean(),'store/order',sn.sum()/len(n),'total',n['var'].sum()-sn.sum(),
 'with refunds',(n['var'].sum()-sn.sum()-n.refund.sum())/len(n),'day w refunds',(p[~p.night]['var']-p[~p.night].refund).mean(), 'per store night', len(n)/(sn.sum()/2300))
w=n.groupby('week').agg(n=('var','size'),v=('var','sum')); w['cm']=(w.v-16*7*2300)/w.n; print(w)

# experiment, one row per assigned user
a=db.sql('select a.*,c.city,c.signup_date from assign a join customers c using(customer_id)').df().set_index('customer_id')
pre=o[~o.since_launch].groupby('customer_id'); post=o[o.since_launch].assign(var=o.net_revenue-o.rider_cost-7)
nn=post[post.night].groupby('customer_id'); al=post.groupby('customer_id')
for k,v in dict(pre_orders=pre.size(),pre_gmv=pre.gmv.sum(),night_orders=nn.size(),night_cm=nn['var'].sum(),total_cm=al['var'].sum(),total_orders=al.size(),day_orders=post[~post.night].groupby('customer_id').size(),night_aov=nn.gmv.mean()).items():
    a[k]=v
a=a.fillna({c:0 for c in ['pre_orders','pre_gmv','night_orders','night_cm','total_cm','total_orders','day_orders']})
a['conversion']=(a.night_orders>0).astype(float)
a['tenure']=(pd.Timestamp('2026-09-28')-pd.to_datetime(a.signup_date)).dt.days
f=a[a.experiment_group=='free_delivery']; c=a[a.experiment_group=='control']
print('SRM p',stats.chisquare([len(f),len(c)]).pvalue,'city p',stats.chi2_contingency(pd.crosstab(a.city,a.experiment_group))[1])
rows=[]
for m in ['pre_orders','pre_gmv','tenure','conversion','night_orders','night_aov','night_cm','day_orders','total_orders','total_cm']:
    x,y=f[m].dropna(),c[m].dropna(); d=x.mean()-y.mean(); se=np.sqrt(x.var()/len(x)+y.var()/len(y))
    rows.append((m,x.mean(),y.mean(),d,d-1.96*se,d+1.96*se,100*d/y.mean(),stats.ttest_ind(x,y,equal_var=False).pvalue))
r=pd.DataFrame(rows,columns='metric free control diff ci_low ci_high lift_pct p'.split());r.to_csv('experiment_results.csv',index=False);print(r.to_string())
for g,x in post[post.night].groupby('experiment_group'): print(g,'margin/night order excl store',x['var'].mean(),'fee',x.delivery_fee.mean(),'aov',x.gmv.mean())
size=a.experiment_group.value_counts()
wk=post[post.night].groupby(['week','experiment_group']).size().unstack()/size
wk['lift_pct']=100*(wk.free_delivery/wk.control-1);wk.to_csv('experiment_weekly.csv');print(wk)
print('slope',stats.linregress(wk.index,wk.lift_pct))
