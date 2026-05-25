-- ============================================================================
-- ASETT Seed Data
-- Run AFTER 01-schema.sql
-- ============================================================================

USE asett_db;

-- ============================================================================
-- Complaint Types
-- ============================================================================
INSERT INTO complaint_types (code, name, description, sort_order) VALUES
('TRANSACTIONS',       'Transactions',       'Claims, payment/remittance, eligibility, enrollment, referrals, coordination of benefits, premium payment', 1),
('CODE_SETS',          'Code Sets',          'HCPCS, CPT-4, CDT, ICD-9, ICD-10, NDC', 2),
('UNIQUE_IDENTIFIERS', 'Unique Identifiers', 'NPI, EIN', 3),
('OPERATING_RULES',    'Operating Rules',    'EFT/ERA, Claim Status, Eligibility for Health Plan', 4);

-- ============================================================================
-- Transaction Types (sub-types per complaint category)
-- ============================================================================
INSERT INTO transaction_types (complaint_type_id, code, name, sort_order) VALUES
-- Transactions
(1, 'CLAIMS',                 'Claims and Encounter Information', 1),
(1, 'PAYMENT_REMITTANCE',     'Payment and Remittance Advice', 2),
(1, 'CLAIMS_STATUS',          'Claims Status', 3),
(1, 'ELIGIBILITY',            'Eligibility for a Health Plan', 4),
(1, 'ENROLLMENT',             'Enrollment and Disenrollment', 5),
(1, 'REFERRALS_AUTH',         'Referrals and Authorizations', 6),
(1, 'COB',                    'Coordination of Benefits', 7),
(1, 'PREMIUM_PAYMENT',        'Premium Payment', 8),
-- Code Sets
(2, 'HCPCS',                  'HCPCS (Ancillary Services/Procedures)', 1),
(2, 'CPT4',                   'CPT-4 (Physicians Procedures)', 2),
(2, 'CDT',                    'CDT (Dental Terminology)', 3),
(2, 'ICD9',                   'ICD-9 (Diagnosis and Hospital Inpatient Procedures)', 4),
(2, 'ICD10',                  'ICD-10', 5),
(2, 'NDC',                    'NDC (National Drug Codes)', 6),
-- Unique Identifiers
(3, 'NPI',                    'National Provider Identifier (NPI)', 1),
(3, 'EIN',                    'Employer Identification Number (EIN)', 2),
-- Operating Rules
(4, 'EFT_ERA',                'Electronic Funds Transfer / Electronic Remittance Advice (EFT/ERA)', 1),
(4, 'HC_CLAIM_STATUS',        'Health Care Claim Status', 2),
(4, 'ELIGIBILITY_HEALTH_PLAN','Eligibility for a Health Plan', 3);

