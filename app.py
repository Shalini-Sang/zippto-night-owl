import pandas as pd, streamlit as st
st.set_page_config(page_title='Zippto Night Owl', layout='wide')
@st.cache_data
def load():
    o=pd.read_parquet('data/clean.parquet'); s=pd.read_parquet('data/store_nights.parquet')
    h=o.ts.dt.hour
    o['band']=pd.cut(h,[-1,3,11,16,21,23],labels=['00-04 Night','04-12','12-17','17-22','22-24']).astype(str)
    o['hour']=h; o['night']=h<4; o['var']=o.net_revenue-o.rider_cost-7
    s['week']=(pd.to_datetime(s.night_date)-pd.Timestamp('2026-08-03')).dt.days//7+1
    return o,s
o,s=load()
st.title('Zippto Night Owl')
cities=st.sidebar.multiselect('City',sorted(o.city.unique()),sorted(o.city.unique()))
bands=st.sidebar.multiselect('Hour band',sorted(o.band.unique()),sorted(o.band.unique()))
w=st.sidebar.slider('Week (night launch = week 9)',1,16,(9,16))
groups=st.sidebar.multiselect('Experiment group',['control','free_delivery'],['control','free_delivery'])
base=o[o.city.isin(cities)&o.week.between(*w)]
f=base[base.band.isin(bands)&base.experiment_group.isin(groups)]
sn=s[s.city.isin(cities)&s.week.between(*w)]
if f.empty: st.info('No orders for these filters.'); st.stop()

def kpis(by):
    """One row per value of `by`. Night store cost is shared by each row's share of night orders."""
    g=f.groupby(by)
    t=g.agg(orders=('gmv','size'),gmv=('gmv','sum'),refund=('refund','sum'),aov=('gmv','mean'),var=('var','sum'),on_time=('on_time','mean'),night=('night','sum'))
    allnight=base[base.night]
    if by in ('city','store_id','week'):   # each has its own store cost
        key=by
        cost=sn.groupby(key).cost.sum(); den=allnight.groupby(key).size()
        store=(t.night*(cost/den).reindex(t.index)).fillna(0)
        if len(groups)==2 and '00-04 Night' in bands: store=cost.reindex(t.index).fillna(0)
    else:
        store=t.night*(sn.cost.sum()/max(len(allnight),1))
    t['margin_per_order']=(t['var']-store)/t.orders
    c=f.groupby([by,'customer_id']).size()
    t['repeat_pct']=(c>=2).groupby(level=0).mean()*100
    t['on_time']*=100
    t['net_gmv']=t.gmv-t.refund
    return t[['orders','gmv','net_gmv','aov','margin_per_order','repeat_pct','on_time']]

f=f.assign(all=1); base=base.assign(all=1)
T=kpis('all').iloc[0]
cols=st.columns(6)
for c,(label,val) in zip(cols,[('Orders',f'{T.orders:,.0f}'),('GMV',f'₹{T.gmv/1e5:,.1f} L'),('AOV',f'₹{T.aov:,.0f}'),('Margin / order',f'₹{T.margin_per_order:,.2f}'),('Repeat rate',f'{T.repeat_pct:.1f}%'),('On-time',f'{T.on_time:.1f}%')]):
    c.metric(label,val)
tab1,tab2,tab3=st.tabs(['Drill-down','Weekly trend','Experiment'])
with tab1:
    by=st.selectbox('Break down by',['city','store_id','band','hour','week','experiment_group'])
    t=kpis(by); st.bar_chart(t.margin_per_order); st.dataframe(t.round(2),width='stretch')
    pick=st.selectbox('Drill into one value',list(t.index))
    d=f[f[by]==pick]
    st.write('Orders by hour'); st.bar_chart(d.groupby('hour').size())
    st.dataframe(d[['ts','city','store_id','customer_id','experiment_group','gmv','refund','on_time']].head(500),width='stretch')
with tab2:
    t=kpis('week')
    for m in ['orders','margin_per_order','on_time','aov']:
        st.write(m); st.line_chart(t[m])
with tab3:
    st.caption('All cities, weeks 9-16, per assigned user. Not affected by the filters.')
    st.dataframe(pd.read_csv('experiment_results.csv').round(4),width='stretch')
    e=pd.read_csv('experiment_weekly.csv').set_index('week')
    st.write('Night-order lift by week (%)'); st.line_chart(e.lift_pct)
st.caption('Margin = 22% × (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost (₹2,300 per store-night). Refunds are not deducted from margin. With a group or hour filter, store cost is shared by share of night orders.')
