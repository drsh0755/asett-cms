-- ============================================================================
-- Phase 4.1.a: lookup-table updates + seed data
-- ============================================================================
-- Path A discipline: apply this against the live DB, then mirror the
-- equivalent changes into database/init/01-schema.sql so the two stay
-- consistent.
--
-- Run order:
--   1. ALTER statements (idempotent via INFORMATION_SCHEMA check)
--   2. INSERT IGNORE seeds (idempotent: code/name uniqueness skips dupes)
--
-- Idempotency: this file is safe to run multiple times. The ALTERs use a
-- conditional pattern; the INSERTs use INSERT IGNORE on tables with UNIQUE
-- constraints. Re-running after a partial failure won't double-insert.
-- ============================================================================

USE asett_db;


-- ----------------------------------------------------------------------------
-- ALTER: add updated_at to lookup tables that lack it
-- ----------------------------------------------------------------------------
-- MySQL doesn't support "ADD COLUMN IF NOT EXISTS" before 8.0.29. Use a
-- prepared statement that checks INFORMATION_SCHEMA first. Each block is a
-- self-contained no-op if the column already exists.

DELIMITER //

DROP PROCEDURE IF EXISTS add_updated_at_if_missing //
CREATE PROCEDURE add_updated_at_if_missing(IN tbl VARCHAR(64))
BEGIN
    DECLARE col_exists INT DEFAULT 0;
    SELECT COUNT(*) INTO col_exists
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = DATABASE()
      AND TABLE_NAME = tbl
      AND COLUMN_NAME = 'updated_at';

    IF col_exists = 0 THEN
        SET @sql = CONCAT(
            'ALTER TABLE ', tbl,
            ' ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'
        );
        PREPARE stmt FROM @sql;
        EXECUTE stmt;
        DEALLOCATE PREPARE stmt;
    END IF;
END //

DELIMITER ;

CALL add_updated_at_if_missing('complaint_types');
CALL add_updated_at_if_missing('transaction_types');
CALL add_updated_at_if_missing('attachment_types');
CALL add_updated_at_if_missing('allowed_file_types');
CALL add_updated_at_if_missing('organization_types');
CALL add_updated_at_if_missing('titles');
CALL add_updated_at_if_missing('states');
CALL add_updated_at_if_missing('complaint_statuses');

DROP PROCEDURE add_updated_at_if_missing;


-- ----------------------------------------------------------------------------
-- SEED: complaint_types (4 rows, per manual section 5.3 / Figure 38)
-- ----------------------------------------------------------------------------
INSERT IGNORE INTO complaint_types (code, name, description, sort_order) VALUES
('TRANSACTIONS', 'Transactions',
 'Violations involving claims and encounter information, payment and remittance advice, claims status, eligibility, enrollment and disenrollment, referrals and authorizations, coordination of benefits, and premium payment.',
 1),
('CODE_SETS', 'Code Sets',
 'Violations involving HCPCS, CPT-4, CDT, ICD-9, ICD-10, or NDC code sets used for procedures, diagnoses, and drugs.',
 2),
('UNIQUE_IDENTIFIERS', 'Unique Identifiers',
 'Violations involving National Provider Identifier (NPI) or Employer Identification Number (EIN).',
 3),
('OPERATING_RULES', 'Operating Rules',
 'Violations involving adopted operating rules: Electronic Funds Transfer/Electronic Remittance Advice (EFT/ERA), Health Care Claim Status, or Eligibility for a Health Plan.',
 4);


-- ----------------------------------------------------------------------------
-- SEED: transaction_types (children of TRANSACTIONS complaint type)
-- ----------------------------------------------------------------------------
-- Per manual section 4.2.2 / 5.3 description of Transactions. These are the
-- standard HIPAA transaction categories.
-- We resolve complaint_type_id via subquery so this script doesn't depend on
-- the auto-increment values from the previous insert.