-- ============================================================================
-- Allowed File Types
-- ============================================================================
INSERT INTO allowed_file_types (extension, mime_type, description) VALUES
('.dat',  'application/octet-stream',   'Data file'),
('.docx', 'application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'Microsoft Word document'),
('.pdf',  'application/pdf',            'PDF document'),
('.txt',  'text/plain',                 'Text file'),
('.xlsx', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'Microsoft Excel spreadsheet'),
('.zip',  'application/zip',            'Compressed archive'),
('.edi',  'application/edi-x12',        'EDI X12 file');

-- ============================================================================
-- Attachment Types
-- ============================================================================
INSERT INTO attachment_types (name, sort_order) VALUES
('Business Associate Agreement', 1),
('Companion Guide', 2),
('Email', 3),
('Error Report', 4),
('Letter', 5),
('Trading Partner Agreement', 6),
('Transaction File', 7),
('Other', 99);

-- ============================================================================
-- Organization Types
-- ============================================================================
INSERT INTO organization_types (code, name, sort_order) VALUES
('HEALTH_PLAN',         'Health Plan', 1),
('CLEARINGHOUSE',       'Health Care Clearinghouse', 2),
('PROVIDER',            'Health Care Provider', 3),
('BUSINESS_ASSOCIATE',  'Business Associate / Vendor', 4),
('EMPLOYER',            'Employer', 5),
('OTHER',               'Other', 99);

-- ============================================================================
-- Titles
-- ============================================================================
INSERT INTO titles (name, sort_order) VALUES
('Mr.',   1),
('Mrs.',  2),
('Ms.',   3),
('Miss',  4),
('Dr.',   5),
('Prof.', 6);

-- ============================================================================
-- States, Territories, and DC
-- ============================================================================
INSERT INTO states (code, name, is_territory) VALUES
('AL','Alabama',FALSE),
('AK','Alaska',FALSE),
('AZ','Arizona',FALSE),
('AR','Arkansas',FALSE),
('CA','California',FALSE),
('CO','Colorado',FALSE),
('CT','Connecticut',FALSE),
('DE','Delaware',FALSE),
('FL','Florida',FALSE),
('GA','Georgia',FALSE),
('HI','Hawaii',FALSE),
('ID','Idaho',FALSE),
('IL','Illinois',FALSE),
('IN','Indiana',FALSE),
('IA','Iowa',FALSE),
('KS','Kansas',FALSE),
('KY','Kentucky',FALSE),
('LA','Louisiana',FALSE),
('ME','Maine',FALSE),
('MD','Maryland',FALSE),
('MA','Massachusetts',FALSE),
('MI','Michigan',FALSE),
('MN','Minnesota',FALSE),
('MS','Mississippi',FALSE),
('MO','Missouri',FALSE),
('MT','Montana',FALSE),
('NE','Nebraska',FALSE),
('NV','Nevada',FALSE),
('NH','New Hampshire',FALSE),
('NJ','New Jersey',FALSE),
('NM','New Mexico',FALSE),
('NY','New York',FALSE),
('NC','North Carolina',FALSE),
('ND','North Dakota',FALSE),
('OH','Ohio',FALSE),
('OK','Oklahoma',FALSE),
('OR','Oregon',FALSE),
('PA','Pennsylvania',FALSE),
('RI','Rhode Island',FALSE),
('SC','South Carolina',FALSE),
('SD','South Dakota',FALSE),
('TN','Tennessee',FALSE),
('TX','Texas',FALSE),
('UT','Utah',FALSE),
('VT','Vermont',FALSE),
('VA','Virginia',FALSE),
('WA','Washington',FALSE),
('WV','West Virginia',FALSE),
('WI','Wisconsin',FALSE),
('WY','Wyoming',FALSE),
('DC','District of Columbia',FALSE),
('PR','Puerto Rico',TRUE),
('VI','U.S. Virgin Islands',TRUE),
('GU','Guam',TRUE),
('AS','American Samoa',TRUE),
('MP','Northern Mariana Islands',TRUE);

-- ============================================================================
-- Complaint Statuses
-- ============================================================================
INSERT INTO complaint_statuses (code, name, description, sort_order, is_terminal) VALUES
('DRAFT',              'Draft',                'Complaint in progress, not yet submitted',          1, FALSE),
('SUBMITTED',          'Submitted',            'Complaint has been submitted to CMS',               2, FALSE),
('RECEIVED',           'Complaint Received',   'Complaint received and queued for review',          3, FALSE),
('UNDER_REVIEW',       'Under Review',         'NSG Enforcement Team is reviewing the complaint',   4, FALSE),
('PENDING_FAE',        'Pending FAE Response', 'Awaiting response from the Filed-Against Entity',   5, FALSE),
('WITHDRAWAL_PENDING', 'Withdrawal Pending',   'Withdrawal requested, awaiting decision',           6, FALSE),
('WITHDRAWN',          'Withdrawn',            'Complaint withdrawn',                                7, TRUE),
('REFERRED_OCR',       'Referred to OCR',      'Referred to Office for Civil Rights (HIPAA Privacy)', 8, TRUE),
('CLOSED',             'Closed',               'Complaint resolved and closed',                      9, TRUE);

-- ============================================================================
-- Roles
-- ============================================================================
INSERT INTO roles (code, name, description) VALUES
('END_USER',          'End User',                'Standard registered complainant'),
('FAE_USER',          'Filed-Against Entity',    'Representative of an entity named in a complaint'),
('HELP_DESK',         'Help Desk Agent',         'Customer support staff'),
('NSG_INVESTIGATOR',  'NSG Investigator',        'CMS investigator handling complaints'),
('ADMIN',             'Administrator',           'Full system access');

-- ============================================================================
-- Security Questions
-- ============================================================================
INSERT INTO security_questions (question_text) VALUES
('What was the name of your first pet?'),
('In what city were you born?'),
('What is your mother''s maiden name?'),
('What was the name of your first school?'),
('What is the make of your first car?'),
('What is your favorite book?'),
('What is the name of the street you grew up on?'),
('What was your childhood nickname?');

-- ============================================================================
-- Compliance Review Phases
-- ============================================================================
INSERT INTO compliance_review_phases (phase_id, name, sort_order, description) VALUES
(1, 'Pre-Compliance Review Phase',     1, 'Entity is notified and registers to participate. Initial information is collected, including demographic and organization details, along with specifics on the HIPAA X12 EDI transactions conducted by the entity. A training session is held to provide an overview of the process.'),
(2, 'Compliance Review Package Phase', 2, 'Following the training session, the Compliance Review Team prepares and sends a formal request for compliance review artifacts. The selected entity gathers and submits all requested documents for evaluation.'),
(3, 'Conduct Compliance Review Phase', 3, 'The Compliance Review Team reviews and tests received artifacts, documenting any identified violations. A Notice of Draft Findings summarizing the discovered violations is issued. The participating entity is given the opportunity to respond.'),
(4, 'Corrective Action Phase',         4, 'If violations require corrective action, a Notice of Corrective Action Plan (CAP) is issued. The entity completes the CAP, outlining steps to remediate each violation with milestones. Once submitted and approved, the Review Team monitors progress.'),
(5, 'Closeout Phase',                  5, 'After all CAP milestones have been met, the participating entity provides verification that violations have been successfully remediated. Once verified, a Notice of Compliance Review Closure is issued.');