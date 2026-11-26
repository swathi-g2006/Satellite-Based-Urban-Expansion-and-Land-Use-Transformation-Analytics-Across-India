from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

OUT = Path('deliverables'); OUT.mkdir(exist_ok=True)
PROJECT = 'Satellite Based Urban Expansion and Land Use Transformation Analytics Across India'

def start(kind, purpose):
    d=Document(); s=d.sections[0]
    s.top_margin=s.bottom_margin=Inches(.7); s.left_margin=s.right_margin=Inches(.8)
    normal=d.styles['Normal']; normal.font.name='Calibri'; normal.font.size=Pt(11)
    normal.paragraph_format.space_after=Pt(7)
    for name in ['Title','Subtitle','Heading 1','Heading 2']:
        d.styles[name].font.color.rgb=RGBColor(0,0,0)
    for style in d.styles:
        for border in list(style.element.iter(qn('w:pBdr'))):
            border.getparent().remove(border)
    d.styles['Title'].font.size=Pt(24); d.styles['Heading 1'].font.size=Pt(17)
    d.add_paragraph(kind, 'Title'); d.add_paragraph(PROJECT, 'Subtitle')
    d.add_paragraph('Version 1.0 | 22 November 2026 | Proposed baseline for stakeholder review')
    d.add_paragraph(purpose)
    return d

def h(d,title,text=None):
    d.add_heading(title,2)
    if text: d.add_paragraph(text)
def p(d,text): d.add_paragraph(text)
def bullets(d,items):
    for x in items:d.add_paragraph(x,'List Bullet')
def page(d,title):d.add_page_break();d.add_heading(title,1)
def table(d,headers,rows):
    t=d.add_table(rows=1,cols=len(headers));t.style='Table Grid'
    for c,txt in zip(t.rows[0].cells,headers):c.text=txt
    pr=t.rows[0]._tr.get_or_add_trPr(); repeat=OxmlElement('w:tblHeader');pr.append(repeat)
    for row in rows:
        for c,txt in zip(t.add_row().cells,row):c.text=str(txt)
    for i,r in enumerate(t.rows):
        for c in r.cells:
            for para in c.paragraphs:
                para.paragraph_format.space_after=Pt(5)
                para.paragraph_format.space_before=Pt(3)
                for run in para.runs:run.font.size=Pt(10);run.bold=(i==0)
            if i==0:
                shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'EDEDED');c._tc.get_or_add_tcPr().append(shade)
    d.add_paragraph()

brd=start('Business Requirements Document','This document defines the business case, scope, ownership and success measures for a satellite analytics platform that helps Indian planning teams understand urban expansion and land cover transitions. The proposed decision is to fund a bounded pilot before committing to national operations.')
h(brd,'1 Business problem','Planning teams need comparable evidence of where built-up areas expand, which land cover classes change, and how those changes vary across administrative areas. Inconsistent observation periods, boundaries and classification methods can make existing comparisons difficult to defend or reproduce.')
h(brd,'2 Desired business outcome','Provide repeatable, geographically referenced evidence for planning reviews, infrastructure prioritization and environmental monitoring. Every result must identify its observation window, source, method and uncertainty so a reviewer can judge whether it supports a decision.')
h(brd,'3 Proposed planning assumptions')
bullets(brd,['Pilot: five cities and their peri-urban surroundings, selected by the sponsor to represent different climate and development conditions. City names and boundary sources remain to be agreed.','Compare three benchmark years, provisionally 2016, 2020 and 2025, using comparable seasonal windows and a common analysis grid. Change the years if data feasibility requires it.','National coverage is the product direction. The pilot does not promise complete coverage of India or near real-time monitoring.','All numerical targets, staffing and timing in these documents are proposed planning values requiring validation and approval. No funding, stakeholder commitment or measured project result is implied.'])
h(brd,'4 Business users','Primary users are urban and regional planners, remote sensing analysts and planning reviewers. Program administrators manage access and releases. Researchers and policy teams consume approved maps, statistics and reports.')

