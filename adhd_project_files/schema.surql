-- =============================================================================
-- ADHD Research Database Schema
-- SurrealDB 2.x
-- Namespace: adhd_research  |  Database: research
--
-- Usage:
--   surreal import --conn ws://localhost:8000 --user root --pass root \
--     --ns adhd_research --db research adhd_project_files/schema.surql
-- =============================================================================


-- -----------------------------------------------------------------------------
-- sources
-- Every source the Scout agent finds. One row per source.
-- -----------------------------------------------------------------------------
DEFINE TABLE sources SCHEMAFULL;

DEFINE FIELD title                ON TABLE sources TYPE string;
DEFINE FIELD authors              ON TABLE sources TYPE option<array<string>>;
DEFINE FIELD year                 ON TABLE sources TYPE option<int>;
DEFINE FIELD source_type          ON TABLE sources TYPE string
    ASSERT $value IN [
        "peer_reviewed", "clinical_study", "systematic_review", "meta_analysis",
        "book", "practitioner_article", "conference_paper", "grey_literature",
        "lived_experience"
    ];
DEFINE FIELD publication_venue    ON TABLE sources TYPE option<string>;
DEFINE FIELD doi                  ON TABLE sources TYPE option<string>;
DEFINE FIELD url                  ON TABLE sources TYPE option<string>;
DEFINE FIELD abstract             ON TABLE sources TYPE option<string>;
DEFINE FIELD full_text_available  ON TABLE sources TYPE bool     DEFAULT false;
DEFINE FIELD full_text_path       ON TABLE sources TYPE option<string>;
DEFINE FIELD evidence_tier        ON TABLE sources TYPE string
    ASSERT $value IN [
        "1_meta_analysis", "2_systematic_review", "3_rct", "4_cohort_study",
        "5_case_study", "6_expert_opinion", "7_practitioner", "8_lived_experience"
    ];
DEFINE FIELD sample_size          ON TABLE sources TYPE option<int>;
DEFINE FIELD population_type      ON TABLE sources TYPE option<array<string>>;
DEFINE FIELD geography            ON TABLE sources TYPE option<array<string>>;
DEFINE FIELD domain               ON TABLE sources TYPE array<string>
    ASSERT $value ALLINSIDE [
        "neuroscience", "clinical_psychology", "ux_design", "education",
        "workplace", "relationships", "technology", "philosophy"
    ];
DEFINE FIELD design_relevance_score ON TABLE sources TYPE int
    ASSERT $value >= 1 AND $value <= 10;
DEFINE FIELD credibility_score    ON TABLE sources TYPE int
    ASSERT $value >= 1 AND $value <= 10;
DEFINE FIELD recency_flag         ON TABLE sources TYPE string
    ASSERT $value IN ["current", "recent", "foundational", "outdated"];
DEFINE FIELD limitations_noted    ON TABLE sources TYPE option<string>;
DEFINE FIELD scout_agent_id       ON TABLE sources TYPE string;
DEFINE FIELD critic_reviewed      ON TABLE sources TYPE bool     DEFAULT false;
DEFINE FIELD critic_notes         ON TABLE sources TYPE option<string>;
DEFINE FIELD status               ON TABLE sources TYPE string
    DEFAULT "discovered"
    ASSERT $value IN ["discovered", "retrieved", "reviewed", "approved", "rejected", "superseded"];
DEFINE FIELD created_at           ON TABLE sources TYPE datetime VALUE $before OR time::now();
DEFINE FIELD updated_at           ON TABLE sources TYPE datetime VALUE time::now();
DEFINE FIELD notes                ON TABLE sources TYPE option<string>;

DEFINE INDEX sources_doi    ON TABLE sources FIELDS doi UNIQUE;
DEFINE INDEX sources_status ON TABLE sources FIELDS status;
DEFINE INDEX sources_scout  ON TABLE sources FIELDS scout_agent_id;


-- -----------------------------------------------------------------------------
-- attributes
-- Reference table. The 59 ADHD attributes (stable IDs used across all tables).
-- Seeded once via adhd_project_files/seed_attributes.py.
-- -----------------------------------------------------------------------------
DEFINE TABLE attributes SCHEMAFULL;