INSERT IGNORE INTO transaction_types (complaint_type_id, code, name, sort_order)
SELECT ct.complaint_type_id, v.code, v.name, v.sort_order
FROM complaint_types ct
CROSS JOIN (
    SELECT 'CLAIMS' AS code, 'Claims and Encounter Information' AS name, 1 AS sort_order
    UNION ALL SELECT 'PAYMENT_REMITTANCE', 'Payment and Remittance Advice', 2
    UNION ALL SELECT 'CLAIMS_STATUS', 'Claims Status', 3
    UNION ALL SELECT 'ELIGIBILITY', 'Eligibility for a Health Plan', 4
    UNION ALL SELECT 'ENROLLMENT', 'Enrollment and Disenrollment in a Health Plan', 5
    UNION ALL SELECT 'REFERRALS_AUTH', 'Referrals and Authorizations', 6
    UNION ALL SELECT 'COB', 'Coordination of Benefits', 7
    UNION ALL SELECT 'PREMIUM_PAYMENT', 'Premium Payment', 8
) v
WHERE ct.code = 'TRANSACTIONS';


-- ----------------------------------------------------------------------------
-- SEED: attachment_types (8 rows, per manual Figure 40 / 4.2.4)
-- ----------------------------------------------------------------------------
INSERT IGNORE INTO attachment_types (name, sort_order) VALUES
('Business Associate Agreement', 1),
('Companion Guide', 2),
('Email', 3),
('Error Report', 4),
('Letter', 5),
('Trading Partner Agreement', 6),
('Transaction File', 7),
('Other', 99);