page(brd,'Business scope and requirements')
h(brd,'5 Scope boundaries')
table(brd,['Pilot includes','Deferred or excluded'],[
('Approved city and peri-urban areas; historical comparisons','Full national production coverage'),
('Built-up extent, cover classes and transition matrices','Parcel ownership and automated planning enforcement'),
('Interactive maps, summary statistics and reproducible exports','Household monitoring or individual identification'),
('Independent accuracy assessment and human release review','Guaranteed cadastral precision or inferred legal land use'),
('Context overlays where rights and quality permit','Flood forecasting and causal attribution of development')])
h(brd,'6 Business requirements')
table(brd,['ID','Requirement','Priority'],[
('BR-01','Compare approved areas and periods using consistent definitions and boundaries.','Must'),
('BR-02','Quantify built-up extent, growth and land cover transitions.','Must'),
('BR-03','Expose data gaps, uncertainty and independent validation with each release.','Must'),
('BR-04','Enable planners to examine hotspots and produce evidence reports.','Must'),
('BR-05','Reproduce published outputs from versioned data and methods.','Must'),
('BR-06','Control access, publication and operational costs.','Must'),
('BR-07','Support repeatable onboarding of additional Indian regions.','Should'),
('BR-08','Add approved planning and environmental context overlays.','Should')])
p(brd,'Must requirements are pilot release gates. Should requirements may move to the next release if they threaten validation quality or pilot delivery. Any national expansion requires a separate readiness decision.')

page(brd,'Stakeholders and business process')
h(brd,'7 Ownership and responsibilities')
table(brd,['Role','Accountability'],[
('Executive sponsor','Approve funding, geography, objectives and expansion decision.'),
('Product owner','Prioritize scope, accept workflows and own benefit measurement.'),
('Remote sensing lead','Own taxonomy, preprocessing, models and validation protocol.'),
('GIS data steward','Approve boundaries, dataset rights and metadata quality.'),
('Engineering lead','Own delivery, security, deployment, reliability and costs.'),
('Planning reviewers','Validate usefulness, review interpretations and complete UAT.'),
('Independent validation reviewer','Assess reference labels, sampling and accuracy evidence.')])
h(brd,'8 Future business workflow')
bullets(brd,['The product owner approves an area, comparison years, seasonal window and intended planning question.','The analyst checks source availability and quality, processes imagery and produces candidate classifications and changes.','An independent reviewer evaluates accuracy and uncertainty. The analyst resolves quality issues or marks unsupported comparisons unavailable.','A designated publisher releases an immutable version with provenance and limitations. Planners explore the map and export decision evidence.','The product owner records usage and time saved, then prioritizes additional areas or improvements.'])
h(brd,'9 Decision boundaries','A detected change is a signal for review. The platform cannot establish whether a development is authorized, identify ownership or prove the cause of a transition. Land use labels such as residential or industrial require approved ancillary evidence; the default output is observable land cover.')

page(brd,'Benefits and success measures')
h(brd,'10 Proposed pilot measures')
table(brd,['Measure','Proposed acceptance target','Evidence owner'],[
('Analyst effort','At least 50% reduction in median hands-on time against the same manual task baseline.','Product owner'),
('Coverage','All five approved areas have three accepted epochs or an explicitly approved coverage exception.','GIS steward'),
('Classification quality','Overall accuracy at least 85%; built-up precision and recall each at least 85% on independent reference samples.','Validation reviewer'),
('Usable coverage','At least 90% of AOI is valid in each epoch and in the pairwise common footprint.','Remote sensing lead'),
('Traceability','Every released result has complete provenance and validation metadata.','Engineering lead'),
('User acceptance','At least four of five nominated planners complete core tasks without facilitation.','Product owner')])
p(brd,'Accuracy values are release targets, not current achievements. Report class-level performance and uncertainty even when aggregate targets pass. A failed gate requires correction, narrower supported scope, or documented sponsor acceptance of the exception; never silently relax the threshold.')
h(brd,'11 Benefit measurement','Before implementation, time a representative manual comparison and report task for each pilot city. During UAT, repeat the same task with comparable inputs and record hands-on and elapsed time separately. Record task completion, errors, usefulness ratings and export usage. Do not assign a monetary return until staff costs and operating costs are confirmed.')
h(brd,'12 Cost framework','Budget categories are imagery or processing service charges where applicable, compute, storage, map delivery, reference labeling, engineering, domain review, support and contingency. Free source imagery does not imply free processing. The sponsor must set a total pilot budget and a cost cap per city-epoch before bulk processing.')