DEFINE FIELD name                     ON TABLE attributes TYPE string;
DEFINE FIELD category                 ON TABLE attributes TYPE string
    ASSERT $value IN [
        "cognitive_challenge", "cognitive_strength", "emotional_challenge",
        "impact_on_others", "physical_environmental", "burnout_systemic"
    ];
DEFINE FIELD who_affected             ON TABLE attributes TYPE string
    ASSERT $value IN ["primary_user", "people_around", "both"];
DEFINE FIELD lif3_relevance_score     ON TABLE attributes TYPE int
    ASSERT $value >= 1 AND $value <= 10;
DEFINE FIELD description              ON TABLE attributes TYPE string;
DEFINE FIELD neurological_mechanism   ON TABLE attributes TYPE option<string>;
DEFINE FIELD design_implication_summary ON TABLE attributes TYPE option<string>;
DEFINE FIELD finding_count            ON TABLE attributes TYPE int     DEFAULT 0;
DEFINE FIELD source_count             ON TABLE attributes TYPE int     DEFAULT 0;
DEFINE FIELD research_confidence      ON TABLE attributes TYPE string
    DEFAULT "insufficient"
    ASSERT $value IN ["insufficient", "emerging", "moderate", "strong", "consensus"];
DEFINE FIELD last_synthesised_at      ON TABLE attributes TYPE option<datetime>;
DEFINE FIELD open_questions           ON TABLE attributes TYPE option<array<string>>;
DEFINE FIELD created_at               ON TABLE attributes TYPE datetime VALUE $before OR time::now();
DEFINE FIELD updated_at               ON TABLE attributes TYPE datetime VALUE time::now();

DEFINE INDEX attributes_name ON TABLE attributes FIELDS name UNIQUE;


-- -----------------------------------------------------------------------------
-- findings
-- Discrete, extractable research findings. One row per distinct claim.
-- -----------------------------------------------------------------------------
DEFINE TABLE findings SCHEMAFULL;

DEFINE FIELD source_id              ON TABLE findings TYPE record<sources>;
DEFINE FIELD finding_type           ON TABLE findings TYPE string
    ASSERT $value IN [
        "mechanism", "prevalence_statistic", "effect_size", "design_principle",
        "failure_pattern", "strength_signal", "comorbidity",
        "intervention_outcome", "practitioner_observation"
    ];
DEFINE FIELD claim                  ON TABLE findings TYPE string;
DEFINE FIELD direct_quote           ON TABLE findings TYPE option<string>;
DEFINE FIELD page_or_section        ON TABLE findings TYPE option<string>;
DEFINE FIELD population_applicability ON TABLE findings TYPE option<array<string>>;
DEFINE FIELD strength_of_evidence   ON TABLE findings TYPE string
    ASSERT $value IN ["strong", "moderate", "preliminary", "contested", "anecdotal"];
DEFINE FIELD design_implication     ON TABLE findings TYPE option<string>;
DEFINE FIELD design_domain          ON TABLE findings TYPE option<array<string>>
    ASSERT $value = NONE OR $value ALLINSIDE [
        "capture", "planning", "writing", "decision_making", "feedback",
        "navigation", "onboarding", "relationships", "focus_management",
        "emotional_regulation", "agent_interaction"
    ];
DEFINE FIELD lif3_relevance_score   ON TABLE findings TYPE int
    ASSERT $value >= 1 AND $value <= 10;
DEFINE FIELD novelty_score          ON TABLE findings TYPE option<int>;
DEFINE FIELD specialist_agent_id    ON TABLE findings TYPE string;
DEFINE FIELD extraction_confidence  ON TABLE findings TYPE option<string>
    DEFAULT "high"
    ASSERT $value = NONE OR $value IN ["high", "medium", "low"];
DEFINE FIELD critic_reviewed        ON TABLE findings TYPE bool     DEFAULT false;
DEFINE FIELD critic_notes           ON TABLE findings TYPE option<string>;
DEFINE FIELD status                 ON TABLE findings TYPE string
    DEFAULT "draft"
    ASSERT $value IN ["draft", "under_review", "approved", "contested", "superseded", "rejected"];
