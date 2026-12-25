from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm

Path("reports").mkdir(exist_ok=True)

report = """# TOMATO BOOST ADS — EXECUTIVE READOUT

## 1. Executive summary

Boost Ads generates measurable attributed revenue, but attributed ROAS must not be confused with incremental return. The analysis estimates attributed ROAS at 3.79x (₹29.44M attributed revenue / ₹7.77M ad spend). This does not establish that ads caused all attributed orders.

The staggered-rollout Difference-in-Differences estimate is positive at ₹28,823 per treated city-week (95% CI ₹1,463–₹56,184; regression p=0.039). However, the exact permutation test gives p=0.254 and the event-study pattern is not consistently significant. Evidence of incrementality is therefore suggestive, not conclusive.

National GMV increased 0.67% from dataset week 20 to 21. Kolkata experienced a sharp local decline of ₹396,176 (-20.91%), primarily associated with lower conversion.

## 2. Commercial performance

- Delivered GMV: ₹440.23M
- Delivered orders: 766,975
- Boost restaurants: 411
- Impressions: 35.09M; viewable impressions: 22.84M
- Clicks: 804,876; overall CTR: 2.29%; viewable CTR: 3.52%
- Click-to-order conversion: 6.44%
- Ad spend: ₹7.77M; average CPC: ₹9.66
- Attributed revenue: ₹29.44M; attributed ROAS: 3.79x
- Delivered order share: 94.46%; cancelled: 3.95%; payment failed: 1.59%
- Top 10% advertisers: 42 restaurants, accounting for ₹1.50M (19.26%) of ad spend.

Interpretation: attributed ROAS is useful for campaign reporting, but should not be used alone for budget expansion or claims of causal lift.

## 3. Incrementality: what can we claim?

The DiD model estimates +₹28.8K GMV per treated city-week. The pre-trend interaction is not statistically significant (p=0.464), and the event-study joint pre-trend test is also not significant (p=0.877). These results do not prove parallel trends.

The exact permutation test is not significant (p=0.254). Only nine cities are available, limiting statistical power and the reliability of conventional inference. The event study also does not show a sustained statistically significant post-rollout pattern.

Recommendation: treat the result as directional evidence, not a definitive causal estimate. Run a larger randomized holdout or longer city-level experiment before setting budgets using incremental ROAS.

## 4. Week-21 anomaly investigation

National dataset-week GMV rose from ₹17.249M to ₹17.364M (+₹114,736; +0.67%). The city-level issue is concentrated in Kolkata:

- Kolkata GMV: ₹1,895,020 to ₹1,498,844 (-₹396,176; -20.91%).
- Orders: 3,344 to 2,704 (-640; -19.1%).
- Sessions: 19,664 to 19,382 (-1.4%).
- Conversion: 17.01% to 13.95% (-3.06 percentage points).
- AOV: ₹566.69 to ₹554.31 (-2.18%).

Shapley decomposition for Kolkata attributes approximately -₹24.5K to traffic, -₹334.3K to conversion and -₹37.4K to AOV. The conversion component is the dominant contributor.

Restaurant-level analysis shows declines across multiple restaurants rather than one isolated restaurant. The largest individual restaurant GMV decline is ₹29,952 at Kol Pizza Kitchen 55. This is not sufficient to establish a specific operational cause. Platform, app-version, day, payment and restaurant availability diagnostics should be investigated next.

## 5. Business questions — key outputs

1. Delivered GMV ₹440.23M; 766,975 delivered orders.
2. 411 Boost restaurants.
3. 35.09M impressions; 804,876 clicks; CTR 2.29%; viewable CTR 3.52%.
4. Click-to-order conversion 6.44%.
5. Ad spend ₹7.77M; average CPC ₹9.66.
6. Attributed ROAS 3.79x.
7. Highest city CTR: Ahmedabad (3.33%); lowest: Delhi (1.82%).
8. Highest cuisine conversion: Pizza (7.30%).
9. Before/after comparison: orders 177,542 vs 165,368; AOV ₹583.56 vs ₹573.48.
10. Kolkata week-21 GMV ₹1.499M vs prior week ₹1.895M (-20.91%).
11. Delivered 94.46%; cancelled 3.95%; payment failed 1.59%.
12. Highest-spend restaurant: RCHE093 / Che Street Food Kitchen 93 (₹40,783.67).
13. Top 10% advertisers: 42; spend ₹1.497M (19.26% of total).
14. Dataset week 20 GMV ₹17.249M; week 21 ₹17.364M (+0.67%).
15. 39,927 distinct customers.

## 6. Recommended actions

- Do not market 3.79x attributed ROAS as incremental ROAS.
- Introduce randomized holdouts and report incremental revenue, incremental profit and confidence intervals.
- Protect restaurant economics: monitor organic-versus-paid cannibalization and expose incremental order lift to restaurants.
- Diagnose Kolkata conversion by platform, app version, payment method, day and restaurant availability before assigning a root cause.
- Add alerts for city-level conversion drops and restaurant-level order deterioration.
- Scale budgets only where incremental lift and contribution margin are demonstrated.
"""