page(brd,'Delivery dependencies and risks')
h(brd,'13 Indicative delivery plan')
table(brd,['Stage','Window from kickoff','Exit evidence'],[
('Discovery and data feasibility','Weeks 1 to 2','Approved cities, taxonomy, sources, reference plan and budget.'),
('Pipeline and evaluation prototype','Weeks 3 to 6','One city across three epochs; quality and cost evidence.'),
('Product and pilot processing','Weeks 7 to 10','Map, reports, permissions and all pilot candidate datasets.'),
('Validation and user acceptance','Weeks 11 to 12','Independent assessment, UAT and operational handover.'),
('Expansion assessment','After pilot acceptance','National scaling plan, cost model and funding decision.')])
p(brd,'This 12-week sequence assumes a staffed cross-functional team, timely reference data and approved infrastructure. Discovery must produce the committed estimate; the sequence is not a delivery promise.')
h(brd,'14 Main risks and responses')
table(brd,['Risk','Business impact','Response and owner'],[
('Cloud and seasonal differences','False growth or missing coverage','Matched seasons, clear masks and coverage gates; remote sensing lead.'),
('Bare soil confused with built-up','Misleading expansion totals','Independent samples and class diagnostics; validation reviewer.'),
('Boundary changes','Invalid area comparisons','Freeze boundary version for each comparison; GIS steward.'),
('Regional model drift','Uneven quality across India','Stratified validation and regional adaptation; remote sensing lead.'),
('Processing expense or quota limits','Delayed or unaffordable releases','Benchmark jobs and enforce budgets; engineering lead.'),
('Missing reference labels','Unverifiable outputs','Fund labeling before release; sponsor.')])

page(brd,'Governance and approval')
h(brd,'15 Dependencies and constraints','Delivery depends on accessible imagery, approved boundary datasets, documented dataset rights, independent validation labels, a processing environment and nominated reviewers. Any requirement for in-country hosting, external data sharing or provider procurement must be resolved during discovery before deployment.')
h(brd,'16 Change control','The product owner records each proposed change with business value, affected requirement IDs, costs, timing and quality implications. The sponsor approves changes to geography, funding, release gates and national rollout. Method or boundary changes create a new result version; published results remain reproducible.')
h(brd,'17 Business acceptance gates')
bullets(brd,['The sponsor approves pilot scope, funding and ownership.','The data steward approves source rights, boundary versions and permitted sharing.','The validation reviewer accepts the independent assessment or documents unresolved exceptions.','Planning reviewers accept the core comparison and reporting workflows.','Engineering completes recovery, access-control, cost and handover checks.','The product owner approves the release and records outstanding issues and accountable owners.'])
h(brd,'18 Decisions required before implementation')
table(brd,['Decision','Decision owner'],[
('Pilot cities, peri-urban extent and benchmark years','Sponsor and product owner'),
('Reference label source, sample design and labeling budget','Remote sensing lead and validation reviewer'),
('Processing provider, hosting location and procurement','Engineering lead and sponsor'),
('Total pilot budget, staffing and support model','Sponsor'),
('Class taxonomy, coverage thresholds and quality gates','Product owner and validation reviewer')])
h(brd,'19 Approval record','Business sponsor: __________________  Date: __________\nProduct owner: _____________________  Date: __________\nRemote sensing lead: _______________  Date: __________\nEngineering lead: __________________  Date: __________')
brd.save(OUT/'BRD_Urban_Expansion_India.docx')