DEFINE FIELD created_at             ON TABLE findings TYPE datetime VALUE $before OR time::now();
DEFINE FIELD updated_at             ON TABLE findings TYPE datetime VALUE time::now();
DEFINE FIELD notes                  ON TABLE findings TYPE option<string>;

DEFINE INDEX findings_source   ON TABLE findings FIELDS source_id;
DEFINE INDEX findings_status   ON TABLE findings FIELDS status;
DEFINE INDEX findings_critic   ON TABLE findings FIELDS critic_reviewed;


-- -----------------------------------------------------------------------------
-- source_attributes  (graph edge: sources → attributes)
-- Replaces the UUID junction table. Query pattern:
--   Sources for an attribute:  SELECT <-source_attributes<-sources.* FROM attributes:x
--   Attributes for a source:   SELECT ->source_attributes->attributes.* FROM sources:x
-- -----------------------------------------------------------------------------
DEFINE TABLE source_attributes SCHEMAFULL TYPE RELATION IN sources OUT attributes;

DEFINE FIELD coverage_depth ON TABLE source_attributes TYPE string
    ASSERT $value IN ["central_topic", "significant_coverage", "passing_mention"];
DEFINE FIELD tagged_by      ON TABLE source_attributes TYPE string;
DEFINE FIELD created_at     ON TABLE source_attributes TYPE datetime VALUE $before OR time::now();

DEFINE INDEX source_attributes_unique ON TABLE source_attributes FIELDS in, out UNIQUE;


-- -----------------------------------------------------------------------------
-- finding_attributes  (graph edge: findings → attributes)
-- Query pattern:
--   Findings for an attribute:  SELECT <-finding_attributes<-findings.* FROM attributes:x
--   Attributes for a finding:   SELECT ->finding_attributes->attributes.* FROM findings:x
-- -----------------------------------------------------------------------------
DEFINE TABLE finding_attributes SCHEMAFULL TYPE RELATION IN findings OUT attributes;

DEFINE FIELD relevance_to_attribute ON TABLE finding_attributes TYPE string
    ASSERT $value IN ["primary", "secondary", "tangential"];
DEFINE FIELD tagged_by              ON TABLE finding_attributes TYPE string;
DEFINE FIELD confidence             ON TABLE finding_attributes TYPE string
    ASSERT $value IN ["high", "medium", "low"];
DEFINE FIELD notes                  ON TABLE finding_attributes TYPE option<string>;
DEFINE FIELD created_at             ON TABLE finding_attributes TYPE datetime VALUE $before OR time::now();

DEFINE INDEX finding_attributes_unique ON TABLE finding_attributes FIELDS in, out UNIQUE;


-- -----------------------------------------------------------------------------
-- finding_contradicts  (graph edge: findings → findings)
-- Replaces contradicts_finding_ids UUID array.
-- RELATE findings:x ->finding_contradicts-> findings:y
-- -----------------------------------------------------------------------------
DEFINE TABLE finding_contradicts SCHEMAFULL TYPE RELATION IN findings OUT findings;

DEFINE FIELD created_at ON TABLE finding_contradicts TYPE datetime VALUE $before OR time::now();
DEFINE FIELD notes      ON TABLE finding_contradicts TYPE option<string>;


-- -----------------------------------------------------------------------------
-- finding_supports  (graph edge: findings → findings)
-- Replaces supports_finding_ids UUID array.
-- RELATE findings:x ->finding_supports-> findings:y
-- -----------------------------------------------------------------------------
DEFINE TABLE finding_supports SCHEMAFULL TYPE RELATION IN findings OUT findings;

DEFINE FIELD created_at ON TABLE finding_supports TYPE datetime VALUE $before OR time::now();
DEFINE FIELD notes      ON TABLE finding_supports TYPE option<string>;


-- -----------------------------------------------------------------------------
-- synthesis_runs
-- Every time the Connector agent synthesised a batch of findings.
-- Versioned and auditable.
-- -----------------------------------------------------------------------------
DEFINE TABLE synthesis_runs SCHEMAFULL;

