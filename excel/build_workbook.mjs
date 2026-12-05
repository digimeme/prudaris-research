// Rebuild the formula workbook from the two public synthetic exports.
import fs from "node:fs/promises";
import path from "node:path";
import {createRequire} from "node:module";
import {fileURLToPath, pathToFileURL} from "node:url";

const require = process.env.PRUDARIS_NODE_MODULES
  ? createRequire(path.join(process.env.PRUDARIS_NODE_MODULES, "../package.json"))
  : createRequire(import.meta.url);
const {Workbook, SpreadsheetFile} = await import(pathToFileURL(require.resolve("@oai/artifact-tool")));
const here = path.dirname(fileURLToPath(import.meta.url));
const model = JSON.parse(await fs.readFile(path.join(here, "../outputs/model.json"), "utf8"));
const csv = (await fs.readFile(path.join(here, "../outputs/reference_cases.csv"), "utf8")).trim().split(/\r?\n/);
const fields = csv.shift().replace(/^\uFEFF/, "").split(",");
const cases = csv.map(line => {
  if (line.includes('"')) throw Error("Quoted CSV fields require parsing before workbook construction.");
  const values = line.split(",");
  if (values.length !== fields.length) throw Error("Inconsistent reference record");
  return Object.fromEntries(fields.map((key, i) => [key, values[i]]));
});
const {features, bins, grade_names: grades, grade_upper_pd: cuts, booster} = model;
if (!cases.length || features.length !== 4 || cuts.length + 1 !== grades.length ||
    bins.some((bin, i) => bin.feature !== features[i])) throw Error("Invalid synthetic model schema.");
const wb = Workbook.create();
const identity = JSON.parse(await fs.readFile(path.join(here, "../design/identity.json"), "utf8"));
const {navy, ink, teal, muted, paper, line, amber, white} = identity.colors;
const office = identity.typography.office;
function col(n) {
  let label = "";
  while (n) { n--; label = String.fromCharCode(65 + n % 26) + label; n = Math.floor(n / 26); }
  return label;
}
function sheet(name, title, subtitle, heads, widths) {
  const s = wb.worksheets.add(name);
  s.showGridLines = false;
  s.getRange("A:A").format.columnWidth = 2.8;
  const lastHeading = col(heads.length + 1);
  const body = s.getRange("B2:" + lastHeading + (name === "Nodes" ? 400 : 57));
  body.format.font = {name:office, size:10, color:ink};
  body.format.verticalAlignment = "center";
  s.getRange("B2:" + lastHeading + "2").format.borders = {bottom:{style:"thin",color:line}};
  s.getRange("B2").values = [[title]];
  s.getRange("B2").format.font = {name:office,size:16,bold:true,color:navy};
  s.getRange("B3").values = [[subtitle]];
  s.getRange("B3").format.font = {name:office,size:10,color:muted};
  s.getRange("2:2").format.rowHeight = 30;
  const h = s.getRange("B6:" + col(heads.length + 1) + "6");
  h.values = [heads]; h.format.fill = navy;
  h.format.font = {name:office,bold:true,color:white,size:10};
  h.format.horizontalAlignment = "center";
  h.format.rowHeight = 24;
  heads.forEach((_, i) => { const c=col(i+2); s.getRange(c+":"+c).format.columnWidth = widths[i] ?? 14; });
  s.freezePanes.freezeRows(6);
  return s;
}
function valueRow(s, r, data) { s.getRange("B"+r+":"+col(data.length+1)+r).values = [data]; }
function formulaRow(s, r, data) { s.getRange("B"+r+":"+col(data.length+1)+r).formulas = [data]; }