prd=start('Product Requirements Document','This document defines the pilot product behavior, data contracts, analytics methods, quality gates and release criteria. It translates business requirements BR-01 to BR-08 into testable product requirements for a map-based urban expansion and land cover analytics platform.')
h(prd,'1 Product objective','Allow a planner to select an approved Indian study area and two observation epochs, inspect comparable land cover and built-up growth, understand uncertainty, and export a reproducible evidence package. An analyst must be able to create, validate and publish those results without obscuring invalid observations.')
h(prd,'2 Product baseline','The proposed MVP covers five sponsor-approved cities with peri-urban areas and three benchmark epochs provisionally set to 2016, 2020 and 2025. Use an annual release cycle with comparable seasonal composites. Historical coverage and exact windows are subject to feasibility. On-demand processing is asynchronous; the interactive dashboard primarily serves precomputed approved results.')
h(prd,'3 Personas and principal tasks')
table(prd,['Persona','Core task','Completion evidence'],[
('Planner','Compare two epochs and locate growth concentrations.','Map and metrics identify the same area and release.'),
('Analyst','Run classifications and diagnose questionable transitions.','Versioned candidate and quality report created.'),
('Reviewer','Assess independent accuracy and approve publication.','Recorded decision with quality evidence.'),
('Administrator','Manage users, quotas and failed jobs.','Permission changes and operations are auditable.')])
h(prd,'4 Product exclusions','Exclude individual or household identification, parcel ownership decisions, automated legal enforcement, predictions of future urban growth, live imagery feeds and unsupported residential or industrial labels. Radar fusion and additional land use overlays are later options, not MVP dependencies.')

page(prd,'User experience and functional requirements')
h(prd,'5 Main user journey','Sign in, choose a study area, select compatible epochs, inspect a synchronized before-and-after map, select a class transition, review statistics and confidence notes, and export a report. Show release version, source window, boundary and valid coverage throughout the journey.')
table(prd,['ID and priority','Required behavior','Acceptance evidence'],[
('FR-01 Must','Select approved AOI and boundary version; analyst may submit GeoJSON.','Invalid geometry, unsupported CRS and oversize AOIs fail with actionable messages.'),
('FR-02 Must','Choose epochs and show compatibility checks.','Disallowed season, grid or taxonomy comparisons are blocked with a reason.'),
('FR-03 Must','Provide synchronized map, legend, opacity, class filters and pixel inspection.','A selected location reports class, epoch, source and quality flags.'),
('FR-04 Must','Show built-up area, gain, loss, net change and transition matrix.','Values match a reviewed fixture and exported statistics.'),
('FR-05 Must','Show valid footprint, gaps and validation report.','No-data is visually distinct and never counted as a cover class.'),
('FR-06 Must','Export CSV, GeoTIFF, GeoJSON where applicable and a PDF summary.','Each package includes release ID, metadata and limitations.'),
('FR-07 Must','Create, monitor, retry and cancel background jobs.','Retries cannot publish duplicates; cancellation preserves an audit event.'),
('FR-08 Must','Require review before publishing immutable releases.','Planner cannot see drafts; rejected candidates retain review reasons.'),
('FR-09 Must','Enforce role and AOI access on APIs and downloads.','Unauthorized object IDs and signed links cannot bypass access checks.'),
('FR-10 Should','Rank coarse growth hotspots and add approved context overlays.','Method, aggregation size and overlay source are visible.')])