DEFINE FIELD triggered_by             ON TABLE synthesis_runs TYPE string;
DEFINE FIELD attribute_ids_in_scope   ON TABLE synthesis_runs TYPE array<record<attributes>>;
DEFINE FIELD finding_ids_in_scope     ON TABLE synthesis_runs TYPE array<record<findings>>;
DEFINE FIELD clusters_produced        ON TABLE synthesis_runs TYPE option<object>;
DEFINE FIELD tensions_identified      ON TABLE synthesis_runs TYPE option<object>;
DEFINE FIELD compound_effects         ON TABLE synthesis_runs TYPE option<object>;
DEFINE FIELD open_questions_surfaced  ON TABLE synthesis_runs TYPE option<array<string>>;
DEFINE FIELD connector_agent_id       ON TABLE synthesis_runs TYPE string;
DEFINE FIELD adversary_reviewed       ON TABLE synthesis_runs TYPE bool    DEFAULT false;
DEFINE FIELD adversary_notes          ON TABLE synthesis_runs TYPE option<string>;
DEFINE FIELD human_approved           ON TABLE synthesis_runs TYPE bool    DEFAULT false;
DEFINE FIELD created_at               ON TABLE synthesis_runs TYPE datetime VALUE $before OR time::now();

DEFINE INDEX synthesis_runs_approved ON TABLE synthesis_runs FIELDS human_approved;


-- -----------------------------------------------------------------------------
-- agent_runs
-- Immutable audit log. Every agent action that touches the database.
-- UPDATE and DELETE are blocked at schema level.
-- -----------------------------------------------------------------------------
DEFINE TABLE agent_runs SCHEMAFULL
    PERMISSIONS
        FOR select FULL,
        FOR create FULL,
        FOR update NONE,
        FOR delete NONE;

DEFINE FIELD agent_id           ON TABLE agent_runs TYPE string;
DEFINE FIELD agent_role         ON TABLE agent_runs TYPE string
    ASSERT $value IN ["scout", "critic", "specialist", "connector", "translator", "adversary", "archivist", "mirror", "pipeline"];
DEFINE FIELD action_type        ON TABLE agent_runs TYPE string
    ASSERT $value IN [
        "source_discovered", "source_reviewed", "finding_extracted", "finding_reviewed",
        "synthesis_run", "design_implication_generated", "tag_applied",
        "specialist_assessment", "pipeline_run", "db_write_failed", "verification_failed",
        "duplicate_skipped", "dedup_check_failed"
    ];
DEFINE FIELD target_table       ON TABLE agent_runs TYPE string;
DEFINE FIELD target_id          ON TABLE agent_runs TYPE string;
DEFINE FIELD input_summary      ON TABLE agent_runs TYPE option<string>;
DEFINE FIELD confidence_reported ON TABLE agent_runs TYPE option<int>;
DEFINE FIELD uncertainty_flags  ON TABLE agent_runs TYPE option<array<string>>;
DEFINE FIELD model_used         ON TABLE agent_runs TYPE option<string>;
DEFINE FIELD tokens_used        ON TABLE agent_runs TYPE option<int>;
DEFINE FIELD duration_ms        ON TABLE agent_runs TYPE option<int>;
DEFINE FIELD notes              ON TABLE agent_runs TYPE option<string>;
DEFINE FIELD created_at         ON TABLE agent_runs TYPE datetime VALUE $before OR time::now();

DEFINE INDEX agent_runs_agent ON TABLE agent_runs FIELDS agent_id;
DEFINE INDEX agent_runs_role  ON TABLE agent_runs FIELDS agent_role;


-- -----------------------------------------------------------------------------
-- specialist_assessments
-- Domain-specific depth assessments from specialist agents (Stage 2b).
-- One row per (source, domain) combination.
-- -----------------------------------------------------------------------------
DEFINE TABLE specialist_assessments SCHEMAFULL;

DEFINE FIELD source_id                   ON TABLE specialist_assessments TYPE record<sources>;
DEFINE FIELD specialist_domain           ON TABLE specialist_assessments TYPE string
    ASSERT $value IN ["neuroscience", "clinical_psychology", "ux_design", "education", "workplace", "relationships", "technology", "philosophy"];