memo = """# CFO MEMO — TOMATO BOOST ADS

**Subject: Boost Ads economics, incrementality and budget guardrails**

**Decision requested:** Continue controlled investment in Boost Ads, but do not scale budgets solely on attributed ROAS.

**What the data says**
- Attributed revenue: ₹29.44M against ₹7.77M ad spend; attributed ROAS = 3.79x.
- This is attribution, not proof of incremental revenue.
- DiD estimates +₹28.8K GMV per treated city-week, but exact permutation p=0.254 and event-study evidence is mixed. Causal lift is not yet conclusive.
- National week-21 GMV rose 0.67%; Kolkata fell ₹3.96L (-20.91%), primarily due to a 3.06 percentage-point conversion decline.

**Financial and operating guardrails**
1. Keep a randomized holdout for each major rollout and estimate incremental ROAS (iROAS), not just attributed ROAS.
2. Set spend caps by restaurant until incremental contribution margin is positive.
3. Report advertiser-level spend, incremental orders, organic displacement and net restaurant contribution.
4. Investigate Kolkata conversion by platform, app version, payment and availability; do not assume a cause before validation.
5. Review budget allocation weekly; move spend toward segments with demonstrated incremental profit.

**Bottom line:** Boost has promising attributed performance, but the current evidence does not validate the 3x claim as incremental return. Continue measured testing and tie expansion to verified incremental profit.

*Prepared from the supplied six-month analysis dataset. Estimates are observational and subject to the stated limitations.*
"""

Path("reports/Tomato_Ads_Executive_Readout.md").write_text(report, encoding="utf-8")
Path("reports/Tomato_Ads_CFO_Memo.md").write_text(memo, encoding="utf-8")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="SmallTitle", parent=styles["Title"], fontSize=17, leading=21, textColor=colors.HexColor("#18324b"), spaceAfter=8))
styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontSize=11, leading=14, textColor=colors.HexColor("#18324b"), spaceBefore=8, spaceAfter=4))
styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontSize=8.4, leading=11, spaceAfter=4))
styles.add(ParagraphStyle(name="Bulletx", parent=styles["BodyText"], fontSize=8.1, leading=10.3, leftIndent=10, firstLineIndent=-7, spaceAfter=2))

def add_md(story, content):
    for line in content.splitlines():
        s = line.strip()
        if not s:
            story.append(Spacer(1, 3))
        elif s.startswith("# "):
            story.append(Paragraph(s[2:], styles["SmallTitle"]))
        elif s.startswith("## "):
            story.append(Paragraph(s[3:], styles["H2x"]))
        elif s.startswith("- "):
            story.append(Paragraph("&#8226; " + s[2:], styles["Bulletx"]))
        elif s.startswith("**") and s.endswith("**"):
            story.append(Paragraph(s[2:-2], styles["H2x"]))
        else:
            s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            s = s.replace("₹", "Rs. ")
            story.append(Paragraph(s, styles["Bodyx"]))

doc = SimpleDocTemplate("reports/Tomato_Ads_Executive_Readout.pdf", pagesize=A4,
                        rightMargin=15*mm, leftMargin=15*mm, topMargin=13*mm, bottomMargin=13*mm)
story = []
add_md(story, report)
doc.build(story)

doc2 = SimpleDocTemplate("reports/Tomato_Ads_CFO_Memo.pdf", pagesize=A4,
                         rightMargin=18*mm, leftMargin=18*mm, topMargin=18*mm, bottomMargin=18*mm)
story2 = []
add_md(story2, memo)
doc2.build(story2)

print("CREATED:")
for p in Path("reports").glob("Tomato_Ads_*"):
    print(p, p.stat().st_size, "bytes")
