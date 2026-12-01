const fs = require('fs');
const path = require('path');
const Module = require('module');

process.env.NODE_PATH = [
  path.join(__dirname, 'node_modules'),
  process.env.NODE_PATH || '',
].filter(Boolean).join(path.delimiter);
Module._initPaths();

const pptxgen = require('pptxgenjs');
const html2pptx = require('../.agents/skills/powerpoint/scripts/html2pptx');

const ROOT = path.resolve(__dirname, '..');
const GENERATED = path.join(__dirname, 'generated');
const SLIDES_DIR = path.join(GENERATED, 'slides');
const OUTPUT = path.join(ROOT, 'Writing', 'Thesis_Defence_Marvis_Rego.pptx');
const LOGO = path.join(__dirname, 'assets', 'middlesex_logo.jpeg');

const C = {
  bg: '0B0F14',
  panel: '12171E',
  raised: '1A222C',
  border: '303D4C',
  text: 'EDF2F7',
  muted: 'A2AFBF',
  cyan: '4CC2EA',
  cyanSoft: '173746',
  red: 'E31B23',
  green: '49D49D',
  amber: 'F6B44B',
  coral: 'F06A5D',
  violet: 'A78BFA',
  white: 'FFFFFF',
};

const CSS = `
* { box-sizing: border-box; }
html { background: #${C.bg}; }
body {
  width: 720pt; height: 405pt; margin: 0; padding: 0;
  background: #${C.bg}; color: #${C.text}; font-family: Arial, Helvetica, sans-serif;
  display: flex; position: relative; overflow: hidden;
}
.slide { position: relative; width: 720pt; height: 405pt; overflow: hidden; }
.topline { position: absolute; left: 30pt; top: 22pt; width: 660pt; height: 1.5pt; background: #${C.border}; }
.topline .progress { height: 1.5pt; background: #${C.cyan}; }
.eyebrow { position: absolute; left: 30pt; top: 30pt; width: 250pt; height: 14pt; }
.eyebrow p { margin: 0; color: #${C.cyan}; font-family: 'Courier New', monospace; font-size: 8.5pt; font-weight: bold; letter-spacing: 1.1pt; text-transform: uppercase; }
.title { position: absolute; left: 30pt; top: 48pt; width: 650pt; height: 38pt; }
.title h1 { margin: 0; color: #${C.text}; font-size: 25pt; line-height: 1.04; font-weight: 700; }
.footer { position: absolute; left: 30pt; top: 384pt; width: 660pt; height: 10pt; display: flex; justify-content: space-between; }
.footer p { margin: 0; color: #718096; font-size: 7.5pt; line-height: 1; }
.content { position: absolute; left: 30pt; top: 96pt; width: 660pt; height: 278pt; }
.row { display: flex; }
.col { display: flex; flex-direction: column; }
.card { background: #${C.panel}; border: 1pt solid #${C.border}; border-radius: 8pt; }
.raised { background: #${C.raised}; }
.cyan-card { background: #${C.cyanSoft}; border: 1pt solid #2A7896; }
.red-card { background: #30191C; border: 1pt solid #7F2A31; }
.green-card { background: #123229; border: 1pt solid #2A765D; }
.amber-card { background: #332816; border: 1pt solid #7B5D22; }
.card h2, .card h3, .card p { margin: 0; }
.card h2 { color: #${C.text}; font-size: 16pt; line-height: 1.08; }
.card h3 { color: #${C.cyan}; font-size: 10.5pt; line-height: 1.1; text-transform: uppercase; letter-spacing: .5pt; }
.card p { color: #${C.muted}; font-size: 11pt; line-height: 1.28; }
.small p { font-size: 9.5pt; }
.metric { color: #${C.text}; font-size: 26pt; font-weight: bold; line-height: 1; }
.metric-label { color: #${C.muted}; font-size: 8.5pt; line-height: 1.15; }
.mono { font-family: 'Courier New', monospace; }
.chip { background: #${C.raised}; border: 1pt solid #${C.border}; border-radius: 10pt; }
.chip p { margin: 0; color: #${C.text}; font-size: 8.5pt; text-align: center; line-height: 1.1; }
.source { color: #718096; }
.placeholder { background: transparent; }
`;

