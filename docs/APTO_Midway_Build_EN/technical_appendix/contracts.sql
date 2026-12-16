-- APTO Technology Investment Studio. Logical schema for SQLite >= 3.37.
-- Apply to a fresh test database. Enable foreign_keys on EVERY connection.
-- STRICT types and triggers are SQLite guards. Reimplement these checks in
-- batch validation if analytical tables move to Parquet or DuckDB.
-- UTC calendar dates use YYYY-MM-DD. SHA strings below are lowercase SHA-256.
-- Curated inputs represent an immutable release. The production writer must
-- enforce append-only snapshots, evidence, event definitions and raw responses.
-- No credentials, restricted original text or full provider payloads belong here.

PRAGMA foreign_keys = ON;

CREATE TABLE snapshot (
    snapshot_id TEXT PRIMARY KEY,
    available_on TEXT NOT NULL CHECK (date(available_on,'+0 days') IS available_on),
    source_version TEXT NOT NULL,                -- catalogue and trade vintages
    basket_version TEXT NOT NULL,                -- exact eligible HS list
    manifest_sha256 TEXT UNIQUE NOT NULL
      CHECK (length(manifest_sha256)=64 AND manifest_sha256 NOT GLOB '*[^0-9a-f]*'),
    validation TEXT NOT NULL CHECK (validation IN ('pending','passed','failed'))
) STRICT;

-- A row describes a reported flow, not a domestic production quantity.
-- BACI values in thousands are converted once upstream. RCA uses total trade.
CREATE TABLE country_product_year (
    snapshot_id TEXT NOT NULL REFERENCES snapshot,
    iso3 TEXT NOT NULL CHECK (iso3 GLOB '[A-Z][A-Z][A-Z]'),
    hs_rev TEXT NOT NULL,
    hs6 TEXT NOT NULL CHECK (length(hs6)=6 AND hs6 NOT GLOB '*[^0-9]*'),
    year INTEGER NOT NULL CHECK (year BETWEEN 1900 AND 2200),
    flow TEXT NOT NULL CHECK (flow IN ('export','import')),
    value_usd REAL CHECK (value_usd >= 0),
    rca REAL CHECK (rca >= 0),
    observed INTEGER NOT NULL CHECK (observed IN (0,1)),
    density REAL CHECK (density BETWEEN 0 AND 1),
    pci REAL,
    CHECK ((observed=0 AND value_usd IS NULL AND rca IS NULL)
           OR (observed=1 AND value_usd IS NOT NULL)),
    PRIMARY KEY (snapshot_id,iso3,hs_rev,hs6,year,flow)
) STRICT;

-- Only eligible country-good rows enter model_m. Require audited eligibility
-- and the exact event clock before loading. Probabilities are unconditional.
CREATE TABLE model_m (
    snapshot_id TEXT NOT NULL,
    iso3 TEXT NOT NULL, hs_rev TEXT NOT NULL, hs6 TEXT NOT NULL,
    year INTEGER NOT NULL,                         -- baseline year
    flow TEXT NOT NULL DEFAULT 'export' CHECK (flow='export'),
    model_version TEXT NOT NULL,
    p_none REAL NOT NULL CHECK (p_none BETWEEN 0 AND 1),
    p_entry_only REAL NOT NULL CHECK (p_entry_only BETWEEN 0 AND 1),
    p_sustained REAL NOT NULL CHECK (p_sustained BETWEEN 0 AND 1),
    CHECK (abs(p_none+p_entry_only+p_sustained-1.0) < 0.000001),
    PRIMARY KEY (snapshot_id,iso3,hs_rev,hs6,year,model_version),
    FOREIGN KEY (snapshot_id,iso3,hs_rev,hs6,year,flow)
      REFERENCES country_product_year (snapshot_id,iso3,hs_rev,hs6,year,flow)
) STRICT;

