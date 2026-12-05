"""Typeset the public study using the frozen results and the matching Excel receipt.

Requires ReportLab. Run from any directory after the native verification receipt exists.
No model is estimated or scored here.
"""
import csv
import hashlib
import json
import os
from pathlib import Path

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/technical-brochure.pdf"
DESIGN = json.loads((ROOT / "design/identity.json").read_text())
C = DESIGN["colors"]
W, H = A4
L, R = 52, W - 52
REPO = "https://github.com/digimeme/prudaris-research"
SITE = "https://www.prudaris.com/research"
COHORT = ("development", "validation", "test")
LABEL = {"logistic": "WoE logistic", "xgboost": "XGBoost", "observed": "Observed"}
FEATURE = {"payment_burden":"Payment burden","equity_buffer":"Equity buffer",
           "arrears_count":"Earlier missed payments","reserve_months":"Liquid reserves"}

def rows(name):
    with (ROOT / "outputs" / name).open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))

def load_sources():
    metrics = {(r["model"], r["cohort"]): r for r in rows("metrics.csv")}
    receipt = json.loads((ROOT / "excel/verification.json").read_text())
    digest = hashlib.sha256((ROOT / "excel/synthetic_verification.xlsx").read_bytes()).hexdigest()
    if digest != receipt["workbook_sha256"]:
        raise ValueError("The verification receipt must match the workbook.")
    return metrics, receipt