page(prd,'Data and geospatial requirements')
h(prd,'6 Source strategy','Candidate imagery includes Landsat Collection 2 Level-2 surface reflectance for historical analysis and Sentinel-2 surface reflectance for recent detail. USGS specifies 30 m Landsat surface reflectance. Sentinel-2 bands have different native resolutions of 10, 20 and 60 m. Source details appear in section 19. Provider selection and processing access are discovery decisions.')
h(prd,'7 Comparability contract')
bullets(prd,['DR-01 Must: use a common 30 m grid for cross-epoch headline metrics. A separate Sentinel-2 detail layer may be supplied but must not be substituted into the historical series. Resampling does not create additional spatial detail.','DR-02 Must: fix a season window per AOI across epochs. Record actual acquisition dates and composite coverage. Missing years remain unavailable unless an explicitly labeled alternative window is approved.','DR-03 Must: apply source-specific scaling and QA masks for cloud, shadow, saturation and other invalid observations. Track valid-observation counts; require at least three valid observations per composite pixel as an initial configurable proposal.','DR-04 Must: use the same approved AOI boundary and class taxonomy for each comparison. Record boundary source, version and CRS. Use an appropriate equal-area calculation or geodesic pixel areas; never calculate areas directly from web map pixels.','DR-05 Must: compute transitions only over the pairwise common valid footprint. Require at least 90% valid AOI coverage per epoch and per pair for unqualified headline publication. Otherwise mark the result incomplete and require reviewer disposition.'])
h(prd,'8 Proposed observable classes','Use built-up surfaces, cropland, woody vegetation, other vegetation, water and bare ground. Maintain explicit definitions and sample examples for each class. Snow or ice and unresolved classes must be added where relevant before geographic expansion. No-data and low-confidence flags are separate from thematic classes. Cropland and other vegetation require seasonal evidence and independent validation.')
h(prd,'9 Ancillary layers','Administrative boundaries and planning or environmental context layers require source attribution, version dates, permissions and documented suitability. A context overlay is not ground truth. Any land use interpretation must identify its supporting records separately from observed cover.')

page(prd,'Analytics and validation')
h(prd,'10 Required computations','AR-01 Must: calculate class area as the sum of valid pixel areas. Calculate built-up gain from non-built-up to built-up, loss from built-up to non-built-up, and net change as gain minus loss on the same common valid footprint. A transition matrix stores area from every initial class to every final class; its total must equal the common valid area within numeric tolerance.')
p(prd,'AR-02 Must: percentage growth = 100 x (B2 - B1) / B1. Annualized growth = 100 x ((B2 / B1)^(1 / years) - 1). B1 and B2 must share the common valid footprint. If B1 is zero, report percentage rates as undefined and retain absolute change. Missing data must not become zero change.')
p(prd,'AR-03 Must: report gross conversion from cropland, vegetation, water and bare ground to built-up separately. Retain apparent built-up loss for review rather than forcing monotonic expansion. Any minimum mapping unit or smoothing must be versioned and applied consistently; preserve unsmoothed analytical totals separately.')
h(prd,'11 Classification and reference evidence','AR-04 Must: begin with a documented supervised baseline such as a tree-based classifier, and compare alternatives only where they improve independent performance. Record features, training data version, parameters and random seed. Partition training and test data by spatial blocks and reserve independent assessment samples; random adjacent pixel splits alone are insufficient.')
p(prd,'AR-05 Must: use a preregistered stratified probability sample across cities, epochs, classes and change categories. A proposed initial floor is 50 independent reference units per evaluated class per city-epoch, with final sample sizes based on precision and prevalence. Rare change strata need deliberate allocation. Record reference dates, label evidence, interpreter agreement and adjudication. Do not use the same labels for tuning and final assessment.')
h(prd,'12 Publication gates','Overall classification accuracy must reach 85%, and built-up precision and recall must each reach 85%, for each released city-epoch. Built-up gain precision and recall must each reach 80% for each released comparison. Report confusion matrices, class-level metrics, sample counts and 95% intervals. Use sampling weights and report area-adjusted estimates and uncertainty where supported by the design. Model scores are not calibrated probabilities unless calibration is verified.')
p(prd,'Failure requires rework, restriction of supported outputs, or a recorded exception approved by the product owner and validation reviewer. Display exceptions beside the relevant metrics. Aggregate pilot accuracy cannot conceal a failed city or epoch.')