const overview = sheet("Overview", "Mortgage model replication", "Prudaris Research  |  December 2026  |  Synthetic mortgages", ["Selected reference cases","WoE logistic","XGBoost"],[34,24,24]);
const inputs = sheet("Inputs","Synthetic reference cases","Use whole percentages (35 means 35%). A blank is missing. Zero is measured.",["Case","Payment burden (%)","Equity buffer (%)","Earlier arrears (count)","Reserves (months)","Outcome (0/1)"],[21,23,23,24,22,18]);
const params = sheet("Parameters","Scoring parameters","Score scaling, development intercept, native booster offset and grade thresholds.",["Parameter","Value","Grade lower PD","Grade"],[31,23,19,16]);
const w = sheet("Bins","Weight of Evidence","Lower bounds are inclusive. Bin zero extends down to negative infinity. Bin −1 holds missing values.",["Feature","Bin","Lower bound","WoE","Coefficient"],[23,12,19,22,21]);
const nodes = sheet("Nodes","Boosted tree structure","Node and tree numbers are zero-based. Numeric splits use a strict less-than comparison.",["Tree","Node","Split feature","Threshold","Yes node","No node","Missing node","Leaf value"],[12,12,22,16,14,14,16,20]);
const score = sheet("Scorecard","Scorecard calculation","Bin membership and evidence weights are recalculated from the synthetic inputs.",["Case",...features.map(f=>f+" bin"),...features.map(f=>f+" WoE"),"Margin","PD","Score","Grade"],[21,...Array(8).fill(25),20,17,18,12]);
const treeHeads = booster.trees.map((_,i)=>"Tree "+(i+1));
const ts = sheet("Tree paths","XGBoost tree paths","Each number identifies the terminal node reached in one fitted tree.",["Case",...treeHeads],[21]);
const ls = sheet("Leaf weights","Terminal contributions","Terminal node numbers select fitted leaf weights for the corresponding synthetic model.",["Case",...treeHeads],[21]);
const results = sheet("Results","Reference case predictions","Selected synthetic cases from the later test cohort. Scores are continuous.",["Case","Outcome","Logistic margin","Logistic PD","Score","Logistic grade","XGBoost margin","XGBoost PD","XGBoost grade","Logistic sq. error","XGBoost sq. error","Logistic PD rank","XGBoost PD rank"],[21,13,21,17,16,17,20,17,17,22,22,21,21]);
const top=7, last=top+cases.length-1;
const scalars=[
 ["Logistic intercept",model.intercept],["Score reference points",model.score.points_at_reference],
 ["Reference good/bad odds",model.score.reference_odds_good_bad],["Points to double odds",model.score.points_to_double_odds],
 ["XGBoost base probability",booster.base_score],["XGBoost base margin",booster.base_margin]
];
scalars.forEach((pair,i)=>valueRow(params,top+i,pair));
grades.forEach((g,i)=>params.getRange("D"+(top+i)+":E"+(top+i)).values=[[i?cuts[i-1]:0,g]]);
params.getRange("D7:D"+(6+grades.length)).setNumberFormat("0.00%");
const binRows=[]; let next=top;
for (const b of bins) {
  if (!b.cutpoints.length || b.woe.length!==b.cutpoints.length+1) throw Error("Invalid WoE table");
  const start=next;
  b.woe.forEach((weight,i)=>valueRow(w,next++,[b.feature,i,i?b.cutpoints[i-1]:null,weight,b.coefficient]));
  const missing=next++;
  valueRow(w,missing,[b.feature,-1,null,b.missing_woe,b.coefficient]);
  binRows.push({start,missing});
}
let nextTreeRow=top;
const trees = booster.trees.map((tree,i)=>{
  const first=nextTreeRow, nodeRows=new Map(), byId=new Map();
  nextTreeRow += tree.length;
  for (const [j,n] of tree.entries()) {
    const r=first+j;
    nodeRows.set(n.node,r); byId.set(n.node,n);
    valueRow(nodes,r,[i,n.node,n.feature??null,n.threshold??null,n.yes??null,n.no??null,n.missing??null,n.leaf??null]);
  }
  function pathFormula(node, caseRow) {
    const n=byId.get(node), r=nodeRows.get(node);
    if (n.leaf !== undefined) return "Nodes!$C$"+r;
    const index=features.indexOf(n.feature);
    if (index<0 || (n.missing!==n.yes && n.missing!==n.no)) throw Error("Invalid split");
    const x="Inputs!$"+col(index+3)+caseRow;
    return "IF(IF(ISBLANK("+x+"),Nodes!$H$"+r+"=Nodes!$F$"+r+","+x+"<Nodes!$E$"+r+"),"+
      pathFormula(n.yes,caseRow)+","+pathFormula(n.no,caseRow)+")";
  }
  return {first,end:first+tree.length-1,pathFormula};
});
const grade=pd=>"LOOKUP("+pd+",Parameters!$D$7:$D$"+(6+grades.length)+",Parameters!$E$7:$E$"+(6+grades.length)+")";
for (const [i,record] of cases.entries()) {
  const r=top+i, id="=Inputs!B"+r;
  valueRow(inputs,r,[record.case_id,...features.map(f=>record[f]===""?null:Number(record[f])),Number(record.observed)]);
  const indices=[], weights=[], terms=[];
  binRows.forEach(({start,missing},j)=>{
    const x="Inputs!"+col(3+j)+r, bin=col(3+j)+r, weight=col(7+j)+r;
    indices.push('=IF(ISBLANK('+x+'),-1,COUNTIF(Bins!$D$'+(start+1)+':$D$'+(missing-1)+',"<="&'+x+'))');
    weights.push("=IF("+bin+"=-1,Bins!$E$"+missing+",INDEX(Bins!$E$"+start+":$E$"+(missing-1)+","+bin+"+1))");
    terms.push(weight+"*Bins!$F$"+start);
  });
  formulaRow(score,r,[id,...indices,...weights,"=Parameters!$C$7+"+terms.join("+"),"=1/(1+EXP(-K"+r+"))",
    "=Parameters!$C$8+Parameters!$C$10/LN(2)*(-K"+r+"-LN(Parameters!$C$9))","="+grade("L"+r)]);
  formulaRow(ts,r,[id,...trees.map(t=>"="+t.pathFormula(0,r))]);
  formulaRow(ls,r,[id,...trees.map((t,j)=>"=INDEX(Nodes!$I$"+t.first+":$I$"+t.end+",MATCH('Tree paths'!"+col(j+3)+r+",Nodes!$C$"+t.first+":$C$"+t.end+",0))")]);
  const aucRank=c=>"=(RANK("+c+r+","+c+"$7:"+c+"$"+last+",1)+"+cases.length+"+1-RANK("+c+r+","+c+"$7:"+c+"$"+last+",0))/2";
  formulaRow(results,r,[id,"=Inputs!G"+r,"=Scorecard!K"+r,"=Scorecard!L"+r,"=Scorecard!M"+r,"=Scorecard!N"+r,
    "=Parameters!$C$12+SUM('Leaf weights'!C"+r+":"+col(trees.length+2)+r+")","=1/(1+EXP(-H"+r+"))","="+grade("I"+r),
    "=(E"+r+"-C"+r+")^2","=(I"+r+"-C"+r+")^2",aucRank("E"),aucRank("I")]);
}
inputs.getRange("C7:F"+last).format.fill = paper;
inputs.getRange("C7:F"+last).format.font = {name:office, color:teal, size:10};
inputs.tabColor = amber;
results.tabColor = navy;
overview.tabColor = navy;
score.tabColor = navy;
ts.tabColor = teal;
ls.tabColor = teal;
for (const s of [score, ts, ls, results]) s.getRange("B7:B"+last).format.font = {name:office, color:muted, size:10};
params.getRange("C7:C12").setNumberFormat("0.000000");
w.getRange("E7:F"+(next-1)).setNumberFormat("0.000000");
nodes.getRange("I7:I"+(nextTreeRow-1)).setNumberFormat("0.000000");
ls.getRange("C7:"+col(trees.length+2)+last).setNumberFormat("0.000000");
score.getRange("G7:K"+last).setNumberFormat("0.000000");
results.getRange("D7:D"+last).setNumberFormat("0.000000");
results.getRange("H7:H"+last).setNumberFormat("0.000000");
results.getRange("K7:L"+last).setNumberFormat("0.000000");
results.getRange("G7:G"+last).format.horizontalAlignment = "center";
results.getRange("J7:J"+last).format.horizontalAlignment = "center";
overview.getRange("D6").format.fill = teal;
results.getRange("H6:J6").format.fill = teal;
ts.getRange("B6:"+col(trees.length+2)+"6").format.fill = teal;
ls.getRange("B6:"+col(trees.length+2)+"6").format.fill = teal;
results.getRange("E7:E"+last).setNumberFormat("0.0000%"); results.getRange("I7:I"+last).setNumberFormat("0.0000%");
results.getRange("F7:F"+last).setNumberFormat("0.00");
score.getRange("L7:L"+last).setNumberFormat("0.0000%"); score.getRange("M7:M"+last).setNumberFormat("0.00");
["Observations","Observed positives","Observed positive rate","Mean predicted probability","Brier score","AUC (midrank ties)"].forEach((v,i)=>valueRow(overview,7+i,[v]));
for (const [c,pd,sq,rank] of [["C","E","K","M"],["D","I","L","N"]]) {
  const labels="Results!$C$7:$C$"+last;
  const avg=column=>"=AVERAGE(Results!"+column+"7:"+column+last+")";
  const auc='=(SUMIF('+labels+',1,Results!'+rank+'7:'+rank+last+')-'+c+'8*('+c+'8+1)/2)/('+c+'8*('+c+'7-'+c+'8))';
  ["=COUNT("+labels+")","=SUM("+labels+")","="+c+"8/"+c+"7",avg(pd),avg(sq),auc].forEach((f,i)=>overview.getRange(c+(7+i)).formulas=[[f]]);
}
overview.getRange("C9:D10").setNumberFormat("0.00%");
overview.getRange("C11:D12").setNumberFormat("0.0000");
overview.getRange("B14").values = [["How to trace a prediction"]];
overview.getRange("B14").format.font = {name:office,bold:true,color:navy,size:13};
for (const [i,[name, display, purpose]] of [
  ["Inputs", "1. Inspect a case", "Four raw features. Blank means missing. Zero is a measured value."],
  ["Scorecard", "2. Trace logistic regression", "Follow the bin, weight of evidence, margin and continuous points."],
  ["Tree paths", "3. Follow XGBoost", "Trace terminal node IDs across 24 trees, then inspect Leaf weights."],
  ["Results", "4. Compare grades", "Both models use fixed probability cutoffs and frozen parameters."]
].entries()) {
  const r = 16+i;
  overview.getRange("B"+r).formulas = [[`=HYPERLINK("#'${name}'!B6","${display}")`]];
  overview.getRange("B"+r).format.font = {name:office,color:teal,bold:true,underline:"single",size:10};
  overview.getRange("C"+r+":D"+r).merge();
  overview.getRange("C"+r).values = [[purpose]];
  overview.getRange("C"+r).format.wrapText = true;
  overview.getRange("B"+r+":D"+r).format.rowHeight = 30;
}
overview.getRange("B21:D21").merge();
overview.getRange("B21").values = [["Reference cases were selected to test the implementation."]];
overview.getRange("B22:D22").merge();
overview.getRange("B22").values = [["Full-cohort metrics cover 18,000 simulated loans, including 4,800 test loans."]];
overview.getRange("B23:D23").merge();
overview.getRange("B23").values = [["Native verification checks 182 boundary cases and all 24 tree paths."]];
overview.getRange("B21:D23").format.font = {name:office,size:10,color:muted};
overview.getRange("B21:D23").format.rowHeight = 17;
wb.recalculate();
const output=await SpreadsheetFile.exportXlsx(wb);
await output.save(path.join(here,"synthetic_verification.xlsx"));