class Brochure:
    def __init__(self):
        for name, filename in (("Heading","SourceSerif4-Regular"),("Body","SourceSans3-Regular"),
                               ("Strong","SourceSans3-Semibold")):
            pdfmetrics.registerFont(TTFont(name, str(ROOT / "design/fonts" / (filename+".ttf"))))
        # Pin metadata and PDF identifiers to the date of the reviewed edition.
        os.environ["SOURCE_DATE_EPOCH"] = "1796428800"
        self.c = Canvas(str(OUT), pagesize=A4, invariant=1, pageCompression=1,
                        initialFontName="Body", lang="en-GB")
        self.c.setTitle("Mortgage risk across time")
        self.c.setAuthor("Prudaris Risk Advisory")
        self.c.setSubject("Synthetic mortgage study and formula-based Excel replication")
        self.c.setKeywords("credit risk, calibration, synthetic data, logistic regression, XGBoost, Excel")
        self.c.setCreator("Prudaris Research · public ReportLab brochure builder")

    def text(self,x,top,msg,size=11,font="Body",color="ink",align="left"):
        self.c.setFont(font,size)
        self.c.setFillColor(HexColor(C[color]))
        draw={"left":self.c.drawString,"right":self.c.drawRightString,"center":self.c.drawCentredString}
        draw[align](x,H-top,str(msg))

    def paragraph(self,x,top,value,width,size=11,leading=15,color="ink"):
        for line in simpleSplit(value,"Body",size,width):
            self.text(x,top,line,size,color=color)
            top+=leading
        return top

    def line(self,x1,y1,x2,y2,color="line",width=.7,dash=()):
        self.c.setStrokeColor(HexColor(C[color]))
        self.c.setLineWidth(width)
        self.c.setDash(dash)
        self.c.line(x1,H-y1,x2,H-y2)
        self.c.setDash()

    def page(self,n,title,kicker):
        if n>1:
            self.c.showPage()
        self.c.bookmarkPage("s"+str(n))
        self.c.addOutlineEntry(title,"s"+str(n))
        self.text(L,54,"Prudaris Research",18,"Heading","navy")
        self.text(R,53,"TECHNICAL BROCHURE   /   DECEMBER 2026",9,"Strong","muted","right")
        self.line(L,66,R,66)
        self.text(L,96,kicker,10,"Strong","teal")
        self.text(L,136,title,31,"Heading","navy")
        self.line(L,H-52,R,H-52)
        self.link(L,H-35,"prudaris.com/research",SITE,9)
        self.text(R,H-35,f"Synthetic mortgage study   /   {n} of 3",9,color="muted",align="right")

    def link(self,x,top,label,url,size=10):
        self.text(x,top,label,size,"Strong","teal")
        width=pdfmetrics.stringWidth(label,"Strong",size)
        self.line(x,top+2,x+width,top+2,"teal",.5)
        self.c.linkURL(url,(x,H-top-3,x+width,H-top+size),relative=0)

    def table(self,top,headers,records,columns,step=27):
        for col,(label,x) in enumerate(zip(headers,columns)):
            self.text(x,top,label,9,"Strong","muted","right" if col else "left")
        self.line(L,top+8,R,top+8)
        for i, row in enumerate(records,1):
            t=top+i*step
            for col,(value,x) in enumerate(zip(row,columns)):
                self.text(x,t,value,11,"Strong" if col==0 else "Body","ink","right" if col else "left")
            self.line(L,t+7,R,t+7)
        return top+step*len(records)+7

    def marker(self,x,top,series):
        color=HexColor(C[DESIGN["series"][series]["color"]])
        self.c.setStrokeColor(color)
        self.c.setFillColor(HexColor(C["white"]))
        y=H-top; r=3.4
        if series=="logistic":
            self.c.circle(x,y,r,fill=1)
        elif series=="xgboost":
            self.c.rect(x-r,y-r,2*r,2*r,fill=1)
        else:
            p=self.c.beginPath();p.moveTo(x,y+r);p.lineTo(x-r,y-r);p.lineTo(x+r,y-r);p.close()
            self.c.drawPath(p,fill=1)

    def cohort_plot(self,metrics):
        x=[L+63,(L+R)/2,R-50]
        upper,lower=292,418
        ceiling=.16
        def y(p):return lower-(lower-upper)*p/ceiling
        for j in range(5):
            pct=j*.04
            self.line(L+32,y(pct),R-9,y(pct))
            self.text(L+23,y(pct)+3,f"{pct:.0%}",9,color="muted",align="right")
        for i,(series,dash,offset) in enumerate((("logistic",(),-4),("xgboost",(5,3),0),("observed",(1,3),4))):
            color=DESIGN["series"][series]["color"]
            points=[]
            for pos,cohort in enumerate(COHORT):
                row=metrics[("logistic" if series=="observed" else series,cohort)]
                value=float(row["observed_rate" if series=="observed" else "mean_pd"])
                points.append((x[pos]+offset,y(value)))
            for (x1,y1),(x2,y2) in zip(points,points[1:]):
                self.line(x1,y1,x2,y2,color,1.6,dash)
            for xp,yp in points:self.marker(xp,yp,series)
            keyx=L+17+i*145
            self.line(keyx-12,266,keyx+12,266,color,1.6,dash)
            self.marker(keyx,266,series)
            self.text(keyx+19,269,LABEL[series],10)
        for pos, cohort in enumerate(COHORT):
            self.text(x[pos],438,cohort.title(),10,align="center")
            self.text(x[pos],452,f"n = {int(metrics['logistic',cohort]['count']):,}",9,color="muted",align="center")

    def findings(self,metrics):
        self.page(1,"Mortgage risk across time","SYNTHETIC STUDY   /   FINDINGS")
        tree_count = json.loads((ROOT / "outputs/summary.json").read_text())["trees"]
        self.paragraph(L,166,f"A logistic scorecard and a {tree_count}-tree XGBoost model rank simulated loans similarly. Both underforecast the 12-month event rate as the portfolio changes.",R-L,12.5,18)
        self.text(L,242,"Forecasts and outcomes across three cohorts",18,"Heading","navy")
        self.cohort_plot(metrics)
        self.text(L,493,"One observation per fictional loan, with complete 12-month follow-up.",10,color="muted")
        rec=[]
        for cohort in COHORT:
            lr=metrics["logistic",cohort]; tree=metrics["xgboost",cohort]
            rec.append((cohort.title(),f"{int(lr['events']):,}",f"{float(lr['observed_rate']):.2%}",
                        f"{float(lr['mean_pd']):.2%}",f"{float(tree['mean_pd']):.2%}"))
        self.table(530,("Cohort","Events","Observed","WoE logistic","XGBoost"),rec,[L,L+145,L+246,L+368,R])
        lr=metrics["logistic","test"];xgb=metrics["xgboost","test"]
        gaps=[100*(float(r["observed_rate"])-float(r["mean_pd"])) for r in (lr,xgb)]
        self.text(L,668,"How far did the forecasts miss?",17,"Heading","navy")
        self.paragraph(L,692,f"The test event rate exceeded the mean forecast by {gaps[0]:.2f} percentage points for logistic regression and {gaps[1]:.2f} for XGBoost. This is a controlled simulation. Its results do not establish performance in a real mortgage portfolio.",R-L)
        self.link(L,756,"Exhibit data: cohort metrics",REPO+"/blob/main/outputs/metrics.csv")

    def comparison(self,metrics):
        self.page(2,"Rank, calibration and attribution","MODEL COMPARISON   /   TEST COHORT")
        count = int(metrics["logistic","test"]["count"])
        self.paragraph(L,167,f"All diagnostics below use the same {count:,} held-out synthetic loans. Each model’s development score bands stay fixed in later cohorts. Their band cutoffs can differ.",R-L,12,17)
        a,b=metrics["logistic","test"],metrics["xgboost","test"]
        fields=(("ROC AUC","auc"),("Gini","gini"),("Kolmogorov–Smirnov","ks"),("Brier score","brier"),("PSI vs development","psi_vs_development"))
        self.table(238,("Test diagnostic","WoE logistic","XGBoost"),[(label,f"{float(a[k]):.5f}",f"{float(b[k]):.5f}") for label,k in fields],[L,L+327,R],23)
        av,bv=metrics["logistic","validation"],metrics["xgboost","validation"]
        self.paragraph(L,390,f"Ranking changes with the cohort. Validation AUC was {float(av['auc']):.4f} for logistic and {float(bv['auc']):.4f} for XGBoost. The small reversal on the final test set is descriptive. No significance test or real-lending comparison is claimed.",R-L)
        self.text(L,472,"What drives the tree margins?",18,"Heading","navy")
        self.text(L,495,"Mean absolute TreeSHAP contribution · log-odds units · test cohort",10,color="muted")
        shap=sorted(rows("shap_summary.csv"),key=lambda r:float(r["mean_abs_contribution"]),reverse=True)
        x0,x1=L+137,R-38
        for n,r in enumerate(shap):
            val=float(r["mean_abs_contribution"]); top=529+n*29
            self.text(L,top+3,FEATURE[r["feature"]],10)
            self.line(x0,top,x1,top,"line",.5)
            self.line(x0,top,x0+(x1-x0)*val/.6,top,"teal",7)
            self.text(R,top+3,f"{val:.3f}",10,align="right")
        self.paragraph(L,665,"Bars start at zero. Contributions describe the fitted model on the simulated test population. They do not measure causal effects. The accompanying calibration and stability files include band counts, event fractions and development shares.",R-L)
        self.link(L,741,"Calibration by occupied band",REPO+"/blob/main/outputs/calibration.csv")
        self.link(L+250,741,"Tree contribution data",REPO+"/blob/main/outputs/shap_summary.csv")

    def workbook(self,receipt):
        self.page(3,"Two models. One Excel workbook.","REPLICATION   /   FROZEN PREDICTIONS")
        self.paragraph(L,166,"Trace the scorecard contributions and the selected leaf of each tree using ordinary Excel formulas. The distributed file scores frozen parameters. The separate Python workflow estimates the models.",R-L,12,17)
        record=rows("reference_cases.csv")[0]
        self.text(L,242,"Trace a selected case",18,"Heading","navy")
        self.paragraph(L,265,f"Find {record['case_id']} on Inputs and Results. Payment burden is {float(record['payment_burden']):g}% of income, equity is {float(record['equity_buffer']):g}% of property value, earlier missed payments total {float(record['arrears_count']):g} and reserves cover {float(record['reserve_months']):g} months. A blank input follows the model’s missing branch or bin. Zero is a measured value.",R-L)
        self.table(341,("Reference prediction","WoE logistic","XGBoost"),[
            ("12-month probability",f"{float(record['logistic_pd']):.3%}",f"{float(record['xgb_pd']):.3%}"),
            ("Assigned grade",record["logistic_grade"],record["xgb_grade"])],[L,L+315,R],24)
        self.text(L,446,"Native Excel verification",18,"Heading","navy")
        total=sum(x["metrics"]["logistic"]["count"] for x in receipt["cohorts"].values())
        self.paragraph(L,472,f"The workbook contains {receipt['reference_cases']} selected reference loans. Desktop Excel checked {receipt['reference_leaf_comparisons']:,} reference leaf selections and {receipt['boundary_cases']} boundary cases. The separate full-cohort run recalculated all {total:,} simulated loans in batches.",R-L)
        self.paragraph(L,536,f"Tree splits use a strict less-than comparison. Equality follows the no branch and blank inputs follow the stored missing direction. The full-cohort XGBoost probability tolerance is {receipt['tolerances']['xgb_pd']:.0e}. Reference max error is {receipt['reference_max_absolute_error']['xgb_pd']:.2e}. The sample Overview describes the selected rows.",R-L)
        self.text(L,626,"Reproduce and inspect",17,"Heading","navy")
        for top,label,url in ((653,"Download the Excel workbook",SITE+"#excel-replication"),(678,"Methodology and executable workflow",REPO+"/blob/main/docs/reproduction.md"),(703,"Native verification receipt",REPO+"/blob/main/excel/verification.json"),(728,"Demonstration terms and permitted use",REPO+"/blob/main/LICENSE.md")):
            self.link(L,top,label,url)
        self.text(L,762,"Independently simulated study · Original public demonstration terms apply.",9,color="muted")

def main():
    metrics, receipt=load_sources()
    pdf=Brochure()
    pdf.findings(metrics)
    pdf.comparison(metrics)
    pdf.workbook(receipt)
    pdf.c.save()

if __name__=="__main__":
    main()