DEFINE FIELD specialist_agent_id         ON TABLE specialist_assessments TYPE string;
DEFINE FIELD domain_depth_score          ON TABLE specialist_assessments TYPE int
    ASSERT $value >= 0 AND $value <= 10;
DEFINE FIELD domain_relevance            ON TABLE specialist_assessments TYPE string
    ASSERT $value IN ["irrelevant", "surface", "substantive", "central"];
DEFINE FIELD key_insight_preview         ON TABLE specialist_assessments TYPE option<string>;
DEFINE FIELD specialist_notes            ON TABLE specialist_assessments TYPE string;
DEFINE FIELD uncertainty_flag            ON TABLE specialist_assessments TYPE bool     DEFAULT false;
DEFINE FIELD uncertainty_note            ON TABLE specialist_assessments TYPE option<string>;
DEFINE FIELD domain_corrections_suggested ON TABLE specialist_assessments TYPE option<object>;
DEFINE FIELD specialist_reviewed         ON TABLE specialist_assessments TYPE bool     DEFAULT true;
DEFINE FIELD assessed_at                 ON TABLE specialist_assessments TYPE datetime VALUE time::now();
DEFINE FIELD created_at                  ON TABLE specialist_assessments TYPE datetime VALUE $before OR time::now();

DEFINE INDEX specialist_assessments_source ON TABLE specialist_assessments FIELDS source_id;
DEFINE INDEX specialist_assessments_domain ON TABLE specialist_assessments FIELDS specialist_domain;
DEFINE INDEX specialist_assessments_unique ON TABLE specialist_assessments FIELDS source_id, specialist_domain UNIQUE;


-- -----------------------------------------------------------------------------
-- pipeline_runs
-- Audit log for full pipeline executions.
-- One row per run_pipeline() invocation.
-- -----------------------------------------------------------------------------
DEFINE TABLE pipeline_runs SCHEMAFULL;

DEFINE FIELD pipeline_run_id               ON TABLE pipeline_runs TYPE string;
DEFINE FIELD topic                         ON TABLE pipeline_runs TYPE string;
DEFINE FIELD started_at                    ON TABLE pipeline_runs TYPE datetime;
DEFINE FIELD completed_at                  ON TABLE pipeline_runs TYPE datetime;
DEFINE FIELD runtime_seconds               ON TABLE pipeline_runs TYPE float;
DEFINE FIELD sources_discovered            ON TABLE pipeline_runs TYPE int;
DEFINE FIELD sources_deduplicated          ON TABLE pipeline_runs TYPE int;
DEFINE FIELD sources_approved              ON TABLE pipeline_runs TYPE int;
DEFINE FIELD sources_rejected              ON TABLE pipeline_runs TYPE int;
DEFINE FIELD sources_held_for_review       ON TABLE pipeline_runs TYPE int;
DEFINE FIELD findings_extracted            ON TABLE pipeline_runs TYPE int     DEFAULT 0;
DEFINE FIELD sources_requiring_human_review ON TABLE pipeline_runs TYPE array<string>;
DEFINE FIELD ids_score                     ON TABLE pipeline_runs TYPE float;
DEFINE FIELD upr_score                     ON TABLE pipeline_runs TYPE float;
DEFINE FIELD approval_rate                 ON TABLE pipeline_runs TYPE float;
DEFINE FIELD uncertainty_rate              ON TABLE pipeline_runs TYPE float;
DEFINE FIELD domain_coverage               ON TABLE pipeline_runs TYPE object;
DEFINE FIELD verification_status           ON TABLE pipeline_runs TYPE option<string>;
DEFINE FIELD verification_details          ON TABLE pipeline_runs TYPE option<object>;
DEFINE FIELD db_write_errors               ON TABLE pipeline_runs TYPE option<array<string>>;
DEFINE FIELD created_at                    ON TABLE pipeline_runs TYPE datetime VALUE $before OR time::now();

DEFINE INDEX pipeline_runs_id ON TABLE pipeline_runs FIELDS pipeline_run_id UNIQUE;
DEFINE INDEX pipeline_runs_topic ON TABLE pipeline_runs FIELDS topic;