function esc(text) {
  return String(text)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function doc(body, extra = '') {
  return `<!doctype html><html><head><meta charset="utf-8"><style>${CSS}${extra}</style></head><body>${body}</body></html>`;
}

function frame({ chapter, title, body, source, number, progress, appendix = false, extra = '' }) {
  const width = Math.max(3, Math.min(100, progress || (number / 11) * 100));
  return doc(`
    <div class="slide">
      <div class="topline"><div class="progress" style="width:${width}%"></div></div>
      <div class="eyebrow"><p>${esc(appendix ? 'Technical appendix' : chapter)}</p></div>
      <div class="title"><h1>${title}</h1></div>
      <div class="content">${body}</div>
      <div class="footer"><p>${esc(source)}</p><p>${appendix ? 'A' + (number - 11) : String(number).padStart(2, '0')}</p></div>
    </div>`, extra);
}

const notes = [
`Timing: 0:25
Start the recording before entering slide show mode. Introduce the thesis as a technical investigation into how occupational knowledge graphs and empirical career histories can produce recommendations that are both measurable and explainable. State that the presentation follows the thesis chapters and ends with a live system demonstration.`,
`Timing: 1:35
Career tools often output job titles or matching scores, but they rarely explain why a transition is plausible, what evidence supports it, or what the user must learn next. This creates three connected problems: opaque ranking, non-actionable skill gaps, and no grounding in observed career moves. The research aim was therefore to build and evaluate a transparent Graph-RAG system where deterministic graph evidence drives ranking and the language model only interprets the query and communicates the result. Briefly introduce the five objectives shown at the bottom.`,
`Timing: 1:35
The literature review covered 35 sources across four streams. Knowledge-graph recommenders demonstrated multi-hop reasoning, but mostly on entertainment and e-commerce data. Career recommenders improved matching and skill representations, but typically stopped at job matching. Occupational taxonomies gave structure but not observed mobility. Learning-path systems added courses but generally relied on static mappings. The research gap is the absence of one evaluated architecture combining empirical transitions, skill gaps, effort, provenance, and live learning guidance.`,
`Timing: 1:25
The requirements convert the research goal into testable engineering behaviour. The three use cases are a student entering work, a professional changing roles, and a partial-context user exploring the graph. The Must requirements cover natural-language input, ranked roles, skill gaps, transition evidence, courses, partial-context handling, and conversation history. The non-functional requirements are equally important: transparency, privacy, response time, reliability, and especially the rule that only Karrierewege training-split transitions may count as observed evidence.`,
`Timing: 2:20
Explain the architecture from left to right. React and Flask handle interaction and the public API. The central inference tier is deterministic: hybrid retrieval, reranking, skill-gap scoring, transition effort, graph traversal, and provenance checks. LangGraph is optional orchestration over the same shared components, not a different recommender. Neo4j stores the authoritative graph and Qdrant the role vectors. Azure OpenAI handles intent, embeddings, and explanation generation; Cohere is separately responsible for reranking. Stress the trust boundary: the LLM never controls the scoring function or graph traversal.`,
`Timing: 2:35
Walk through the seven-stage request path: route intent, retrieve candidates, rerank, traverse the graph, generate a concise explanation, retrieve learning resources, and build the structured response. Then connect this pipeline to the seven novel contributions. Empirical transitions form the primary ranking evidence; the embedding smoother extends coverage; skill-gap ranking and TES make recommendations actionable; link prediction is labelled backfill only; and faithfulness plus provenance chains audit the generated explanation. Mention that partial-context requests exit early into exploration panels.`,
`Timing: 2:40
The evaluation uses a strict hold-out design: train builds evidence, validation selects configurations, and test is read only after freezing. The thesis suite contains 150 deterministic tests, supplemented by syntax, build, API, and held-out evaluations. Read the chart from left to right. The deployed embedding smoother mainly solves coverage, raising source-role coverage from 0.7389 to 1.0 with modest ranking gains. Ordered history improves further. The frozen seed-41 causal Transformer reaches Hits@10 0.564807 and MRR 0.313438, but it is an offline result and remains unpromoted because it misses the required 60–65 percent Hits@10 threshold.`,
`Timing: 1:40
All five project objectives were met, but the evaluation supports carefully bounded conclusions. Empirical transitions are foundational: removing transition evidence collapses the current pipeline ranking. Skill-gap ordering corrected five accessibility inversions in the diagnostic queries. Smoothing solved the cold-start coverage problem. At the same time, the German trajectory data may not generalise to other labour markets, no formal user study was conducted, and TES remains a transparent heuristic until calibrated against outcome data.`,
`Timing: 1:25
The main contribution is an auditable evidence chain from user context to career action. First, population-level trajectories provide a measurable ranking signal. Second, graph-derived gaps and effort turn a role recommendation into an actionable learning path. Third, strict provenance boundaries prevent inferred or held-out evidence from being presented as observed fact. The production system deliberately keeps the validated smoother, while stronger sequence models remain research results until the promotion gate is met. Summarise the five future-work directions.`,
`Timing: 3:15
Before recording, verify that the status endpoint reports ready true. Submit the prepared software-developer prompt. First show that the current role and Python, Java, and SQL are resolved. Next inspect the ranked role cards and identify direct-transition versus vector evidence. Open the skill-gap and Transition Effort Score detail, noting that the time estimate is labelled heuristic. Finally show the provenance chain, faithfulness score, course recommendations, and phased learning plan. Explain that the output is decision support based on population-level evidence, not a guarantee of an individual outcome.`,
`Timing: 0:10
Close with the single thesis claim: career recommendations become more useful when every ranked role is connected to observed transitions, explicit skill gaps, and traceable graph evidence. Invite questions. The appendix contains evaluation protocol, metric definitions, TES, link-prediction interpretation, the seed-41 decision, and ethics references.`,
`Appendix guidance
Use this slide when asked about leakage or scientific validity. Emphasise that person-disjoint source data are separated into train, validation, and test. The shared predicate accepts an edge as observed only when relation is TRANSITIONS_TO, source is Karrierewege, and split is train. The same predicate protects smoothing, TES, candidate construction, traversal, explanations, visualisation, and link-prediction feature construction.`,
`Appendix guidance
Use this slide for metric questions. Hits@K records whether the true next role is in the top K; MRR rewards earlier correct ranks; coverage measures whether a source role receives any ranked evidence; NDCG rewards rank quality. The candidate universe is the complete set of 3,039 live ESCO roles with the current role excluded, so these are unfiltered full-candidate results.`,
`Appendix guidance
TES combines IDF-weighted skill-gap magnitude, ISCO domain distance, lack of empirical support, and lack of transferable skills. Missing components are treated as unavailable and the remaining weights are renormalised. The current production values and week ranges are explicitly labelled heuristic because no validated calibration artifact is deployed.`,
`Appendix guidance
Use this slide if asked why link prediction did not improve the main ranker. AUC and average precision measure binary classification over sampled pairs, while Hits@K asks whether one true next role is ranked near the top among 3,039 candidates. The classifier is therefore used only as request-local, labelled missing-edge backfill and never persisted as observed graph evidence.`,
`Appendix guidance
Use this slide for the neural-ranking decision. Seed 41 was selected on validation from four completed seeds. Fusion weights were frozen before the test split was read. The test gain over the smoother was statistically clear, but absolute Hits@10 was 56.48 percent, below the user's 60–65 percent gate. The artifact therefore remains unpromoted and sequential ranking remains disabled.`,
`Appendix guidance
Use this slide for literature, ethics, or responsible-use questions. The system uses public, population-level occupational and trajectory data, stores no personal user profile beyond the active session, and presents transitions as descriptive rather than causal. Discuss German-market bias, incomplete taxonomy alignment, scraper stability, the absence of a user study, and the need for human judgement in high-stakes career decisions.`
];

const slides = [
  {
    html: doc(`
      <div class="slide">
        <div style="position:absolute;left:30pt;top:28pt;width:120pt;height:48pt"><img src="${LOGO.replace(/\\/g, '/')}" style="width:110pt;height:44pt;object-fit:contain"></div>
        <div style="position:absolute;left:30pt;top:105pt;width:430pt;height:145pt">
          <p style="margin:0 0 10pt 0;color:#${C.cyan};font-family:'Courier New',monospace;font-size:9pt;font-weight:bold;letter-spacing:1.2pt">MSC DATA SCIENCE &amp; ARTIFICIAL INTELLIGENCE · CST 4275</p>
          <h1 style="margin:0;color:#${C.text};font-size:31pt;line-height:1.02">Navigating Professional Trajectories</h1>
          <p style="margin:12pt 0 0 0;color:#${C.muted};font-size:15pt;line-height:1.25">A Graph-RAG and AI-Enhanced Knowledge Graph Recommendation Framework</p>
        </div>
        <div class="card" style="position:absolute;left:30pt;top:285pt;width:410pt;height:72pt;padding:14pt 16pt">
          <p style="margin:0;color:#${C.text};font-size:12pt;font-weight:bold">Marvis Stewart Rego · M01094296</p>
          <p style="margin:7pt 0 0 0;color:#${C.muted};font-size:10pt">Supervisor: Dr. Siddhaling Urolagin · Middlesex University Dubai</p>
        </div>
        <div style="position:absolute;left:520pt;top:334pt;width:170pt;height:20pt"><p style="margin:0;color:#718096;font-size:8pt;text-align:right">Thesis defence · October 2026</p></div>
      </div>`, `.slide{background:#${C.bg}}`),
    post: (pptx, slide) => {
      const points = [[6.65,0.80],[7.55,1.25],[8.55,1.80],[7.55,2.40],[8.55,3.15],[8.55,4.35],[9.25,2.55],[9.25,4.65]];
      const edges = [[0,1],[0,3],[1,2],[1,4],[3,4],[3,5],[2,6],[4,7],[5,7]];
      edges.forEach(([a,b]) => slide.addShape(pptx.ShapeType.line,{x:points[a][0],y:points[a][1],w:points[b][0]-points[a][0],h:points[b][1]-points[a][1],line:{color:C.border,width:1.2,transparency:15}}));
      points.forEach((p,i) => slide.addShape(pptx.ShapeType.ellipse,{x:p[0]-0.12,y:p[1]-0.12,w:0.24,h:0.24,fill:{color:i===6?C.red:C.cyan,transparency:i===6?0:10},line:{color:C.bg,transparency:100}}));
    }
  },
  {
    html: frame({chapter:'Chapter 1 · Introduction',title:'Career guidance ranks roles — but rarely explains the journey',number:2,progress:12.5,source:'Thesis Chapter 1 · Problem statement and objectives',body:`
      <div class="row" style="gap:12pt;height:156pt">
        <div class="card" style="width:212pt;padding:16pt"><h3>01 · Opaque</h3><h2 style="margin-top:8pt">A score without a reason</h2><p style="margin-top:10pt">Ranked titles offer little evidence for why a transition is plausible.</p></div>
        <div class="card" style="width:212pt;padding:16pt"><h3>02 · Static</h3><h2 style="margin-top:8pt">A gap without a pathway</h2><p style="margin-top:10pt">Skill lists rarely connect missing capabilities to effort or learning actions.</p></div>
        <div class="card" style="width:212pt;padding:16pt"><h3>03 · Ungrounded</h3><h2 style="margin-top:8pt">Similarity is not mobility</h2><p style="margin-top:10pt">Semantic closeness alone does not show how careers actually progress.</p></div>
      </div>
      <div class="cyan-card card" style="position:absolute;left:0;top:172pt;width:660pt;height:94pt;padding:14pt 18pt">
        <p style="font-size:14pt;color:#${C.text};font-weight:bold">Research aim</p>
        <p style="margin-top:6pt;font-size:11pt;color:#C6EAF7">Build and evaluate a transparent Graph-RAG system that grounds recommendations in occupational knowledge, empirical transitions, explicit skill gaps, and learning guidance.</p>
        <div class="row" style="gap:7pt;margin-top:11pt">
          ${['Enriched KG','Accessible ranking','Smoothed inference','Transition effort','Held-out evaluation'].map((x,i)=>`<div class="chip" style="width:119pt;height:20pt;padding:5pt"><p>${i+1}. ${x}</p></div>`).join('')}
        </div>
      </div>`})
  },
  {
    html: frame({chapter:'Chapter 2 · Literature review',title:'Four research streams. One unresolved integration gap.',number:3,progress:25,source:'35-source review · KG recommendation, career systems, occupational data, learning paths',extra:'.title{top:50pt;height:30pt}.title h1{font-size:22pt;line-height:1}',body:`
      <div class="row" style="gap:10pt;height:152pt">
        ${[
          ['KG recommenders','Multi-hop propagation','Mostly entertainment and commerce'],
          ['Career systems','Skill-aware job matching','Stops before actionable learning'],
          ['O*NET + ESCO','Structured occupations and skills','No observed mobility signal'],
          ['Learning paths','Courses linked to target skills','Static mappings, isolated systems']
        ].map((x,i)=>`<div class="card small" style="width:157pt;padding:13pt"><h3>0${i+1}</h3><h2 style="margin-top:6pt;font-size:14pt">${x[0]}</h2><p style="margin-top:8pt;color:#${C.text}">${x[1]}</p><p style="margin-top:6pt">${x[2]}</p></div>`).join('')}
      </div>
      <div class="red-card card" style="position:absolute;left:0;top:168pt;width:660pt;height:96pt;padding:14pt 18pt">
        <p style="font-size:9pt;color:#F3A3AA;font-family:'Courier New',monospace;font-weight:bold;letter-spacing:.7pt">RESEARCH GAP</p>
        <p style="margin-top:7pt;font-size:15pt;color:#${C.text};font-weight:bold">No reviewed system combined all seven capabilities in one deployed, quantitatively evaluated pipeline.</p>
        <p style="margin-top:8pt;font-size:10pt;color:#E4B9BD">Empirical transitions · skill-gap ranking · smoothed inference · TES · link prediction · faithfulness · provenance explanations</p>
      </div>`}),
    pre: null
  },
  {
    html: frame({chapter:'Chapter 3 · Requirements',title:'Requirements turn explainability into an engineering constraint',number:4,progress:37.5,source:'12 functional requirements · 8 non-functional requirements · 3 use cases',body:`
      <div class="row" style="gap:12pt;height:196pt">
        <div class="card" style="width:190pt;padding:14pt"><h3>Three users</h3>
          <div class="raised card" style="margin-top:10pt;padding:9pt"><p style="color:#${C.text};font-weight:bold">Student</p><p style="margin-top:3pt;font-size:9pt">First professional role</p></div>
          <div class="raised card" style="margin-top:7pt;padding:9pt"><p style="color:#${C.text};font-weight:bold">Professional</p><p style="margin-top:3pt;font-size:9pt">Evidence-backed transition</p></div>
          <div class="raised card" style="margin-top:7pt;padding:9pt"><p style="color:#${C.text};font-weight:bold">Explorer</p><p style="margin-top:3pt;font-size:9pt">Partial context and discovery</p></div>
        </div>
        <div class="card" style="width:245pt;padding:14pt"><h3>Must produce</h3>
          <p style="margin-top:11pt;color:#${C.text};font-size:12pt">Ranked roles with empirical evidence</p>
          <p style="margin-top:9pt;color:#${C.text};font-size:12pt">Role-specific skill gaps</p>
          <p style="margin-top:9pt;color:#${C.text};font-size:12pt">Learning resources and path data</p>
          <p style="margin-top:9pt;color:#${C.text};font-size:12pt">Conversation-aware partial handling</p>
          <p style="margin-top:9pt;color:#${C.text};font-size:12pt">Traceable explanations</p>
        </div>
        <div class="cyan-card card" style="width:201pt;padding:14pt"><h3 style="color:#9BE3FF">Quality contract</h3>
          <p style="margin-top:11pt;color:#${C.text};font-size:11.5pt"><b>Transparent</b> typed evidence</p>
          <p style="margin-top:9pt;color:#${C.text};font-size:11.5pt"><b>Private</b> session-only input</p>
          <p style="margin-top:9pt;color:#${C.text};font-size:11.5pt"><b>Responsive</b> under 60 seconds</p>
          <p style="margin-top:9pt;color:#${C.text};font-size:11.5pt"><b>Reliable</b> lock-protected loading</p>
          <p style="margin-top:9pt;color:#${C.text};font-size:11.5pt"><b>Leakage-safe</b> train-only evidence</p>
        </div>
      </div>
      <div class="chip" style="position:absolute;left:0;top:214pt;width:660pt;height:46pt;padding:11pt;border-color:#2A7896"><p style="font-size:11pt;color:#C6EAF7"><b>Architectural integrity:</b> the LLM receives structured traversal output — never the scoring function, rank vote, or graph controls.</p></div>`})
  },
  {
    html: frame({chapter:'Chapter 4 · Analysis and design',title:'A three-tier architecture keeps ranking deterministic',number:5,progress:50,source:'Validated build: 19,241 nodes · 240,906 relationships · 3,932 role vectors',body:`
      <div class="col" style="position:absolute;left:0;top:8pt;width:126pt;gap:10pt">
        <div class="cyan-card card" style="height:58pt;padding:12pt"><h3>Experience</h3><p style="margin-top:6pt;color:#${C.text};font-weight:bold">React SPA</p></div>
        <div class="card" style="height:58pt;padding:12pt"><h3>API</h3><p style="margin-top:6pt;color:#${C.text};font-weight:bold">Flask gateway</p></div>
        <div class="card small" style="height:84pt;padding:12pt"><h3>Response</h3><p style="margin-top:6pt">Roles · gaps · effort · provenance · courses</p></div>
      </div>
      <div class="card" style="position:absolute;left:162pt;top:0;width:288pt;height:236pt;padding:15pt">
        <h3>Deterministic inference tier</h3>
        <p style="margin-top:9pt;color:#${C.text};font-size:13pt;font-weight:bold">Hybrid retrieval → rerank → skill gap → TES → traversal</p>
        <div class="row" style="gap:8pt;margin-top:13pt">
          <div class="raised card small" style="width:122pt;height:74pt;padding:10pt"><p style="color:#${C.cyan};font-weight:bold">Classic pipeline</p><p style="margin-top:6pt">7 sequential stages</p></div>
          <div class="raised card small" style="width:122pt;height:74pt;padding:10pt"><p style="color:#${C.violet};font-weight:bold">Optional LangGraph</p><p style="margin-top:6pt">12-node typed state graph</p></div>
        </div>
        <div class="red-card card" style="margin-top:12pt;height:55pt;padding:10pt"><p style="color:#F4C1C5;font-size:10pt"><b>Trust boundary:</b> LLM interpretation and explanation cannot alter ranking, scoring, or traversal.</p></div>
      </div>
      <div class="col" style="position:absolute;left:486pt;top:0;width:174pt;gap:7pt">
        ${[
          ['Neo4j AuraDB','19,241 nodes · 240,906 rels',C.green],
          ['Qdrant Cloud','3,932 vectors · 3,072 dims',C.cyan],
          ['Azure OpenAI','intent · embedding · generation',C.violet],
          ['Cohere','rerank-v4.0-pro',C.amber]
        ].map(x=>`<div class="card" style="height:51pt;padding:9pt 11pt;border-left:4pt solid #${x[2]}"><p style="color:#${C.text};font-size:10.5pt;font-weight:bold">${x[0]}</p><p style="margin-top:4pt;font-size:8.5pt">${x[1]}</p></div>`).join('')}
      </div>`}),
    pre: (pptx, slide) => {
      const arrow=(x,y,w,h,color=C.border)=>slide.addShape(pptx.ShapeType.line,{x,y,w,h,line:{color,width:1.5,endArrowType:'triangle'}});
      arrow(2.17,1.92,0.50,0); arrow(2.17,2.86,0.50,0); arrow(6.67,1.73,0.50,0,C.green); arrow(6.67,2.45,0.50,0,C.cyan); arrow(6.67,3.18,0.50,0,C.violet); arrow(6.67,3.90,0.50,0,C.amber);
    }
  },
  {
    html: frame({chapter:'Chapter 5 · Implementation',title:'The implementation converts context into auditable guidance',number:6,progress:62.5,source:'Shared runtime components support classic and optional LangGraph orchestration',body:`
      <div class="row" style="gap:7pt;height:92pt;margin-top:4pt">
        ${[
          ['01','Route','context + intent'],['02','Retrieve','vector + graph'],['03','Rerank','Cohere + gaps'],['04','Traverse','typed evidence'],['05','Generate','grounded text'],['06','Learn','courses + plan'],['07','Assemble','structured UI']
        ].map(x=>`<div class="card" style="width:88pt;padding:10pt 8pt"><p style="color:#${C.cyan};font-family:'Courier New',monospace;font-size:8pt;font-weight:bold">${x[0]}</p><p style="margin-top:6pt;color:#${C.text};font-size:11pt;font-weight:bold">${x[1]}</p><p style="margin-top:5pt;font-size:8pt">${x[2]}</p></div>`).join('')}
      </div>
      <div class="card" style="margin-top:17pt;height:145pt;padding:14pt 15pt">
        <h3>Seven contributions — one evidence chain</h3>
        <div class="row" style="gap:7pt;margin-top:12pt;flex-wrap:wrap">
          ${[
            ['C1','Empirical transitions','18,907 train-only edges',C.green],
            ['C2','Skill-gap ranking','accessibility ordering',C.cyan],
            ['C3','Smoothed inference','coverage 0.7389 → 1.0',C.violet],
            ['C4','Transition effort','four-factor TES',C.amber],
            ['C5','Link prediction','labelled virtual backfill',C.coral],
            ['C6','Faithfulness','graph reachability score',C.cyan],
            ['C7','Provenance chains','typed human-readable path',C.green]
          ].map((x,i)=>`<div class="raised card" style="width:${i<4?'151':'202'}pt;height:47pt;padding:8pt 10pt;border-left:3pt solid #${x[3]}"><p style="color:#${C.text};font-size:9.5pt;font-weight:bold">${x[0]} · ${x[1]}</p><p style="margin-top:4pt;font-size:7.8pt">${x[2]}</p></div>`).join('')}
        </div>
      </div>`}),
    pre: null
  },
  {
    html: frame({chapter:'Chapter 6 · Testing and results',title:'Held-out results improve when career history is modelled',number:7,progress:75,source:'Karrierewege test · 3,039 candidates · current role excluded · no filtering',body:`
      <div class="col" style="position:absolute;left:0;top:0;width:184pt;gap:9pt">
        <div class="card" style="height:74pt;padding:12pt"><p class="metric" style="color:#${C.cyan}">150</p><p class="metric-label" style="margin-top:7pt">deterministic thesis tests</p></div>
        <div class="card" style="height:74pt;padding:12pt"><p style="font-size:9pt;color:#${C.muted}">EVALUATION CONTRACT</p><p style="margin-top:7pt;color:#${C.text};font-size:11pt"><b>Train</b> evidence → <b>validation</b> selection → <b>frozen test</b></p></div>
        <div class="green-card card" style="height:74pt;padding:12pt"><p class="metric" style="color:#${C.green}">1.000</p><p class="metric-label" style="margin-top:7pt">source-role coverage · deployed smoother</p></div>
      </div>
      <div class="card" style="position:absolute;left:202pt;top:0;width:458pt;height:246pt;padding:8pt"><div id="results-chart" class="placeholder" style="width:440pt;height:218pt"></div></div>
      <div class="red-card card" style="position:absolute;left:202pt;top:252pt;width:458pt;height:25pt;padding:6pt 10pt"><p style="font-size:8.5pt;color:#F4C1C5"><b>Offline only:</b> seed-41 Hits@10 = 0.564807; below the 60–65% promotion gate.</p></div>`}),
    post: (pptx, slide, placeholders) => {
      const p=placeholders.find(x=>x.id==='results-chart');
      slide.addChart(pptx.ChartType.bar,[
        {name:'Direct transitions',labels:['Hits@5','Hits@10','MRR'],values:[0.370239,0.501359,0.259056]},
        {name:'Embedding smoother · deployed',labels:['Hits@5','Hits@10','MRR'],values:[0.372273,0.505849,0.261805]},
        {name:'Second-order · offline',labels:['Hits@5','Hits@10','MRR'],values:[0.399681,0.529150,0.278393]},
        {name:'Causal Transformer · offline',labels:['Hits@5','Hits@10','MRR'],values:[0.435648,0.564807,0.313438]},
      ],{
        ...p,barDir:'col',grouping:'clustered',showTitle:false,showLegend:true,legendPos:'b',legendFontSize:8,
        showCatAxisTitle:true,catAxisTitle:'Metric',showValAxisTitle:true,valAxisTitle:'Score',
        valAxisMinVal:0,valAxisMaxVal:0.65,valAxisMajorUnit:0.1,showValue:true,showValueAsLabel:false,
        dataLabelPosition:'outEnd',dataLabelColor:C.text,dataLabelFormatCode:'0.000',dataLabelFormatString:'0.000',
        chartColors:['3A5875',C.cyan,C.amber,C.coral],showCatName:false,
        catAxisLabelColor:C.text,valAxisLabelColor:C.muted,catAxisTitleColor:C.muted,valAxisTitleColor:C.muted,
        showCatName:false,showSerName:false,showPercent:false,
        chartArea:{fill:{color:C.panel,transparency:100},line:{color:C.panel,transparency:100}},
        plotArea:{fill:{color:C.panel,transparency:100},line:{color:C.border,width:1}},
        showValue:true,showLegendKey:false,legendColor:C.text,
      });
    }
  },
  {
    html: frame({chapter:'Chapter 7 · Evaluation',title:'The system meets its objectives — within clear limits',number:8,progress:87.5,source:'Objectives, research questions, requirements, comparison, limitations, ethics',body:`
      <div class="row" style="gap:12pt;height:64pt">
        <div class="green-card card" style="width:160pt;padding:11pt 14pt"><p class="metric" style="color:#${C.green}">5 / 5</p><p class="metric-label" style="margin-top:5pt">project objectives met</p></div>
        <div class="cyan-card card" style="width:238pt;padding:11pt 14pt"><p class="metric" style="color:#${C.cyan}">7 / 7</p><p class="metric-label" style="margin-top:5pt">integrated capability dimensions</p></div>
        <div class="card" style="width:238pt;padding:11pt 14pt"><p class="metric" style="color:#${C.text}">5</p><p class="metric-label" style="margin-top:5pt">accessibility inversions corrected</p></div>
      </div>
      <div class="row" style="gap:10pt;margin-top:12pt;height:106pt">
        <div class="card small" style="width:213pt;padding:12pt"><h3>RQ1 · Transitions</h3><p style="margin-top:8pt;color:#${C.text}">Foundational ranking signal; removing traversal or transition evidence reduces current-pipeline Hits@K to zero.</p></div>
        <div class="card small" style="width:213pt;padding:12pt"><h3>RQ2 · Skill gaps</h3><p style="margin-top:8pt;color:#${C.text}">Changes ordering toward more accessible roles while retaining transition and semantic evidence.</p></div>
        <div class="card small" style="width:213pt;padding:12pt"><h3>RQ3 · Explainability</h3><p style="margin-top:8pt;color:#${C.text}">Typed graph paths and reachability checks make generated explanations auditable.</p></div>
      </div>
      <div class="red-card card" style="margin-top:12pt;height:77pt;padding:12pt 14pt"><h3 style="color:#F3A3AA">Limits that bound the claim</h3><div class="row" style="gap:18pt;margin-top:9pt"><p style="width:190pt;color:#F4C1C5;font-size:9.5pt">German observational trajectories may not generalise.</p><p style="width:190pt;color:#F4C1C5;font-size:9.5pt">No formal user study of relevance or trust.</p><p style="width:190pt;color:#F4C1C5;font-size:9.5pt">TES weights and week ranges remain heuristic.</p></div></div>`})
  },
  {
    html: frame({chapter:'Chapter 8 · Conclusions and future work',title:'The contribution is an evidence chain, not another chatbot',number:9,progress:100,source:'Production system: validated smoother · Offline research: second-order and causal sequence models',body:`
      <div class="row" style="gap:12pt;height:132pt">
        ${[
          ['01','Evidence','Observed trajectories become a measurable occupational ranking signal.',C.green],
          ['02','Actionability','Skill gaps and effort connect a target role to a learning plan.',C.cyan],
          ['03','Integrity','Typed provenance separates observed, inferred, and generated content.',C.violet]
        ].map(x=>`<div class="card" style="width:212pt;padding:14pt;border-top:4pt solid #${x[3]}"><p style="color:#${x[3]};font-family:'Courier New',monospace;font-size:9pt;font-weight:bold">${x[0]}</p><h2 style="margin-top:8pt">${x[1]}</h2><p style="margin-top:10pt">${x[2]}</p></div>`).join('')}
      </div>
      <div class="raised card" style="margin-top:12pt;height:49pt;padding:10pt 14pt"><p style="font-size:11pt;color:#${C.text}"><b>Production boundary:</b> embedding smoother deployed · sequence models offline · <span style="color:#${C.coral};font-weight:bold">SEQUENTIAL_RANKING_ENABLED=false</span></p></div>
      <div class="row" style="gap:7pt;margin-top:12pt">
        ${['User study','TES calibration','Cross-market data','Harder LP negatives','Admin tooling'].map((x,i)=>`<div class="chip" style="width:126pt;height:39pt;padding:9pt 6pt"><p style="color:#${i===0?C.cyan:C.text};font-size:8.5pt">${i+1}. ${x}</p></div>`).join('')}
      </div>`})
  },
  {
    html: frame({chapter:'Live product demonstration',title:'Live demo — from career context to an auditable path',number:10,progress:100,source:'Production preflight: /api/status must report ready=true before recording',body:`
      <div class="col" style="position:absolute;left:0;top:0;width:386pt;gap:10pt">
        <div class="green-card card" style="height:32pt;padding:7pt 10pt"><p style="font-size:9pt;color:#B9F4DC"><b>Preflight:</b> AuraDB · Qdrant · smoothing · link prediction loaded</p></div>
        <div class="card" style="height:181pt;padding:17pt"><h3>Prepared query</h3><p style="margin-top:14pt;color:#${C.text};font-size:15pt;line-height:1.35">“I am a software developer with 3 years experience using Python, Java, SQL, and Git. I want to move into data engineering or machine learning engineering.”</p></div>
        <div class="chip" style="height:34pt;padding:8pt"><p style="font-size:9pt;color:#${C.cyan}">Verified path: resolved role + skills · grounded response · live faithfulness check</p></div>
      </div>
      <div class="col" style="position:absolute;left:408pt;top:0;width:252pt;gap:8pt">
        ${[
          ['01','Submit context','Role · experience · owned skills · goal'],
          ['02','Inspect ranking','Direct transition · vector · graph evidence'],
          ['03','Open action layer','Skill gap · TES · readiness · learning plan'],
          ['04','Audit the answer','Provenance chain · faithfulness · courses']
        ].map(x=>`<div class="card" style="height:57pt;padding:9pt 11pt;border-left:3pt solid #${C.cyan}"><p style="color:#${C.cyan};font-family:'Courier New',monospace;font-size:8pt;font-weight:bold">${x[0]} · ${x[1]}</p><p style="margin-top:5pt;font-size:8.7pt">${x[2]}</p></div>`).join('')}
      </div>`})
  },
  {
    html: doc(`
      <div class="slide">
        <div style="position:absolute;left:48pt;top:55pt;width:120pt;height:12pt"><p style="margin:0;color:#${C.cyan};font-family:'Courier New',monospace;font-size:9pt;font-weight:bold;letter-spacing:1pt">THESIS DEFENCE</p></div>
        <div style="position:absolute;left:48pt;top:100pt;width:620pt;height:80pt"><h1 style="margin:0;color:#${C.text};font-size:54pt;line-height:1">Questions</h1></div>
        <div class="cyan-card card" style="position:absolute;left:48pt;top:208pt;width:620pt;height:82pt;padding:17pt 20pt"><p style="font-size:16pt;line-height:1.28;color:#${C.text};font-weight:bold">Career recommendations become useful when every ranked role is connected to observed transitions, explicit skill gaps, and traceable graph evidence.</p></div>
        <div style="position:absolute;left:48pt;top:326pt;width:620pt;height:28pt"><p style="margin:0;color:#${C.muted};font-size:10pt">Marvis Stewart Rego · MSc Data Science and Artificial Intelligence</p></div>
      </div>`),
    post: (pptx, slide) => {
      slide.addText('Live system: knowledge-graph-recommendation.vercel.app',{x:0.67,y:5.18,w:4.10,h:0.18,fontFace:'Courier New',fontSize:6.5,color:C.cyan,margin:0,hyperlink:{url:'https://knowledge-graph-recommendation.vercel.app/'}});
      slide.addText('Repository: github.com/marvisrego/KnowledgeGraph_Recommendation',{x:4.90,y:5.18,w:4.45,h:0.18,fontFace:'Courier New',fontSize:6.5,color:C.cyan,align:'right',margin:0,hyperlink:{url:'https://github.com/marvisrego/KnowledgeGraph_Recommendation'}});
    }
  },
  {
    html: frame({appendix:true,chapter:'Appendix',title:'Appendix A — Leakage-safe evaluation protocol',number:12,progress:100,source:'Shared policy: src/transition_policy.py · person-disjoint Karrierewege splits',body:`
      <div class="row" style="gap:22pt;margin-top:8pt;height:82pt">
        ${[
          ['TRAIN','Build edges + fit models','2.48M career steps',C.green],
          ['VALIDATION','Select configurations','No test inspection',C.amber],
          ['TEST','One frozen evaluation','Full candidate ranking',C.coral]
        ].map(x=>`<div class="card" style="width:205pt;padding:13pt;border-top:4pt solid #${x[3]}"><h3 style="color:#${x[3]}">${x[0]}</h3><p style="margin-top:7pt;color:#${C.text};font-weight:bold">${x[1]}</p><p style="margin-top:5pt;font-size:9pt">${x[2]}</p></div>`).join('')}
      </div>
      <div class="row" style="gap:12pt;margin-top:22pt;height:132pt">
        <div class="raised card" style="width:312pt;padding:15pt"><h3>Accepted as observed evidence only if</h3><p class="mono" style="margin-top:12pt;color:#${C.text};font-size:11pt">relation == "TRANSITIONS_TO"</p><p class="mono" style="margin-top:8pt;color:#${C.text};font-size:11pt">source == "karrierewege"</p><p class="mono" style="margin-top:8pt;color:#${C.text};font-size:11pt">split == "train"</p></div>
        <div class="card" style="width:336pt;padding:15pt"><h3>One predicate protects nine paths</h3><p style="margin-top:12pt;color:#${C.text};font-size:10.5pt;line-height:1.42">Smoothing · TES · candidate expansion · traversal · explanations · graph API · visualisation · link-prediction features · evaluation</p><p style="margin-top:12pt;color:#${C.cyan};font-size:10pt"><b>Inferred transitions remain request-local and labelled.</b></p></div>
      </div>`}),
    pre: (pptx, slide) => { [3.27,6.42].forEach(x=>slide.addShape(pptx.ShapeType.line,{x,y:2.12,w:0.28,h:0,line:{color:C.cyan,width:1.5,endArrowType:'triangle'}})); }
  },
  {
    html: frame({appendix:true,chapter:'Appendix',title:'Appendix B — Full ranking metrics and definitions',number:13,progress:100,source:'Frozen Karrierewege test · 122,918 prefixes for seed-41 model · 3,039 candidates',body:`
      <div class="card" style="position:absolute;left:0;top:0;width:474pt;height:228pt;padding:8pt"><div id="metric-table" class="placeholder" style="width:458pt;height:212pt"></div></div>
      <div class="col" style="position:absolute;left:492pt;top:0;width:168pt;gap:8pt">
        ${[
          ['Hits@K','True next role appears in the top K.'],['MRR','Reciprocal rank rewards earlier correct positions.'],['Coverage','Fraction of sources receiving ranked evidence.'],['NDCG@10','Discounted ranking quality within the top ten.']
        ].map(x=>`<div class="card small" style="height:52pt;padding:9pt"><p style="color:#${C.cyan};font-weight:bold">${x[0]}</p><p style="margin-top:4pt;font-size:8pt">${x[1]}</p></div>`).join('')}
      </div>
      <div class="chip" style="position:absolute;left:0;top:241pt;width:660pt;height:31pt;padding:7pt"><p style="font-size:8.5pt;color:#${C.text}">Unfiltered task: rank every live ESCO occupation; exclude only the current role.</p></div>`}),
    post: (pptx, slide, placeholders) => {
      const p=placeholders.find(x=>x.id==='metric-table');
      const head=(t)=>({text:t,options:{fill:{color:C.cyanSoft},color:C.text,bold:true,align:'center'}});
      const rows=[
        [head('Method'),head('H@1'),head('H@3'),head('H@5'),head('H@10'),head('MRR'),head('Coverage')],
        ['Direct', '0.147830','0.284979','0.370239','0.501359','0.259056','0.738878'],
        ['Smoother · deployed','0.148318','0.285776','0.372273','0.505849','0.261805','1.000000'],
        ['Second-order · offline','0.161823','0.312680','0.399681','0.529150','0.278393','1.000000'],
        ['Transformer · offline','0.194219','0.351234','0.435648','0.564807','0.313438','1.000000'],
      ];
      slide.addTable(rows,{...p,colW:[1.45,0.72,0.72,0.72,0.78,0.78,0.78],rowH:[0.42,0.43,0.43,0.43,0.43],fontFace:'Arial',fontSize:8.5,color:C.text,fill:{color:C.panel},border:{pt:1,color:C.border},margin:0.06,align:'center',valign:'middle',bold:false});
    }
  },
  {
    html: frame({appendix:true,chapter:'Appendix',title:'Appendix C — Transition Effort Score',number:14,progress:100,source:'TES is transparent and evidence-aware; deployed calibration basis remains heuristic',extra:'.title{top:50pt;height:30pt}.title h1{font-size:22pt;line-height:1}',body:`
      <div class="cyan-card card" style="height:66pt;padding:15pt;text-align:center"><p style="font-size:18pt;color:#${C.text};font-weight:bold">TES = 0.35·SGM + 0.15·DD + 0.25·(1−ES) + 0.25·(1−TF)</p></div>
      <div class="row" style="gap:10pt;margin-top:14pt;height:112pt">
        ${[
          ['35%','Skill-gap magnitude','IDF-weighted missing target skills',C.cyan],
          ['15%','Domain distance','Hierarchical ISCO separation',C.violet],
          ['25%','Empirical support','Direct or smoothed transition probability',C.green],
          ['25%','Transferability','IDF-weighted shared skills',C.amber]
        ].map(x=>`<div class="card" style="width:157pt;padding:12pt;border-top:4pt solid #${x[3]}"><p class="metric" style="font-size:20pt;color:#${x[3]}">${x[0]}</p><p style="margin-top:8pt;color:#${C.text};font-size:10pt;font-weight:bold">${x[1]}</p><p style="margin-top:6pt;font-size:8.5pt">${x[2]}</p></div>`).join('')}
      </div>
      <div class="row" style="gap:10pt;margin-top:14pt;height:65pt">
        <div class="green-card card" style="width:320pt;padding:12pt"><p style="font-size:10pt;color:#B9F4DC"><b>Missing evidence:</b> omit unavailable components and renormalise remaining weights.</p></div>
        <div class="red-card card" style="width:330pt;padding:12pt"><p style="font-size:10pt;color:#F4C1C5"><b>Limitation:</b> bands and week estimates are labelled heuristic until outcome calibration.</p></div>
      </div>`})
  },
  {
    html: frame({appendix:true,chapter:'Appendix',title:'Appendix D — AUC is not ranking quality',number:15,progress:100,source:'LightGBM classifier · 5-fold CV classification vs full-candidate held-out ranking',body:`
      <div class="card" style="position:absolute;left:0;top:0;width:318pt;height:222pt;padding:8pt"><h3 style="margin:4pt 8pt">Sampled-pair classification</h3><div id="class-chart" class="placeholder" style="margin-top:10pt;width:300pt;height:178pt"></div></div>
      <div class="card" style="position:absolute;left:342pt;top:0;width:318pt;height:222pt;padding:8pt"><h3 style="margin:4pt 8pt">3,039-candidate ranking</h3><div id="rank-chart" class="placeholder" style="margin-top:10pt;width:300pt;height:178pt"></div></div>
      <div class="amber-card card" style="position:absolute;left:0;top:234pt;width:660pt;height:39pt;padding:9pt 14pt"><p style="font-size:9.5pt;color:#FBE0AD"><b>Decision:</b> request-local, labelled coverage backfill — never an observed edge and never an equal rank vote.</p></div>`}),
    post: (pptx, slide, placeholders) => {
      const common={barDir:'col',showLegend:false,showTitle:false,showCatAxisTitle:true,catAxisTitle:'Metric',showValAxisTitle:true,valAxisTitle:'Score',valAxisMinVal:0,valAxisMaxVal:1.0,valAxisMajorUnit:0.2,showValue:true,dataLabelPosition:'outEnd',dataLabelColor:C.text,dataLabelFormatCode:'0.0000',catAxisLabelColor:C.text,valAxisLabelColor:C.muted,catAxisTitleColor:C.muted,valAxisTitleColor:C.muted,chartArea:{fill:{color:C.panel,transparency:100},line:{color:C.panel,transparency:100}},plotArea:{fill:{color:C.panel,transparency:100},line:{color:C.border,width:1}}};
      const pc=placeholders.find(x=>x.id==='class-chart');
      slide.addChart(pptx.ChartType.bar,[{name:'Classification',labels:['AUC','Avg. precision'],values:[0.9344,0.8186]}],{...pc,...common,chartColors:[C.violet]});
      const pr=placeholders.find(x=>x.id==='rank-chart');
      slide.addChart(pptx.ChartType.bar,[{name:'Ranking',labels:['Hits@5','Hits@10','MRR'],values:[0.0274,0.0447,0.0182]}],{...pr,...common,valAxisMaxVal:0.10,valAxisMajorUnit:0.02,chartColors:[C.amber]});
    }
  },
  {
    html: frame({appendix:true,chapter:'Appendix',title:'Appendix E — Seed 41 improved ranking, but did not clear the gate',number:16,progress:100,source:'Checksum-frozen validation selection · person-bootstrap confidence intervals',body:`
      <div class="row" style="gap:10pt;height:82pt">
        ${[
          ['0.313438','MRR','+0.051597 · CI [0.050245, 0.052923]',C.cyan],
          ['0.435648','Hits@5','+0.063367 vs smoother',C.green],
          ['0.564807','Hits@10','+0.058950 · CI [0.057016, 0.060774]',C.amber],
          ['1.000000','Coverage','122,918 prefixes · 3,039 candidates',C.violet]
        ].map(x=>`<div class="card" style="width:157pt;padding:11pt;border-top:4pt solid #${x[3]}"><p class="metric" style="font-size:20pt;color:#${x[3]}">${x[0]}</p><p style="margin-top:6pt;color:#${C.text};font-size:9pt;font-weight:bold">${x[1]}</p><p style="margin-top:4pt;font-size:7.5pt">${x[2]}</p></div>`).join('')}
      </div>
      <div class="row" style="gap:12pt;margin-top:15pt;height:151pt">
        <div class="card" style="width:320pt;padding:14pt"><h3>Selection integrity</h3><p style="margin-top:11pt;color:#${C.text};font-size:10.5pt">Four completed seeds: 17 · 29 · 41 · 53</p><p style="margin-top:8pt;color:#${C.text};font-size:10.5pt">Seed 41 selected on validation MRR → H@5 → H@10</p><p style="margin-top:8pt;color:#${C.text};font-size:10.5pt">Fusion manifest frozen before test evaluation</p><p style="margin-top:8pt;color:#${C.text};font-size:10.5pt">Person-bootstrap interval excludes zero</p></div>
        <div class="red-card card" style="width:328pt;padding:14pt"><h3 style="color:#F3A3AA">Promotion decision</h3><p style="margin-top:12pt;color:#${C.text};font-size:20pt;font-weight:bold">56.48% &lt; 60–65%</p><p style="margin-top:10pt;color:#F4C1C5;font-size:10pt">Statistically strong improvement, but below the absolute target.</p><p class="mono" style="margin-top:12pt;color:#${C.coral};font-size:10pt;font-weight:bold">SEQUENTIAL_RANKING_ENABLED=false</p></div>
      </div>`})
  },
  {
    html: frame({appendix:true,chapter:'Appendix',title:'Appendix F — References, ethics, and responsible use',number:17,progress:100,source:'Selected references from the final thesis bibliography',body:`
      <div class="row" style="gap:12pt;height:232pt">
        <div class="card small" style="width:408pt;padding:14pt"><h3>Selected foundations</h3>
          <p style="margin-top:10pt;color:#${C.text}">Edge et al. (2024) · GraphRAG</p>
          <p style="margin-top:7pt;color:#${C.text}">Lewis et al. (2020) · Retrieval-augmented generation</p>
          <p style="margin-top:7pt;color:#${C.text}">Chicaiza &amp; Valdiviezo-Diaz (2021) · KG recommendation survey</p>
          <p style="margin-top:7pt;color:#${C.text}">Gugnani et al. (2018) · Career path and skill graph</p>
          <p style="margin-top:7pt;color:#${C.text}">Striebel et al. (2026) · Career-oriented course KG</p>
          <p style="margin-top:7pt;color:#${C.text}">National Center for O*NET Development (2026) · O*NET 30.3</p>
          <p style="margin-top:7pt;color:#${C.text}">European Commission (2024) · ESCO v1.2</p>
          <p style="margin-top:7pt;color:#${C.text}">Ke et al. (2017) · LightGBM</p>
        </div>
        <div class="col" style="width:240pt;gap:10pt">
          <div class="green-card card" style="height:91pt;padding:13pt"><h3 style="color:#8FE8C4">Ethics screening</h3><p style="margin-top:9pt;color:#D6F5E9;font-size:9.5pt">Public, population-level data · no human participants · no persistent personal profile.</p></div>
          <div class="red-card card" style="height:131pt;padding:13pt"><h3 style="color:#F3A3AA">Responsible-use boundary</h3><p style="margin-top:9pt;color:#F4C1C5;font-size:9.5pt;line-height:1.38">Observational, not causal · German-market bias · incomplete alignment · scraper stability · no user study · human judgement remains essential.</p></div>
        </div>
      </div>
      <div class="chip" style="margin-top:12pt;height:31pt;padding:7pt"><p style="font-size:8.5pt;color:#${C.cyan}">The system supports career decisions; it does not predict or guarantee individual outcomes.</p></div>`})
  }
];

async function main() {
  const outputPath = process.env.PPTX_OUTPUT ? path.resolve(process.env.PPTX_OUTPUT) : OUTPUT;
  const slideLimit = process.env.SLIDE_LIMIT ? Number(process.env.SLIDE_LIMIT) : slides.length;
  const selectedSlides = slides.slice(0, slideLimit);
  fs.mkdirSync(SLIDES_DIR, { recursive: true });
  fs.mkdirSync(path.dirname(outputPath), { recursive: true });

  selectedSlides.forEach((s, i) => {
    const file = path.join(SLIDES_DIR, `slide-${String(i + 1).padStart(2, '0')}.html`);
    fs.writeFileSync(file, s.html, 'utf8');
    s.file = file;
  });

  const pptx = new pptxgen();
  pptx.layout = 'LAYOUT_16x9';
  pptx.author = 'Marvis Stewart Rego';
  pptx.company = 'Middlesex University Dubai';
  pptx.subject = 'MSc Data Science and Artificial Intelligence thesis defence';
  pptx.title = 'Navigating Professional Trajectories: A Graph-RAG and AI-Enhanced Knowledge Graph Recommendation Framework';
  pptx.lang = 'en-GB';
  pptx.theme = {
    headFontFace: 'Arial',
    bodyFontFace: 'Arial',
    lang: 'en-GB'
  };
  pptx.layout = 'LAYOUT_16x9';

  for (let i = 0; i < selectedSlides.length; i += 1) {
    const spec = selectedSlides[i];
    const slide = pptx.addSlide();
    slide.background = { color: C.bg };
    const originalAddImage = slide.addImage.bind(slide);
    slide.addImage = (options) => {
      const fixed = { ...options };
      if (typeof fixed.path === 'string' && /^\/[A-Za-z]:\//.test(fixed.path)) {
        fixed.path = fixed.path.slice(1);
      }
      return originalAddImage(fixed);
    };
    if (spec.pre && process.env.NO_PRE !== '1') spec.pre(pptx, slide);
    const { placeholders } = await html2pptx(spec.file, pptx, { slide, tmpDir: path.join(GENERATED, 'tmp') });
    if (spec.post && process.env.NO_POST !== '1') spec.post(pptx, slide, placeholders);
    if (process.env.NO_NOTES !== '1') slide.addNotes(notes[i]);
  }

  await pptx.writeFile({ fileName: outputPath });
  console.log(`Created ${outputPath}`);
  console.log(`Slides: ${selectedSlides.length}`);
}

main().catch((error) => {
  console.error(error.stack || error);
  process.exitCode = 1;
});
