-- ============================================================================
-- ASETT Database Schema (In-House Build)
-- MySQL 8.0+
-- Authentication: Email/Password + Email MFA + Guest verification
-- ============================================================================

CREATE DATABASE IF NOT EXISTS asett_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE asett_db;

SET FOREIGN_KEY_CHECKS = 0;

-- ============================================================================
-- SECTION 1: LOOKUP / REFERENCE TABLES
-- ============================================================================

CREATE TABLE complaint_types (
    complaint_type_id    TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    code                 VARCHAR(50)  NOT NULL UNIQUE,
    name                 VARCHAR(100) NOT NULL,
    description          TEXT,
    is_active            BOOLEAN DEFAULT TRUE,
    sort_order           TINYINT UNSIGNED DEFAULT 0,
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

CREATE TABLE transaction_types (
    transaction_type_id  SMALLINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    complaint_type_id    TINYINT UNSIGNED NOT NULL,
    code                 VARCHAR(50)  NOT NULL,
    name                 VARCHAR(150) NOT NULL,
    is_active            BOOLEAN DEFAULT TRUE,
    sort_order           TINYINT UNSIGNED DEFAULT 0,
    FOREIGN KEY (complaint_type_id) REFERENCES complaint_types(complaint_type_id),
    UNIQUE KEY uk_txn_code (complaint_type_id, code)
) ENGINE=InnoDB;

CREATE TABLE attachment_types (
    attachment_type_id   TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    name                 VARCHAR(100) NOT NULL UNIQUE,
    sort_order           TINYINT UNSIGNED DEFAULT 0,
    is_active            BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE allowed_file_types (
    file_type_id         TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    extension            VARCHAR(10)  NOT NULL UNIQUE,
    mime_type            VARCHAR(100) NOT NULL,
    description          VARCHAR(255),
    max_size_mb          INT UNSIGNED DEFAULT 25,
    is_active            BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE organization_types (
    org_type_id          TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    code                 VARCHAR(50)  NOT NULL UNIQUE,
    name                 VARCHAR(100) NOT NULL,
    sort_order           TINYINT UNSIGNED DEFAULT 0,
    is_active            BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE titles (
    title_id             TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    name                 VARCHAR(20) NOT NULL UNIQUE,
    sort_order           TINYINT UNSIGNED DEFAULT 0,
    is_active            BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE states (
    state_id             TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    code                 CHAR(2)      NOT NULL UNIQUE,
    name                 VARCHAR(50)  NOT NULL,
    is_territory         BOOLEAN DEFAULT FALSE
) ENGINE=InnoDB;

CREATE TABLE complaint_statuses (
    status_id            TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    code                 VARCHAR(50)  NOT NULL UNIQUE,
    name                 VARCHAR(100) NOT NULL,
    description          TEXT,
    sort_order           TINYINT UNSIGNED DEFAULT 0,
    is_terminal          BOOLEAN DEFAULT FALSE,
    is_active            BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE roles (
    role_id              TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    code                 VARCHAR(50)  NOT NULL UNIQUE,
    name                 VARCHAR(100) NOT NULL,
    description          TEXT,
    is_active            BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE security_questions (
    question_id          TINYINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    question_text        VARCHAR(255) NOT NULL UNIQUE,
    is_active            BOOLEAN DEFAULT TRUE
) ENGINE=InnoDB;


-- ============================================================================
-- SECTION 2: USER & AUTHENTICATION
-- ============================================================================

CREATE TABLE users (
    user_id              BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    email                VARCHAR(255) NOT NULL UNIQUE,
    email_verified       BOOLEAN DEFAULT FALSE,
    email_verified_at    TIMESTAMP NULL,

    password_hash        VARCHAR(255) NOT NULL,
    password_changed_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    must_change_password BOOLEAN DEFAULT FALSE,

    title_id             TINYINT UNSIGNED,
    first_name           VARCHAR(50)  NOT NULL,
    middle_initial       VARCHAR(5),
    last_name            VARCHAR(50)  NOT NULL,
    date_of_birth        DATE,

    phone_number         VARCHAR(20),
    cell_phone           VARCHAR(20),

    is_active            BOOLEAN DEFAULT TRUE,
    is_locked            BOOLEAN DEFAULT FALSE,
    locked_reason        VARCHAR(255),
    locked_until         TIMESTAMP NULL,
    failed_login_count   TINYINT UNSIGNED DEFAULT 0,

    mfa_required         BOOLEAN DEFAULT TRUE,

    terms_accepted_at    TIMESTAMP NULL,
    terms_version        VARCHAR(20),

    last_login_at        TIMESTAMP NULL,
    last_login_ip        VARCHAR(45),
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    deleted_at           TIMESTAMP NULL,

    FOREIGN KEY (title_id) REFERENCES titles(title_id),
    INDEX idx_email (email),
    INDEX idx_active (is_active, is_locked),
    INDEX idx_deleted (deleted_at)
) ENGINE=InnoDB;

CREATE TABLE user_roles (
    user_id              BIGINT UNSIGNED NOT NULL,
    role_id              TINYINT UNSIGNED NOT NULL,
    assigned_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    assigned_by          BIGINT UNSIGNED,
    PRIMARY KEY (user_id, role_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (role_id) REFERENCES roles(role_id),
    FOREIGN KEY (assigned_by) REFERENCES users(user_id) ON DELETE SET NULL
) ENGINE=InnoDB;

CREATE TABLE user_security_answers (
    user_id              BIGINT UNSIGNED NOT NULL,
    question_id          TINYINT UNSIGNED NOT NULL,
    answer_hash          VARCHAR(255) NOT NULL,
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (user_id, question_id),
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (question_id) REFERENCES security_questions(question_id)
) ENGINE=InnoDB;

CREATE TABLE email_verification_tokens (
    token_id             BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    user_id              BIGINT UNSIGNED NOT NULL,
    email                VARCHAR(255) NOT NULL,
    token_hash           VARCHAR(255) NOT NULL,
    purpose              ENUM('registration','email_change') NOT NULL,
    expires_at           TIMESTAMP NOT NULL,
    used_at              TIMESTAMP NULL,
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_token (token_hash),
    INDEX idx_expires (expires_at)
) ENGINE=InnoDB;

CREATE TABLE mfa_email_codes (
    code_id              BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    user_id              BIGINT UNSIGNED NOT NULL,
    challenge_id         VARCHAR(64) NOT NULL,
    numeric_code_hash    VARCHAR(255) NOT NULL,
    link_token_hash      VARCHAR(255) NOT NULL,
    purpose              ENUM('login','sensitive_action','password_reset') NOT NULL DEFAULT 'login',
    attempts             TINYINT UNSIGNED DEFAULT 0,
    max_attempts         TINYINT UNSIGNED DEFAULT 5,
    expires_at           TIMESTAMP NOT NULL,
    used_at              TIMESTAMP NULL,
    ip_address           VARCHAR(45),
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    UNIQUE KEY uk_challenge_id (challenge_id),
    INDEX idx_user_purpose (user_id, purpose),
    INDEX idx_expires (expires_at),
    INDEX idx_link_token (link_token_hash)
) ENGINE=InnoDB;

CREATE TABLE password_reset_tokens (
    token_id             BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    user_id              BIGINT UNSIGNED NOT NULL,
    token_hash           VARCHAR(255) NOT NULL,
    expires_at           TIMESTAMP NOT NULL,
    used_at              TIMESTAMP NULL,
    ip_address           VARCHAR(45),
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_token (token_hash),
    INDEX idx_expires (expires_at)
) ENGINE=InnoDB;

CREATE TABLE password_history (
    history_id           BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    user_id              BIGINT UNSIGNED NOT NULL,
    password_hash        VARCHAR(255) NOT NULL,
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_user_created (user_id, created_at)
) ENGINE=InnoDB;

CREATE TABLE sessions (
    session_id           VARCHAR(128) PRIMARY KEY,
    user_id              BIGINT UNSIGNED,
    guest_email          VARCHAR(255),
    refresh_token_hash   VARCHAR(255),
    ip_address           VARCHAR(45),
    user_agent           VARCHAR(500),
    device_info          JSON,
    mfa_verified         BOOLEAN DEFAULT FALSE,
    expires_at           TIMESTAMP NOT NULL,
    last_activity_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    revoked_at           TIMESTAMP NULL,
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    INDEX idx_user (user_id),
    INDEX idx_expires (expires_at),
    INDEX idx_revoked (revoked_at)
) ENGINE=InnoDB;

CREATE TABLE login_attempts (
    attempt_id           BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    email                VARCHAR(255),
    user_id              BIGINT UNSIGNED,
    success              BOOLEAN NOT NULL,
    failure_reason       VARCHAR(100),
    ip_address           VARCHAR(45),
    user_agent           VARCHAR(500),
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    INDEX idx_email_created (email, created_at),
    INDEX idx_ip_created (ip_address, created_at)
) ENGINE=InnoDB;

CREATE TABLE guest_verifications (
    verification_id      BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    email                VARCHAR(255) NOT NULL,
    verification_code_hash VARCHAR(255) NOT NULL,
    is_verified          BOOLEAN DEFAULT FALSE,
    verified_at          TIMESTAMP NULL,
    attempts             TINYINT UNSIGNED DEFAULT 0,
    max_attempts         TINYINT UNSIGNED DEFAULT 5,
    expires_at           TIMESTAMP NOT NULL,
    ip_address           VARCHAR(45),
    user_agent           VARCHAR(500),
    session_token        VARCHAR(255),
    session_expires_at   TIMESTAMP NULL,
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_email (email),
    INDEX idx_session_token (session_token),
    INDEX idx_expires (expires_at)
) ENGINE=InnoDB;


-- ============================================================================
-- SECTION 3: ADDRESSES (REUSABLE)
-- ============================================================================

CREATE TABLE addresses (
    address_id           BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    address_line_1       VARCHAR(255) NOT NULL,
    address_line_2       VARCHAR(255),
    city                 VARCHAR(100) NOT NULL,
    state_id             TINYINT UNSIGNED NOT NULL,
    zip_code             VARCHAR(10)  NOT NULL,
    zip_extension        VARCHAR(4),
    country              CHAR(2) DEFAULT 'US',

    usps_validated       BOOLEAN DEFAULT FALSE,
    usps_validated_at    TIMESTAMP NULL,
    usps_correction_offered BOOLEAN DEFAULT FALSE,
    usps_correction_accepted BOOLEAN DEFAULT FALSE,
    original_line_1      VARCHAR(255),
    original_line_2      VARCHAR(255),
    original_city        VARCHAR(100),
    original_zip         VARCHAR(10),

    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (state_id) REFERENCES states(state_id),
    INDEX idx_zip (zip_code)
) ENGINE=InnoDB;


-- ============================================================================
-- SECTION 4: COMPLAINTS (CORE)
-- ============================================================================

CREATE TABLE complaints (
    complaint_id         BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,

    tracking_id          VARCHAR(20)  UNIQUE,
    reference_number     VARCHAR(30)  UNIQUE,
    temporary_tracking_id VARCHAR(20) UNIQUE,

    user_id              BIGINT UNSIGNED,
    guest_verification_id BIGINT UNSIGNED,
    guest_email          VARCHAR(255),
    is_guest_submission  BOOLEAN DEFAULT FALSE,

    complaint_type_id    TINYINT UNSIGNED,
    transaction_type_id  SMALLINT UNSIGNED,

    complaint_description TEXT,
    incident_occurred_date DATE,
    previous_complaint_tracking_id VARCHAR(20),
    actions_taken_to_resolve TEXT,
    charging_fee_to_conduct_transaction BOOLEAN,

    consent_to_share_info BOOLEAN,

    status_id            TINYINT UNSIGNED NOT NULL,
    current_step         TINYINT UNSIGNED DEFAULT 1,
    completion_progress  VARCHAR(50),

    submission_date      TIMESTAMP NULL,

    withdrawal_requested BOOLEAN DEFAULT FALSE,
    withdrawal_requested_at TIMESTAMP NULL,
    withdrawal_reason    TEXT,
    withdrawal_approved  BOOLEAN NULL,
    withdrawal_decision_at TIMESTAMP NULL,
    withdrawal_decision_by BIGINT UNSIGNED,

    referred_to_ocr      BOOLEAN DEFAULT FALSE,
    referred_at          TIMESTAMP NULL,
    referral_notes       TEXT,

    assigned_to_user_id  BIGINT UNSIGNED,
    assigned_at          TIMESTAMP NULL,

    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_saved_at        TIMESTAMP NULL,

    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    FOREIGN KEY (guest_verification_id) REFERENCES guest_verifications(verification_id) ON DELETE SET NULL,
    FOREIGN KEY (complaint_type_id) REFERENCES complaint_types(complaint_type_id),
    FOREIGN KEY (transaction_type_id) REFERENCES transaction_types(transaction_type_id),
    FOREIGN KEY (status_id) REFERENCES complaint_statuses(status_id),
    FOREIGN KEY (withdrawal_decision_by) REFERENCES users(user_id) ON DELETE SET NULL,
    FOREIGN KEY (assigned_to_user_id) REFERENCES users(user_id) ON DELETE SET NULL,

    INDEX idx_tracking (tracking_id),
    INDEX idx_user (user_id),
    INDEX idx_status (status_id),
    INDEX idx_guest_email (guest_email),
    INDEX idx_submission_date (submission_date),
    INDEX idx_assigned (assigned_to_user_id)
) ENGINE=InnoDB;

CREATE TABLE complainants (
    complainant_id       BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    complaint_id         BIGINT UNSIGNED NOT NULL UNIQUE,

    title_id             TINYINT UNSIGNED,
    first_name           VARCHAR(50)  NOT NULL,
    middle_initial       VARCHAR(5),
    last_name            VARCHAR(50)  NOT NULL,

    organization_name    VARCHAR(200) NOT NULL,
    org_type_id          TINYINT UNSIGNED NOT NULL,
    org_type_other       VARCHAR(100),
    organization_role    VARCHAR(100),
    organization_phone   VARCHAR(20)  NOT NULL,

    address_id           BIGINT UNSIGNED NOT NULL,

    email                VARCHAR(255) NOT NULL,
    contact_phone        VARCHAR(20)  NOT NULL,
    cell_phone           VARCHAR(20),

    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id) ON DELETE CASCADE,
    FOREIGN KEY (title_id) REFERENCES titles(title_id),
    FOREIGN KEY (org_type_id) REFERENCES organization_types(org_type_id),
    FOREIGN KEY (address_id) REFERENCES addresses(address_id)
) ENGINE=InnoDB;

CREATE TABLE filed_against_entities (
    fae_id               BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    complaint_id         BIGINT UNSIGNED NOT NULL UNIQUE,

    fae_organization_name VARCHAR(200) NOT NULL,
    org_type_id          TINYINT UNSIGNED,

    organization_role    VARCHAR(100),
    title_id             TINYINT UNSIGNED NOT NULL,
    first_name           VARCHAR(50)  NOT NULL,
    middle_initial       VARCHAR(5),
    last_name            VARCHAR(50)  NOT NULL,

    address_id           BIGINT UNSIGNED NOT NULL,

    contact_email        VARCHAR(255) NOT NULL,
    phone_number         VARCHAR(20)  NOT NULL,
    cell_phone           VARCHAR(20),

    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id) ON DELETE CASCADE,
    FOREIGN KEY (org_type_id) REFERENCES organization_types(org_type_id),
    FOREIGN KEY (title_id) REFERENCES titles(title_id),
    FOREIGN KEY (address_id) REFERENCES addresses(address_id),
    INDEX idx_fae_name (fae_organization_name)
) ENGINE=InnoDB;


-- ============================================================================
-- SECTION 5: ATTACHMENTS
-- ============================================================================

CREATE TABLE complaint_attachments (
    attachment_id        BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    complaint_id         BIGINT UNSIGNED NOT NULL,
    attachment_type_id   TINYINT UNSIGNED NOT NULL,

    original_filename    VARCHAR(255) NOT NULL,
    stored_filename      VARCHAR(255) NOT NULL,
    storage_path         VARCHAR(500) NOT NULL,
    storage_provider     ENUM('local','s3','azure') DEFAULT 'local',
    file_size_bytes      BIGINT UNSIGNED NOT NULL,
    mime_type            VARCHAR(100) NOT NULL,
    file_extension       VARCHAR(10)  NOT NULL,
    file_hash_sha256     CHAR(64),

    uploaded_by_user_id  BIGINT UNSIGNED,
    uploaded_guest_email VARCHAR(255),
    uploaded_after_submission BOOLEAN DEFAULT FALSE,

    virus_scan_status    ENUM('pending','clean','infected','error','skipped') DEFAULT 'pending',
    virus_scan_at        TIMESTAMP NULL,
    virus_scan_result    VARCHAR(255),

    is_deleted           BOOLEAN DEFAULT FALSE,
    deleted_at           TIMESTAMP NULL,
    deleted_by           BIGINT UNSIGNED,

    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id) ON DELETE CASCADE,
    FOREIGN KEY (attachment_type_id) REFERENCES attachment_types(attachment_type_id),
    FOREIGN KEY (uploaded_by_user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    FOREIGN KEY (deleted_by) REFERENCES users(user_id) ON DELETE SET NULL,
    INDEX idx_complaint (complaint_id),
    INDEX idx_scan_status (virus_scan_status)
) ENGINE=InnoDB;


-- ============================================================================
-- SECTION 6: STATUS HISTORY & AUDIT
-- ============================================================================

CREATE TABLE complaint_status_history (
    history_id           BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    complaint_id         BIGINT UNSIGNED NOT NULL,
    from_status_id       TINYINT UNSIGNED,
    to_status_id         TINYINT UNSIGNED NOT NULL,
    changed_by_user_id   BIGINT UNSIGNED,
    notes                TEXT,
    changed_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id) ON DELETE CASCADE,
    FOREIGN KEY (from_status_id) REFERENCES complaint_statuses(status_id),
    FOREIGN KEY (to_status_id) REFERENCES complaint_statuses(status_id),
    FOREIGN KEY (changed_by_user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    INDEX idx_complaint (complaint_id),
    INDEX idx_changed_at (changed_at)
) ENGINE=InnoDB;

CREATE TABLE audit_log (
    audit_id             BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    user_id              BIGINT UNSIGNED,
    guest_email          VARCHAR(255),
    action               VARCHAR(100) NOT NULL,
    entity_type          VARCHAR(50),
    entity_id            BIGINT UNSIGNED,
    description          TEXT,
    ip_address           VARCHAR(45),
    user_agent           VARCHAR(500),
    request_data         JSON,
    response_status      VARCHAR(20),
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    INDEX idx_user (user_id),
    INDEX idx_entity (entity_type, entity_id),
    INDEX idx_action (action),
    INDEX idx_created (created_at)
) ENGINE=InnoDB;


-- ============================================================================
-- SECTION 7: NOTIFICATIONS
-- ============================================================================

CREATE TABLE notifications (
    notification_id      BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    complaint_id         BIGINT UNSIGNED,
    user_id              BIGINT UNSIGNED,
    recipient_email      VARCHAR(255) NOT NULL,
    notification_type    ENUM(
        'email_verification',
        'mfa_code',
        'password_reset',
        'complaint_submitted',
        'follow_up_acknowledgment',
        'status_update',
        'withdrawal_request',
        'withdrawal_decision',
        'request_for_information',
        'referral_to_ocr',
        'account_locked',
        'new_login_alert'
    ) NOT NULL,
    subject              VARCHAR(255),
    body_text            TEXT,
    body_html            TEXT,
    sent_at              TIMESTAMP NULL,
    delivery_status      ENUM('pending','sent','failed','bounced','queued') DEFAULT 'pending',
    delivery_attempts    TINYINT UNSIGNED DEFAULT 0,
    error_message        TEXT,
    external_message_id  VARCHAR(255),
    created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id) ON DELETE SET NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    INDEX idx_complaint (complaint_id),
    INDEX idx_status (delivery_status),
    INDEX idx_recipient (recipient_email)
) ENGINE=InnoDB;


-- ============================================================================
-- SECTION 8: HIPAA TRANSACTION TESTING
-- ============================================================================

CREATE TABLE transaction_tests (
    test_id              BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    user_id              BIGINT UNSIGNED NOT NULL,
    complaint_id         BIGINT UNSIGNED,
    transaction_format   ENUM('ASC_X12_5010','NCPDP_D0') NOT NULL,
    test_filename        VARCHAR(255),
    stored_path          VARCHAR(500),
    test_status          ENUM('uploaded','processing','passed','failed','error') DEFAULT 'uploaded',
    error_report_path    VARCHAR(500),
    result_summary       JSON,
    submitted_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at         TIMESTAMP NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (complaint_id) REFERENCES complaints(complaint_id) ON DELETE SET NULL,
    INDEX idx_user (user_id),
    INDEX idx_status (test_status)
) ENGINE=InnoDB;


-- ============================================================================
-- SECTION 9: COMPLIANCE REVIEW
-- ============================================================================

CREATE TABLE compliance_review_phases (
    phase_id             TINYINT UNSIGNED PRIMARY KEY,
    name                 VARCHAR(100) NOT NULL,
    description          TEXT,
    sort_order           TINYINT UNSIGNED
) ENGINE=InnoDB;

CREATE TABLE compliance_reviews (
    review_id            BIGINT UNSIGNED PRIMARY KEY AUTO_INCREMENT,
    entity_name          VARCHAR(200) NOT NULL,
    entity_user_id       BIGINT UNSIGNED,
    current_phase_id     TINYINT UNSIGNED NOT NULL DEFAULT 1,
    started_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    closed_at            TIMESTAMP NULL,
    notice_of_findings_at TIMESTAMP NULL,
    cap_issued_at        TIMESTAMP NULL,
    cap_completed_at     TIMESTAMP NULL,
    closure_notice_at    TIMESTAMP NULL,
    notes                TEXT,
    FOREIGN KEY (entity_user_id) REFERENCES users(user_id) ON DELETE SET NULL,
    FOREIGN KEY (current_phase_id) REFERENCES compliance_review_phases(phase_id)
) ENGINE=InnoDB;


-- ============================================================================
-- SECTION 10: VIEWS
-- ============================================================================

CREATE OR REPLACE VIEW v_submitted_complaints AS
SELECT
    c.complaint_id,
    c.tracking_id,
    c.user_id,
    ct.name AS complaint_type,
    cs.name AS status,
    cs.code AS status_code,
    DATE(c.submission_date) AS submission_date,
    DATE(c.updated_at) AS last_updated_date
FROM complaints c
JOIN complaint_types ct ON c.complaint_type_id = ct.complaint_type_id
JOIN complaint_statuses cs ON c.status_id = cs.status_id
WHERE c.submission_date IS NOT NULL;

CREATE OR REPLACE VIEW v_draft_complaints AS
SELECT
    c.complaint_id,
    c.temporary_tracking_id,
    c.user_id,
    COALESCE(ct.name, 'Not Selected') AS complaint_type,
    c.completion_progress,
    c.current_step,
    DATE(c.created_at) AS date_of_creation,
    DATE(c.last_saved_at) AS last_saved_date
FROM complaints c
LEFT JOIN complaint_types ct ON c.complaint_type_id = ct.complaint_type_id
JOIN complaint_statuses cs ON c.status_id = cs.status_id
WHERE cs.code = 'DRAFT';

SET FOREIGN_KEY_CHECKS = 1;