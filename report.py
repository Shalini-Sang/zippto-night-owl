import pandas as pd
from reportlab.platypus import *
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
S=getSampleStyleSheet(); P=lambda t,s='BodyText':Paragraph(t,S[s]); H=lambda t:P(t,'Heading2')
def T(rows,cw=None):
    t=Table([[x if isinstance(x,Paragraph) else str(x) for x in r] for r in rows],hAlign='LEFT',colWidths=cw); t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('FONTSIZE',(0,0),(-1,-1),8),('BACKGROUND',(0,0),(-1,0),colors.lightgrey)])); return t
B=lambda l:[P('• '+x) for x in l]
s=[P('CFO memo: night delivery (00:00-04:00)','Title'),
P('<b>Decision:</b> end free night delivery now. Close nights in Gurugram and Hyderabad. Keep Bengaluru and Mumbai on a 4-week trial at the Rs 25 fee, and close them too if contribution per night order is below zero.'),
H('Evidence (28 Sep to 22 Nov)')]+B([
'<b>Nights lose money.</b> Contribution is Rs -21.52 per night order against Rs +97.17 by day, about Rs 6.3 lakh lost in 8 weeks. Gurugram (-50.65) and Hyderabad (-52.14) are far worse than Mumbai (-9.41) and Bengaluru (-1.77).',
'<b>Free delivery does not pay.</b> Night orders per user rose 14.85%, but the share of users ordering at night did not measurably move, and contribution per night order before store cost fell from Rs 62 to Rs 37. The lift faded from 37% in week 9 to 0% in week 16.',
'<b>No sign of a wider habit from free delivery.</b> Day orders per user differ by 0.95% (p = 0.28). Total contribution per user was Rs 7.47 lower with free delivery (95% CI Rs 1.16 to 13.77), before store cost.'])+[
H('Why keep two cities')]+B(['If all users behaved like the control group, estimated contribution per night order is about Rs +7 in Bengaluru and about Rs 0 in Mumbai, but about Rs -44 or worse in Gurugram and Hyderabad. This is a projection, not a measurement.'])+[
H('Risks')]+B([
'The two-city case is thin. Deducting refunds in full lowers night margin by about Rs 13 per order, which would turn both negative.',
'Night customers who lose the service may order less overall. The experiment compared two delivery fees, not open against closed, so it cannot measure this. 85.72% of night customers ordered at night at least twice.',
'Habit may take longer than 8 weeks to show. Watch day orders from affected customers after any closure.',
'Costs are flat assumptions from the cost sheet. Running fewer night stores per city could change the answer and is worth testing, with on-time delivery monitored.'])+[PageBreak(),
P('Full report','Title'),H('1. Data quality'),
T([['Issue','Rows affected','Fix'],['Duplicate order_id (1,133 exact copies; rest differ by source)','3,702','Keep one row per order_id'],['UTC timestamps (legacy_pos)','102,224 raw','Add 5:30'],['Non-standard city spellings','102,359 raw','Map to 4 names'],['Test orders','900 after dedup (917 raw)','Removed'],['Refunds as negative rows','10,005','Netted against original order'],['Cancelled orders','8,661','Excluded']]),
P('Counts: 340,249 raw rows, 336,547 after deduplication, 316,981 clean delivered orders. app timestamps are assumed to be IST.'),
H('2. Unit economics'),P('Net revenue = 22% x (GMV - discount) + delivery fee. Contribution = net revenue - rider cost for the hour - Rs 7 packaging - night store cost. Store cost is Rs 2,300 x 16 night stores x 56 nights = Rs 20.6 lakh, including empty nights. Night orders earn Rs 48.71 before store cost and carry Rs 70.23 of it. Day orders are margin-positive; night orders are not.')]
m=pd.read_csv('margin_by_band_city.csv')
p=m.pivot(index='band',columns='city',values='cm').round(2)
s+=[T([['Contribution per order (Rs)']+list(p.columns)]+[[i]+list(r) for i,r in zip(p.index,p.values)]),H('3. The 12 answers')]
ans=['316,981','Bengaluru 32,123,771.74; Mumbai 29,164,027.49; Gurugram 17,017,372.66; Hyderabad 16,815,852.52 (Rs)','16.89%','Night Rs 475.08; day Rs 575.30','Night 80.31%; day 66.58%','Night Rs -21.52; day Rs 97.17','Hyderabad (Rs -52.14)','85.72%','Night 2.719%; day 1.810%','3,702','102,224','Free 0.7467; control 0.6501; lift 14.85%']
s+=[T([['Q','Answer (queries in appendix)']]+[[i+1,P(a)] for i,a in enumerate(ans)],[25,420])]
r=pd.read_csv('experiment_results.csv')
s+=[H('4. Experiment readout'),P('Assigned: 21,098 free delivery, 20,902 control. Sample ratio (p = 0.34), city mix (p = 0.49), pre-launch orders (p = 0.83) and pre-launch GMV (p = 0.53) are balanced. Signup tenure differs by 3 days (p = 0.009), about 1% of the mean and unlikely to matter. Welch t-tests, one row per assigned user, 95% normal intervals. Night AOV uses night customers only, so it is conditional on ordering. night_cm and total_cm exclude fixed store cost.'),
T([['Metric','Free','Control','Diff','CI low','CI high','p']]+[[x.metric]+[f'{v:.4g}' for v in (x.free,x.control,x['diff'] if False else x.free-x.control,x.ci_low,x.ci_high,x.p)] for _,x in r.iterrows()])]
w=pd.read_csv('experiment_weekly.csv')
s+=[P('<b>Novelty:</b> yes. Weekly lift falls with a slope of -4.3 points per week (p = 0.002), so the 8-week average of 14.85% overstates the lasting effect.'),T([['Week']+list(w.week),['Lift %']+list(w.lift_pct.round(1))]),
P('<b>Could this be wrong?</b> Week-level estimates are noisier than the total, there is only 8 weeks of data, and users may see each other’s offers. The NIGHT15 promo appears at a similar rate in both arms (about 18%).'),
H('5. AI judgment')]+[P(x.replace('# AI judgment\n','').replace('**','').replace('`','')) for x in open('AI_USAGE.md').read().split('\n\n')]
s+=[PageBreak(),H('Appendix: cleaning and question queries'),Preformatted(open('sql/01_clean.sql').read()+open('sql/02_questions.sql').read(),S['Code'],maxLineLength=85,newLineChars='')]
SimpleDocTemplate('report.pdf',topMargin=40,bottomMargin=40,leftMargin=50,rightMargin=50).build(s)