page(prd,'System behavior and data contracts')
h(prd,'13 Logical architecture','Imagery catalog and boundary registry feed an orchestrated preprocessing pipeline. Feature generation and classification create candidate rasters. A validation service produces assessment artifacts. Approved releases populate object storage, a spatial metadata database and map tile services. The web client and authenticated APIs retrieve approved maps, statistics and exports. Keep compute separate from interactive serving.')
h(prd,'14 Core entities')
table(prd,['Entity','Minimum fields'],[
('Study area','AOI ID, name, geometry, boundary source and version, area, CRS.'),
('Observation epoch','Epoch ID, nominal year, seasonal window, actual dates, sources, coverage.'),
('Processing run','Run ID, inputs, grid, masks, model and code versions, parameters, cost, status.'),
('Classification','Run ID, taxonomy, raster URI, pixel size, nodata value, quality flags.'),
('Comparison','Pair of epochs, common footprint, transition matrix, gain, loss, net, rate fields.'),
('Validation','Reference version, sample design, confusion matrix, intervals, review decision.'),
('Release','Release ID, checksums, artifact links, approval, timestamp, superseded release ID.')])
h(prd,'15 Job and release lifecycle','Job states are queued, running, succeeded, failed and cancelled. Candidates become ready for review only after required outputs exist and automated checks pass. Review states are pending, rejected and approved. Publication requires an approved candidate and publisher permission. Failed steps expose a safe error summary and retry path; checkpoint by tile and use idempotency keys. A retry creates a linked attempt rather than overwriting provenance.')
h(prd,'16 Interface contract','Provide authenticated operations to list AOIs and releases, request a run, inspect job status, fetch release metadata and statistics, and request exports. Validate date ordering, area limits and release compatibility server-side. Return explicit error codes, request IDs and units. Export CSV uses stable field names and km2 units; GeoTIFF includes CRS, grid and nodata; GeoJSON follows WGS84 coordinates and carries source release IDs.')

page(prd,'Nonfunctional requirements and operations')
table(prd,['ID','Proposed requirement','Verification'],[
('NFR-01','95th percentile dashboard startup within 5 seconds; cached metrics within 2 seconds.','Test 20 concurrent sessions on a 20 Mbps connection using approved pilot data.'),
('NFR-02','For a 10,000 km2 AOI, one-epoch processing within 6 hours excluding queue and source outages.','Benchmark fixed worker profile in discovery; agree revised limit before pilot commitment.'),
('NFR-03','99.5% monthly availability for interactive services after pilot acceptance.','Monitor successful requests; record planned maintenance and external failures separately.'),
('NFR-04','Encrypted transport and storage; role access on all protected endpoints.','Security review, cross-role tests, dependency scan and secret handling review.'),
('NFR-05','Recover metadata within 24 hours with at most 24 hours of metadata loss.','Restore backup in a test environment; published artifacts must be versioned and recoverable.'),
('NFR-06','Keyboard access, readable contrast and non-color-only class cues.','Review against WCAG 2.2 AA criteria for core workflows, including tabular map alternatives.'),
('NFR-07','No unbounded AOI or export jobs; per-user and project cost limits.','Requests beyond configured limits are rejected or queued for authorized adjustment.')])
h(prd,'17 Operational controls','Record job completion rates, queue time, per-city costs, source failures, invalid coverage, model quality and map errors. Alert the operator on repeated failure or budget thresholds. Retain failed-job diagnostics without exposing credentials. Require an owner, runbook and rollback process before pilot handover.')
p(prd,'Proposed retention: published release artifacts and provenance for five years, audit events for one year, and temporary processing artifacts for 30 days after release. Confirm retention and hosting requirements during discovery. Remove unneeded personal information; store only account details required for access and audit. Published aggregates must not expose restricted overlays.')
h(prd,'18 Security and release permissions','Planner can read permitted published data; analyst can create drafts; reviewer can accept or reject; publisher can release approved candidates; administrator manages access and quotas. Separate review from authorship where staffing permits. Record role changes, exports, approvals and publication events. Expiring download links must be scoped to the requester or authorized audience.')