-- capability_id must encode subcategory, attribute, unit, direction and rule.
-- Replication panel only. For higher/lower use running max P99 / min P01.
-- Validate >=8 retained years and direction-adjusted log10 differences upstream.
-- Keep first observation and unusable periods unscored. A missing year is not 0.
CREATE TABLE capability_year (
    snapshot_id TEXT NOT NULL REFERENCES snapshot,
    capability_id TEXT NOT NULL, year INTEGER NOT NULL,
    subcategory TEXT NOT NULL, attribute TEXT NOT NULL, unit TEXT NOT NULL,
    direction TEXT NOT NULL CHECK (direction IN ('higher','lower')),
    n_positive INTEGER NOT NULL CHECK (n_positive >= 40),
    frontier REAL NOT NULL CHECK (frontier > 0),
    prior_year INTEGER, gain_log10 REAL, jump INTEGER,
    CHECK ((prior_year IS NULL AND gain_log10 IS NULL AND jump IS NULL)
      OR (prior_year IS NOT NULL AND prior_year < year AND gain_log10 IS NOT NULL
          AND gain_log10 >= 0 AND jump IS NOT NULL AND jump=(gain_log10>0.10))),
    PRIMARY KEY (snapshot_id,capability_id,year),
    FOREIGN KEY (snapshot_id,capability_id,prior_year)
      REFERENCES capability_year(snapshot_id,capability_id,year)
) STRICT;

-- Many-to-many. Use only dated, reviewed direct links for attribution and
-- never count joined catalogue rows as trade goods. HS revisions stay explicit.
CREATE TABLE product_crosswalk (
    snapshot_id TEXT NOT NULL REFERENCES snapshot,
    hs_rev TEXT NOT NULL, hs6 TEXT NOT NULL CHECK (length(hs6)=6 AND hs6 NOT GLOB '*[^0-9]*'),
    namespace TEXT NOT NULL, entity_id TEXT NOT NULL,
    relation TEXT NOT NULL CHECK (relation IN ('direct','complement','candidate')),
    valid_from INTEGER NOT NULL, valid_to INTEGER CHECK (valid_to >= valid_from),
    source_ref TEXT NOT NULL, method TEXT NOT NULL,
    review_status TEXT NOT NULL CHECK (review_status IN ('pending','approved','rejected')),
    PRIMARY KEY (snapshot_id,hs_rev,hs6,namespace,entity_id,relation,valid_from)
) STRICT;

CREATE TABLE evidence (
    snapshot_id TEXT NOT NULL REFERENCES snapshot,
    evidence_id TEXT NOT NULL, entity_ref TEXT NOT NULL,
    layer TEXT NOT NULL CHECK (layer IN ('trade','frontier','research')),
    available_on TEXT CHECK (date(available_on,'+0 days') IS available_on),
    source_ref TEXT NOT NULL, summary TEXT NOT NULL, limitation TEXT NOT NULL,
    share TEXT NOT NULL DEFAULT 'review'
      CHECK (share IN ('review','private','approved','public')),
    PRIMARY KEY (snapshot_id,evidence_id)
) STRICT;

-- A scenario records assumptions only. Check membership, planned allocations,
-- distinct cohorts, available candidates and budget totals in the application.
CREATE TABLE scenario (
    snapshot_id TEXT NOT NULL REFERENCES snapshot, scenario_id TEXT NOT NULL,
    iso3 TEXT NOT NULL, rival_iso3 TEXT NOT NULL CHECK (iso3<>rival_iso3),
    baseline_year INTEGER NOT NULL, horizon INTEGER NOT NULL CHECK (horizon>baseline_year),
    budget_usd INTEGER NOT NULL CHECK (budget_usd>=0),
    assumptions_ref TEXT NOT NULL,
    PRIMARY KEY (snapshot_id,scenario_id)
) STRICT;
CREATE TABLE scenario_item (
    snapshot_id TEXT NOT NULL, scenario_id TEXT NOT NULL,
    hs_rev TEXT NOT NULL, hs6 TEXT NOT NULL CHECK (length(hs6)=6 AND hs6 NOT GLOB '*[^0-9]*'),
    action TEXT NOT NULL CHECK (action IN ('extra_entry','prevented_exit')),
    PRIMARY KEY (snapshot_id,scenario_id,hs_rev,hs6),
    FOREIGN KEY (snapshot_id,scenario_id) REFERENCES scenario
) STRICT;

