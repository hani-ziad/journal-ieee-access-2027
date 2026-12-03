"""Excel copy of the paired tests with live formulas (PLAN.md section 20). Run after jr.paired_tests; then recalculate in Excel or LibreOffice."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter as L
pp=pd.read_csv("/home/claude/journal-ieee-access-2027/results/paired_tests/per_project_auc.csv"); T=pd.read_csv("/home/claude/journal-ieee-access-2027/results/paired_tests/tests.csv")
F=Font(name="Arial",size=10); B=Font(name="Arial",size=10,bold=True); H=Font(name="Arial",size=10,bold=True,color="FFFFFF")
fill=PatternFill("solid",fgColor="1B3A5C"); soft=PatternFill("solid",fgColor="EEF3F8")
FEATS=[("all four","All four new features"),("carried_in_share","Carried-in share only"),("log_median_issue_age","Issue age only"),("unestimated_share","Unestimated share only"),("reestimated_share","Re-estimated share only")]
NAMES={"spillover":"Spillover","serious_spillover":"Serious spillover","late_closure":"Late closure"}
wb=Workbook(); S=wb.active; S.title="Summary"
def hdr(ws,r,vals):
    for c,v in enumerate(vals,1):
        x=ws.cell(r,c,v); x.font=H; x.fill=fill; x.alignment=Alignment(wrap_text=True,vertical="center")
refs={}
for (src,out),g in pp.groupby(["source","outcome"],sort=False):
    name=("TAWOS " if src=="TAWOS" else "RedHat ")+NAMES[out]; ws=wb.create_sheet(name)
    ws["A1"]=f"{src}: {NAMES[out].lower()}. One row per project. AUC = how well the model ranks that project's own test sprints (0.5 = guessing, 1 = perfect)."; ws["A1"].font=B
    ws["A2"]="'Without' = strict features only. Other AUC columns = strict features plus the named new feature(s). Source: results/paired_tests/per_project_auc.csv (python -m jr.paired_tests, 3 Dec 2026) (gradient boosting, per-project time split)."; ws["A2"].font=F
    hdr(ws,4,["Project","Test sprints","Positive","Negative","AUC without","AUC all four","AUC + carried-in","AUC + issue age","AUC + unestimated","AUC + re-estimated","Difference (all four - without)"])
    g=g.sort_values("project"); r0=5
    for i,(_,row) in enumerate(g.iterrows()):
        r=r0+i; vals=[row.project,row.test_sprints,row.positives,row.negatives,row.auc_strict]+[row["auc_"+k] for k,_ in FEATS]
        for c,v in enumerate(vals,1):
            x=ws.cell(r,c,v); x.font=F
            if c>=5: x.number_format="0.000"
        x=ws.cell(r,11,f"=F{r}-E{r}"); x.font=F; x.number_format="+0.000;-0.000;0.000"
    r1=r0+len(g)-1; b=r1+2
    hdr(ws,b,["Test (paired, across projects)","Projects","Mean AUC without","Mean AUC with","Mean difference","t statistic","p-value (paired t-test)","Projects improved","Projects worse","p-value (Wilcoxon, from Python)",""])
    for j,(k,label) in enumerate(FEATS):
        r=b+1+j; col=L(6+j); a=f"$E${r0}:$E${r1}"; w=f"${col}${r0}:${col}${r1}"
        t=T[(T.source==src)&(T.outcome==out)&(T.features==k)].iloc[0]
        cells=[label,f"=COUNT({a})",f"=AVERAGE({a})",f"=AVERAGE({w})",f"=D{r}-C{r}",
               f"=E{r}/(SQRT(SUMPRODUCT(({w}-{a}-E{r})^2)/(B{r}-1))/SQRT(B{r}))",f"=TTEST({a},{w},2,1)",
               f"=SUMPRODUCT(--({w}>{a}))",f"=SUMPRODUCT(--({w}<{a}))",float(t.p_wilcoxon)]
        for c,v in enumerate(cells,1):
            x=ws.cell(r,c,v); x.font=B if (c==1 or j==0) else F
            if c in (3,4): x.number_format="0.000"
            if c==5: x.number_format="+0.000;-0.000;0.000"
            if c==6: x.number_format="0.00"
            if c in (7,10): x.number_format="0.0000"
            if j==0: x.fill=soft
        if j==0: refs[(src,out)]=(name,r)
    ws.cell(b+7,1,"The first row (all four features) is the planned test. The four single-feature rows are exploratory. The Wilcoxon p-value is typed in from Python (scipy.stats.wilcoxon) because Excel has no built-in function for it.").font=F
    ws.column_dimensions["A"].width=34
    for c in range(2,12): ws.column_dimensions[L(c)].width=15
    ws.row_dimensions[4].height=30; ws.row_dimensions[b].height=42; ws.freeze_panes="B5"
S["A1"]="Paired significance tests for the four new features (journal paper, hypothesis H1)"; S["A1"].font=Font(name="Arial",size=12,bold=True)
S["A2"]="Null hypothesis: adding the four new features does not change a project's AUC (mean difference = 0). Each test pairs every project's AUC without and with the features."; S["A2"].font=F
hdr(S,4,["Source","Outcome","Projects","Mean AUC without","Mean AUC with","Mean difference","t statistic","p-value (paired t-test)","p-value (Wilcoxon)","Improved","Worse","Holm-adjusted p (t-test, 6 tests)","Paper: pooled gain","Paper: bootstrap p"])
PAPER={("TAWOS","spillover"):(0.0373,0.0005),("TAWOS","serious_spillover"):(0.0172,0.1775),("TAWOS","late_closure"):(0.0010,0.8235),
       ("Red Hat","spillover"):(0.0157,0.0175),("Red Hat","serious_spillover"):(0.0700,0.0005),("Red Hat","late_closure"):(-0.0079,0.2065)}
r=5
for (src,out),(name,rr) in refs.items():
    q=f"'{name}'!"
    vals=[src,NAMES[out],f"={q}B{rr}",f"={q}C{rr}",f"={q}D{rr}",f"={q}E{rr}",f"={q}F{rr}",f"={q}G{rr}",f"={q}J{rr}",f"={q}H{rr}",f"={q}I{rr}",None,PAPER[(src,out)][0],PAPER[(src,out)][1]]
    for c,v in enumerate(vals,1):
        x=S.cell(r,c,v); x.font=F
        if c in (4,5): x.number_format="0.000"
        if c in (6,13): x.number_format="+0.000;-0.000;0.000"
        if c==7: x.number_format="0.00"
        if c in (8,9,12,14): x.number_format="0.0000"
    r+=1
for rr in range(5,11):  # Holm: p * (number of p-values >= this one), made monotone by taking the max over smaller p-values
    S.cell(rr,12,f"=MIN(1,SUMPRODUCT(MAX(($H$5:$H$10<=H{rr})*$H$5:$H$10*(COUNT($H$5:$H$10)-(COUNTIF($H$5:$H$10,\"<\"&$H$5:$H$10))))))").font=F
    S.cell(rr,12).number_format="0.0000"
notes=["How to read: a p-value below 0.05 means the difference is unlikely to be chance. The Holm column corrects for running six tests.",
"The two right-hand columns are what the paper already reports: the gain in pooled AUC and its p-value from 2,000 project-level bootstrap resamples (results/*/planning_differences.csv and replicate_differences.csv).",
"Why the two methods can disagree: the paired t-test gives every project one equal vote, however few test sprints it has. The paper's test pools all test sprints, so large projects count for more.",
"Each tab holds the per-project numbers and the live formulas. The t-test uses Excel's TTEST(range1, range2, 2, 1): two-tailed, paired."]
for i,n in enumerate(notes): S.cell(12+i,1,n).font=F
S.column_dimensions["A"].width=11; S.column_dimensions["B"].width=18
for c in range(3,15): S.column_dimensions[L(c)].width=14
S.row_dimensions[4].height=44
wb.save("/home/claude/journal-ieee-access-2027/results/paired_tests/Journal_H1_paired_tests.xlsx")
