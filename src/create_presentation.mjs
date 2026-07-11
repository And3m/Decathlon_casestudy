import fs from "node:fs/promises";
import path from "node:path";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const ROOT = process.env.PROJECT_ROOT;
const OUT = path.join(ROOT, "outputs", "Decathlon_Customer_Insights.pptx");
const PREVIEW = process.env.PREVIEW_DIR;
const CHART = path.join(ROOT, "outputs", "charts");

const C = {
  navy: "#102A43", blue: "#0061D5", pale: "#EAF4FF", teal: "#00A6A6",
  orange: "#F59E0B", grey: "#627D98", light: "#F2F5F8", line: "#D9E2EC",
  white: "#FFFFFF", black: "#111111", red: "#D64545",
};

const p = Presentation.create({ slideSize: { width: 1280, height: 720 } });

function box(slide, x, y, w, h, fill=C.light, radius="rounded-xl", line="none") {
  return slide.shapes.add({
    geometry: "roundRect", position: { left:x, top:y, width:w, height:h },
    fill, borderRadius: radius,
    line: line === "none" ? { style:"solid", fill:"none", width:0 } : { style:"solid", fill:line, width:1 },
  });
}

function text(slide, value, x, y, w, h, size=22, color=C.navy, bold=false, align="left") {
  const s = slide.shapes.add({
    geometry:"textbox", position:{left:x,top:y,width:w,height:h}, fill:"none",
    line:{style:"solid",fill:"none",width:0},
  });
  s.text = value;
  s.text.style = { fontSize:size, typeface:"Arial", color, bold, alignment:align, verticalAlignment:"middle" };
  return s;
}

function title(slide, value, number) {
  text(slide, value, 42, 30, 1160, 78, 38, C.navy, true);
  text(slide, String(number).padStart(2,"0"), 1190, 657, 48, 22, 13, C.grey, false, "right");
}

async function image(slide, filename, x, y, w, h, alt) {
  const bytes = await fs.readFile(path.join(CHART, filename));
  slide.images.add({
    blob: bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
    contentType:"image/png", alt, fit:"contain", position:{left:x,top:y,width:w,height:h},
  });
}

function stat(slide, x, y, w, value, label, accent=C.blue) {
  box(slide, x, y, w, 170, C.light);
  box(slide, x, y, 8, 170, accent, "rounded-sm");
  text(slide, value, x+28, y+24, w-48, 70, 42, C.navy, true);
  text(slide, label, x+28, y+101, w-48, 44, 18, C.grey, false);
}

function takeaway(slide, value) {
  box(slide, 42, 623, 1138, 58, C.pale);
  text(slide, value, 63, 631, 1096, 40, 18, C.navy, true);
}

// 1 — Codex Grid slide-01: sparse title composition.
{
  const s=p.slides.add(); s.background.fill=C.white;
  text(s,"CUSTOMER INSIGHTS",42,38,600,42,20,C.blue,true);
  text(s,"Two years of behavior reveal where value is won—and lost",42,170,1080,250,58,C.navy,true);
  text(s,"Decathlon data analyst case study  |  1.07m transaction rows  |  December 2009–December 2011",42,500,1040,72,24,C.grey,false);
  box(s,42,615,360,7,C.blue,"rounded-sm");
}

// 2 — Codex Grid slide-19: topic + three large stat cards.
{
  const s=p.slides.add(); s.background.fill=C.white; title(s,"Customer loyalty is the largest commercial lever",2);
  text(s,"The business has meaningful repeat behavior, but customer value is highly concentrated and early cohort retention remains weak.",42,112,1130,110,24,C.grey,false);
  stat(s,42,305,360,"£20.91m","valid sales revenue",C.blue);
  stat(s,460,305,360,"77.3%","revenue from top 20% of customers",C.teal);
  stat(s,878,305,360,"23.1%","weighted month-one retention",C.orange);
  takeaway(s,"Priority: protect high-value customers and accelerate the second purchase within the first 60 days.");
}

// 3 — Codex Grid slide-21: line-chart-led evidence + callouts.
{
  const s=p.slides.add(); s.background.fill=C.white; title(s,"Demand builds into autumn, making readiness a pre-season decision",3);
  await image(s,"01_monthly_revenue.png",42,120,695,455,"Monthly valid sales revenue from December 2009 through December 2011");
  stat(s,775,155,215,"£1.50m","Nov 2011 revenue",C.blue);
  stat(s,1005,155,215,"£522","overall AOV",C.teal);
  text(s,"Both complete years accelerate from September into November. December 2011 is partial and should not be used as a full-month comparison.",775,370,445,150,22,C.navy,false);
  takeaway(s,"Prepare inventory, campaign capacity, and retention messaging before September—not during the peak.");
}

// 4 — Codex Grid slide-20: chart with three stacked implications.
{
  const s=p.slides.add(); s.background.fill=C.white; title(s,"A small customer group carries disproportionate value",4);
  await image(s,"03_customer_concentration.png",42,132,590,470,"Cumulative customer share versus cumulative identified-customer revenue share");
  box(s,670,115,550,145,C.pale); text(s,"Top 1%",700,135,150,42,24,C.blue,true); text(s,"32.0% of identified revenue",700,180,470,46,24,C.navy,true);
  box(s,670,280,550,145,C.light); text(s,"Top 10%",700,300,170,42,24,C.teal,true); text(s,"64.0% of identified revenue",700,345,470,46,24,C.navy,true);
  box(s,670,445,550,145,"#FFF5DF"); text(s,"Top 20%",700,465,170,42,24,C.orange,true); text(s,"77.3% of identified revenue",700,510,470,46,24,C.navy,true);
  takeaway(s,"Use tiered retention economics: proactive service for high value; scalable automation for the long tail.");
}