page(prd,'Acceptance tests and traceability')
table(prd,['Test','Expected result','Requirements'],[
('AT-01 Same AOI and epochs','UI and CSV totals match within 0.01 km2 rounding; report identifies boundary and release.','FR-01 to FR-04; DR-04'),
('AT-02 Synthetic transition fixture','For 100 equal-area pixels with 20 initial built-up, gain 10 and loss 2, final built-up is 28 and net is 8 pixel areas.','AR-01; AR-02'),
('AT-03 Masked coverage','Cloud gaps stay no-data; matrix total equals common valid area; below-threshold release is flagged.','FR-05; DR-03 to DR-05'),
('AT-04 Invalid comparison','Different grid, taxonomy or unapproved season is blocked before totals are served.','FR-02; DR-01; DR-02'),
('AT-05 Independent quality gate','Failed city-epoch or gain detection gate prevents ordinary publication.','AR-04; AR-05; section 12'),
('AT-06 Reproduction','Pinned inputs and method recreate class statistics and rasters within documented deterministic tolerance.','FR-08; section 14'),
('AT-07 Access and job failure','Planner cannot access drafts; retry and cancellation retain history without duplicate release.','FR-07 to FR-09'),
('AT-08 Export package','Files open in a GIS client; units, grid, nodata, dates and provenance match the UI.','FR-06; section 16')])
h(prd,'Business to product mapping')
table(prd,['Business requirement','Product coverage'],[
('BR-01 Comparable areas and periods','FR-01, FR-02, DR-01 to DR-05'),
('BR-02 Growth and transitions','FR-04, AR-01 to AR-03'),
('BR-03 Quality and uncertainty','FR-05, AR-04, AR-05, section 12'),
('BR-04 Planning evidence','FR-03, FR-06, FR-10'),
('BR-05 Reproducibility','FR-08, sections 14 to 16'),
('BR-06 Access and costs','FR-09, NFR-04, NFR-07'),
('BR-07 Geographic expansion','DR-01 to DR-05, NFR-02, regional validation'),
('BR-08 Context overlays','FR-10, section 9')])

page(prd,'Release plan and reference material')
h(prd,'Definition of done')
bullets(prd,['All Must requirements pass their acceptance checks, with exceptions explicitly approved and visible.','Each pilot area has accepted epoch classifications and comparison products, or an approved, clearly disclosed scope exception.','Independent validation, UAT, access checks, performance benchmark and restore exercise are complete.','Source rights, hosting, retention, cost limits and support ownership are recorded.','User guidance explains class definitions, uncertainty, no-data and interpretation limits; operations documentation supports reruns and rollback.'])
h(prd,'Release sequence','Discovery establishes approved scope, data feasibility and baseline costs. A one-city prototype proves comparability and independent quality before scaling to five cities. The pilot then adds the planner dashboard, exports, review workflow and operational checks. National rollout requires regionally representative validation, capacity and cost benchmarks, boundary governance and a separate sponsor decision.')
h(prd,'Open product decisions','Confirm cities and benchmark years; seasonal windows; class taxonomy; labeling and adjudication protocol; minimum mapping unit; processing provider; AOI limits; permitted overlays; hosting and retention; named reviewers; budgets and committed delivery dates. Each decision must have an owner and be resolved before its dependent work is committed.')
h(prd,'19 Technical source references')
p(prd,'References checked on 22 November 2026. These establish candidate sensor characteristics, not project quality or provider availability guarantees.')
p(prd,'US Geological Survey. Landsat Collection 2 Surface Reflectance. Describes 30 m surface reflectance products and processing context.\nhttps://www.usgs.gov/landsat-missions/landsat-collection-2-surface-reflectance')
p(prd,'Copernicus Data Space Ecosystem. Sentinel 2 collection. Describes the mission and native band resolutions.\nhttps://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2')
p(prd,'Copernicus Data Space Ecosystem. Sentinel 2 documentation. Describes products, grids and band-dependent sampling.\nhttps://documentation.dataspace.copernicus.eu/Data/Sentinel2.html')
h(prd,'20 Terms','AOI: area of interest. Epoch: defined observation period rather than an assumed exact date. Built-up: remotely observed constructed or impervious surfaces according to the approved taxonomy. Land cover: observable surface category. Land use: human purpose requiring supporting evidence. UAT: user acceptance testing. Common valid footprint: locations with valid observations in both compared epochs.')
prd.save(OUT/'PRD_Urban_Expansion_India.docx')
print('Created BRD and PRD')