-- ----------------------------------------------------------------------------
-- SEED: allowed_file_types (7 rows, per manual section 2.4.1)
-- ----------------------------------------------------------------------------
INSERT IGNORE INTO allowed_file_types (extension, mime_type, description, max_size_mb) VALUES
('.dat',  'application/octet-stream', 'Data file', 25),
('.docx', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'Microsoft Word document', 25),
('.pdf',  'application/pdf', 'Adobe PDF document', 25),
('.txt',  'text/plain', 'Plain text file', 25),
('.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'Microsoft Excel spreadsheet', 25),
('.zip',  'application/zip', 'Compressed archive', 25),
('.edi',  'application/edi-x12', 'Electronic Data Interchange file', 25);


-- ----------------------------------------------------------------------------
-- SEED: organization_types
-- ----------------------------------------------------------------------------
-- Derived from manual section 2 ("ASETT is available to industry users
-- including health plans, health care clearinghouses, providers, and their
-- business partners/business associates"). 'OTHER' is a catch-all paired
-- with the org_type_other free-text column on complainants/FAEs.

INSERT IGNORE INTO organization_types (code, name, sort_order) VALUES
('HEALTH_PLAN', 'Health Plan', 1),
('CLEARINGHOUSE', 'Health Care Clearinghouse', 2),
('PROVIDER', 'Health Care Provider', 3),
('BUSINESS_ASSOCIATE', 'Business Associate / Vendor', 4),
('THIRD_PARTY_ADMIN', 'Third-Party Administrator', 5),
('OTHER', 'Other', 99);


-- ----------------------------------------------------------------------------
-- SEED: titles
-- ----------------------------------------------------------------------------
INSERT IGNORE INTO titles (name, sort_order) VALUES
('Mr.',  1),
('Mrs.', 2),
('Ms.',  3),
('Miss', 4),
('Dr.',  5);


-- ----------------------------------------------------------------------------
-- SEED: states (50 US states + DC + 5 territories)
-- ----------------------------------------------------------------------------
INSERT IGNORE INTO states (code, name, is_territory) VALUES
('AL', 'Alabama',        FALSE),
('AK', 'Alaska',         FALSE),
('AZ', 'Arizona',        FALSE),
('AR', 'Arkansas',       FALSE),
('CA', 'California',     FALSE),
('CO', 'Colorado',       FALSE),
('CT', 'Connecticut',    FALSE),
('DE', 'Delaware',       FALSE),
('FL', 'Florida',        FALSE),
('GA', 'Georgia',        FALSE),
('HI', 'Hawaii',         FALSE),
('ID', 'Idaho',          FALSE),
('IL', 'Illinois',       FALSE),
('IN', 'Indiana',        FALSE),
('IA', 'Iowa',           FALSE),
('KS', 'Kansas',         FALSE),
('KY', 'Kentucky',       FALSE),
('LA', 'Louisiana',      FALSE),
('ME', 'Maine',          FALSE),
('MD', 'Maryland',       FALSE),
('MA', 'Massachusetts',  FALSE),
('MI', 'Michigan',       FALSE),
('MN', 'Minnesota',      FALSE),
('MS', 'Mississippi',    FALSE),
('MO', 'Missouri',       FALSE),
('MT', 'Montana',        FALSE),
('NE', 'Nebraska',       FALSE),
('NV', 'Nevada',         FALSE),
('NH', 'New Hampshire',  FALSE),
('NJ', 'New Jersey',     FALSE),
('NM', 'New Mexico',     FALSE),
('NY', 'New York',       FALSE),
('NC', 'North Carolina', FALSE),
('ND', 'North Dakota',   FALSE),
('OH', 'Ohio',           FALSE),
('OK', 'Oklahoma',       FALSE),
('OR', 'Oregon',         FALSE),
('PA', 'Pennsylvania',   FALSE),
('RI', 'Rhode Island',   FALSE),
('SC', 'South Carolina', FALSE),
('SD', 'South Dakota',   FALSE),
('TN', 'Tennessee',      FALSE),
('TX', 'Texas',          FALSE),
('UT', 'Utah',           FALSE),
('VT', 'Vermont',        FALSE),
('VA', 'Virginia',       FALSE),
('WA', 'Washington',     FALSE),
('WV', 'West Virginia',  FALSE),
('WI', 'Wisconsin',      FALSE),
('WY', 'Wyoming',        FALSE),
('DC', 'District of Columbia', FALSE),
('AS', 'American Samoa',           TRUE),
('GU', 'Guam',                     TRUE),
('MP', 'Northern Mariana Islands', TRUE),
('PR', 'Puerto Rico',              TRUE),
('VI', 'U.S. Virgin Islands',      TRUE);


-- ----------------------------------------------------------------------------
-- SEED: complaint_statuses
-- ----------------------------------------------------------------------------
-- Per the agreed showcase state machine:
--   DRAFT -> (not used in guest flow; seeded so v_draft_complaints view works)
--   RECEIVED -> initial state on submission
--   APPROVED_FOR_INTAKE | DENIED_FOR_INTAKE | NEEDS_MORE_INFO -> reviewer decisions
--   WITHDRAWN -> kept for schema completeness, not used in showcase
-- is_terminal=TRUE on the three reviewer decisions + WITHDRAWN. RECEIVED is
-- the only non-terminal non-draft state in the showcase.

INSERT IGNORE INTO complaint_statuses (code, name, description, sort_order, is_terminal) VALUES
('DRAFT', 'Draft', 'Complaint is being prepared but has not been submitted.', 1, FALSE),
('RECEIVED', 'Complaint Received', 'Complaint has been submitted and is awaiting reviewer action.', 2, FALSE),
('APPROVED_FOR_INTAKE', 'Approved for Intake', 'Complaint has been accepted for further investigation.', 3, TRUE),
('DENIED_FOR_INTAKE', 'Denied for Intake', 'Complaint has been reviewed and will not proceed to investigation.', 4, TRUE),
('NEEDS_MORE_INFO', 'Needs More Information', 'Complaint requires additional information before a decision can be made.', 5, FALSE),
('WITHDRAWN', 'Withdrawn', 'Complaint has been withdrawn by the complainant or by CMS.', 6, TRUE);