-- event_id identifies a common resolvable question across experiment arms.
-- subject_ref is a versioned public identifier (e.g. country/HS or capability).
-- target_end is the event deadline. resolve_after may follow data publication.
CREATE TABLE event (
    event_id TEXT PRIMARY KEY, snapshot_id TEXT NOT NULL REFERENCES snapshot,
    kind TEXT NOT NULL CHECK (kind IN ('national','model_m','jump','milestone','conditional')),
    subject_ref TEXT NOT NULL, rule_version TEXT NOT NULL, scenario_id TEXT,
    question TEXT NOT NULL, resolution_criteria TEXT NOT NULL,
    cutoff TEXT NOT NULL CHECK (date(cutoff,'+0 days') IS cutoff),
    target_end TEXT NOT NULL CHECK (date(target_end,'+0 days') IS target_end AND target_end>cutoff),
    resolve_after TEXT NOT NULL CHECK (date(resolve_after,'+0 days') IS resolve_after AND resolve_after>=target_end),
    CHECK ((kind='conditional') = (scenario_id IS NOT NULL)),
    UNIQUE (event_id,snapshot_id),
    FOREIGN KEY (snapshot_id,scenario_id) REFERENCES scenario
) STRICT;

-- Only independent runs get new IDs. Retries update the same row using the
-- same body and idempotency key. Never reuse a provider question across arms.
-- P0 = question only, P1 = baseline context, P2 = same baseline plus research.
-- M and H represent local matching trade and frontier history predictions.
CREATE TABLE run (
    run_id TEXT PRIMARY KEY,
    event_id TEXT NOT NULL, snapshot_id TEXT NOT NULL,
    arm TEXT NOT NULL CHECK (arm IN ('M','H','P0','P1','P2')),
    replicate INTEGER NOT NULL DEFAULT 1 CHECK (replicate>0),
    mode TEXT NOT NULL CHECK (mode IN ('replay','prospective')),
    request_hash TEXT NOT NULL CHECK (length(request_hash)=64 AND request_hash NOT GLOB '*[^0-9a-f]*'),
    idempotency_key TEXT UNIQUE, question_id TEXT UNIQUE, task_id TEXT UNIQUE,
    status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN
      ('draft','submitted','queued','running_subforecasts','synthesizing','completed','failed','cancelled')),
    partial INTEGER CHECK (partial IN (0,1)),
    probability REAL CHECK (probability BETWEEN 0 AND 1),
    generated_at TEXT, result_ref TEXT,
    CHECK ((status='completed' AND partial IS 0 AND probability IS NOT NULL
            AND result_ref IS NOT NULL AND generated_at IS NOT NULL)
            OR (status<>'completed' AND probability IS NULL)),
    CHECK ((arm IN ('M','H') AND question_id IS NULL AND task_id IS NULL AND idempotency_key IS NULL
            AND status IN ('draft','completed','failed'))
      OR (arm IN ('P0','P1','P2') AND idempotency_key IS NOT NULL
          AND (status IN ('draft','submitted','failed') OR (question_id IS NOT NULL AND task_id IS NOT NULL)))),
    UNIQUE (event_id,arm,replicate,mode), UNIQUE (run_id,snapshot_id),
    FOREIGN KEY (event_id,snapshot_id) REFERENCES event(event_id,snapshot_id)
) STRICT;
CREATE TABLE run_evidence (
    run_id TEXT NOT NULL, snapshot_id TEXT NOT NULL, evidence_id TEXT NOT NULL,
    PRIMARY KEY (run_id,evidence_id),
    FOREIGN KEY (run_id,snapshot_id) REFERENCES run(run_id,snapshot_id),
    FOREIGN KEY (snapshot_id,evidence_id) REFERENCES evidence
) STRICT;

CREATE TRIGGER draft_only BEFORE INSERT ON run
WHEN NEW.status<>'draft'
  OR (NEW.arm='M' AND (SELECT kind FROM event WHERE event_id=NEW.event_id)<>'model_m')
  OR (NEW.arm='H' AND (SELECT kind FROM event WHERE event_id=NEW.event_id)<>'jump')
BEGIN SELECT RAISE(ABORT,'Begin in draft and use a baseline matching the event'); END;

CREATE TRIGGER lock_run_identity BEFORE UPDATE OF
    event_id,snapshot_id,run_id,arm,replicate,mode,request_hash,idempotency_key ON run
BEGIN SELECT RAISE(ABORT,'Create a separate run for a changed specification'); END;

CREATE TRIGGER freeze_terminal BEFORE UPDATE ON run
WHEN OLD.status IN ('completed','cancelled','failed')
  OR (OLD.status<>'draft' AND NEW.status='draft')
  OR (OLD.task_id IS NOT NULL AND NEW.task_id IS NOT OLD.task_id)
  OR (OLD.question_id IS NOT NULL AND NEW.question_id IS NOT OLD.question_id)
BEGIN SELECT RAISE(ABORT,'Run or provider reference is already frozen'); END;