// 5 — Codex Grid slide-08: half narrative, half image.
{
  const s=p.slides.add(); s.background.fill=C.white; title(s,"Champions are the commercial franchise to protect",5);
  text(s,"RFM turns concentration into an action system",42,160,530,46,25,C.blue,true);
  text(s,"Champions are 25% of identified customers but contribute 69% of identified revenue.\n\nLoyal customers add 16% of revenue.\n\nPotential Loyalists are the clearest migration opportunity.",42,220,530,270,24,C.navy,false);
  box(s,42,520,530,76,C.pale); text(s,"Protect → migrate → automate",66,532,480,50,26,C.navy,true);
  await image(s,"02_segment_revenue.png",620,120,600,470,"Revenue by RFM customer segment");
  takeaway(s,"Track monthly segment migration—not just campaign response—to see whether customer quality is improving.");
}

// 6 — Codex Grid slide-08 variant.
{
  const s=p.slides.add(); s.background.fill=C.white; title(s,"The first 60 days are the primary retention window",6);
  await image(s,"04_cohort_retention.png",42,130,700,460,"Twelve recent acquisition cohorts and monthly retention rates");
  text(s,"23.1%",790,145,390,70,46,C.orange,true);
  text(s,"weighted month-one retention",790,215,390,45,20,C.grey,false);
  text(s,"55 days",790,305,390,70,46,C.teal,true);
  text(s,"median time to second purchase",790,375,390,45,20,C.grey,false);
  text(s,"Trigger product education, complementary recommendations, and service reassurance before typical second-order timing.",790,455,390,118,21,C.navy,false);
  takeaway(s,"Build a measured 0–60 day journey with customer-level holdouts and incremental repeat rate as the KPI.");
}

// 7 — two-column evidence composition inspired by Codex Grid slide-05.
{
  const s=p.slides.add(); s.background.fill=C.white; title(s,"Scale and basket value call for different market playbooks",7);
  await image(s,"05_country_revenue.png",42,125,570,405,"Top countries by valid sales revenue");
  await image(s,"06_top_products.png",665,125,555,405,"Top merchandise and operational stock codes by valid sales revenue");
  text(s,"UK: retention at scale",42,540,570,38,22,C.blue,true);
  text(s,"Selected export markets: targeted acquisition and basket-building",665,540,555,52,22,C.teal,true);
  takeaway(s,"Clean operational codes such as Manual and Postage from merchandise reporting before range decisions.");
}

// 8 — cancellation evidence composition.
{
  const s=p.slides.add(); s.background.fill=C.white; title(s,"£1.52m of cancellation exposure needs reason-code discipline",8);
  await image(s,"07_cancelled_products.png",42,125,700,450,"Largest contributors to cancelled transaction value");
  stat(s,790,155,390,"6.8%","cancelled value / total value",C.orange);
  text(s,"The largest contributors include Manual, Amazon Fee, and isolated high-value reversals. These are not automatically product-quality failures.",790,365,390,140,22,C.navy,false);
  takeaway(s,"Separate merchandise returns, fraud, fulfilment issues, and accounting adjustments before assigning operational ownership.");
}

// 9 — Codex Grid slide-17: action timeline.
{
  const s=p.slides.add(); s.background.fill=C.white; title(s,"A three-stage plan converts insight into measurable action",9);
  s.shapes.add({geometry:"straightConnector1",position:{left:95,top:330,width:1040,height:0},fill:"none",line:{style:"solid",fill:C.line,width:2}});
  const xs=[120,520,920]; const accents=[C.blue,C.teal,C.orange];
  ["0–30 days","30–60 days","60–90 days"].forEach((d,i)=>{ box(s,xs[i],318,20,20,accents[i],"rounded-full"); text(s,d,xs[i]-15,260,170,42,20,accents[i],true); });
  text(s,"Instrument",105,370,230,42,26,C.navy,true); text(s,"Add cancellation reasons; publish RFM and cohort KPIs.",105,420,280,105,20,C.grey,false);
  text(s,"Activate",505,370,230,42,26,C.navy,true); text(s,"Launch second-purchase and Champion protection journeys with holdouts.",505,420,280,105,20,C.grey,false);
  text(s,"Scale",905,370,230,42,26,C.navy,true); text(s,"Expand winning lifecycle and cross-sell tests; review segment migration monthly.",905,420,280,105,20,C.grey,false);
  takeaway(s,"Success measures: month-one retention, median days to second order, segment migration, AOV, and preventable cancelled value.");
}

await fs.mkdir(path.dirname(OUT), { recursive:true });
await fs.mkdir(PREVIEW, { recursive:true });
for (const [i, slide] of p.slides.items.entries()) {
  const stem=`slide-${String(i+1).padStart(2,"0")}`;
  const png=await p.export({slide,format:"png",scale:1});
  await fs.writeFile(path.join(PREVIEW,`${stem}.png`),new Uint8Array(await png.arrayBuffer()));
  const layout=await slide.export({format:"layout"});
  await fs.writeFile(path.join(PREVIEW,`${stem}.layout.json`),await layout.text());
}
const montage=await p.export({format:"webp",montage:true,scale:1});
await fs.writeFile(path.join(PREVIEW,"montage.webp"),new Uint8Array(await montage.arrayBuffer()));
const pptx=await PresentationFile.exportPptx(p);
await pptx.save(OUT);
console.log(OUT);