CREATE TRIGGER select_evidence BEFORE INSERT ON run_evidence
WHEN NOT EXISTS (
    SELECT 1 FROM run r JOIN event e USING (event_id,snapshot_id)
    JOIN evidence v ON v.snapshot_id=r.snapshot_id AND v.evidence_id=NEW.evidence_id
    WHERE r.run_id=NEW.run_id AND r.status='draft' AND r.arm IN ('P1','P2')
      AND v.share IN ('public','approved') AND v.available_on<=e.cutoff
      AND ((v.layer='trade' AND e.kind IN ('national','model_m','conditional'))
        OR (v.layer='frontier' AND e.kind IN ('jump','milestone','conditional'))
        OR (v.layer='research' AND r.arm='P2'))
)
BEGIN SELECT RAISE(ABORT,'Context unavailable, not cleared or not eligible'); END;
CREATE TRIGGER freeze_context_update BEFORE UPDATE ON run_evidence
BEGIN SELECT RAISE(ABORT,'Replace draft links via delete and insert'); END;
CREATE TRIGGER freeze_context_delete BEFORE DELETE ON run_evidence
WHEN (SELECT status FROM run WHERE run_id=OLD.run_id)<>'draft'
BEGIN SELECT RAISE(ABORT,'Context already frozen'); END;

-- Also check identical baseline evidence IDs between P1 and P2 in the worker.
-- Data approval covers the notes only; review the full question separately.
CREATE TRIGGER readiness BEFORE UPDATE OF status ON run
WHEN OLD.status='draft' AND NEW.status NOT IN ('draft','failed','cancelled')
BEGIN
    SELECT CASE WHEN NOT EXISTS (
        SELECT 1 FROM snapshot s JOIN event e USING (snapshot_id)
        WHERE e.event_id=NEW.event_id AND s.validation='passed'
          AND (NEW.mode='replay' OR s.available_on<=e.cutoff))
      THEN RAISE(ABORT,'Invalid snapshot or unavailable at cutoff') END;
    SELECT CASE WHEN EXISTS (
        SELECT 1 FROM run_evidence a JOIN evidence v USING (snapshot_id,evidence_id)
        JOIN event e ON e.event_id=NEW.event_id
        WHERE a.run_id=NEW.run_id AND (v.share NOT IN ('approved','public')
          OR v.available_on IS NULL OR v.available_on>e.cutoff))
      THEN RAISE(ABORT,'Evidence eligibility changed before submission') END;
    SELECT CASE WHEN NEW.arm IN ('P1','P2') AND NOT EXISTS (
        SELECT 1 FROM run_evidence a JOIN evidence v USING (snapshot_id,evidence_id)
        WHERE a.run_id=NEW.run_id AND v.layer IN ('trade','frontier'))
      THEN RAISE(ABORT,'Missing baseline context') END;
    SELECT CASE WHEN NEW.arm='P2' AND NOT EXISTS (
        SELECT 1 FROM run_evidence a JOIN evidence v USING (snapshot_id,evidence_id)
        WHERE a.run_id=NEW.run_id AND v.layer='research')
      THEN RAISE(ABORT,'Missing research context') END;
END;

-- Multiple releases are retained. Score only ONE predeclared vintage per event.
-- A conditional policy scenario needs a verified realized condition before
-- any assessment. The hypothetical scenario alone never yields a truth label.
CREATE TABLE resolution (
    event_id TEXT NOT NULL REFERENCES event, vintage TEXT NOT NULL,
    measured_at TEXT NOT NULL CHECK (date(measured_at,'+0 days') IS measured_at),
    observed_label INTEGER CHECK (observed_label IN (0,1)),  -- NULL = deferred
    source_ref TEXT NOT NULL, reason TEXT NOT NULL,
    realized_condition_ref TEXT,
    PRIMARY KEY (event_id,vintage)
) STRICT;
CREATE TRIGGER resolution_check BEFORE INSERT ON resolution
WHEN NEW.observed_label IS NOT NULL AND EXISTS (
    SELECT 1 FROM event e WHERE e.event_id=NEW.event_id AND
      (NEW.measured_at<e.resolve_after OR (e.kind='conditional' AND NEW.realized_condition_ref IS NULL)))
BEGIN SELECT RAISE(ABORT,'Premature or unobserved condition'); END;
CREATE TRIGGER resolution_version BEFORE UPDATE ON resolution
BEGIN SELECT RAISE(ABORT,'Append another resolution vintage'); END;
