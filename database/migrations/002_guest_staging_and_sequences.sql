-- =====================================================================
-- Migration 002: Guest staging attachments + complaint sequences
-- =====================================================================
-- Phase 4.1.c.1 — supports two-phase attachment upload (Option A) and
-- per-year complaint tracking IDs in CM-YY-NNNNN format (Option B1).
--
-- Path A discipline: this file is run against the live DB, then
-- 01-schema.sql is updated to mirror the resulting state.
-- =====================================================================

USE asett_db;

-- ---------------------------------------------------------------------
-- guest_staged_attachments
-- ---------------------------------------------------------------------
-- Holds uploaded files for a guest session before the complaint is
-- submitted. On POST /api/v1/complaints, rows scoped to the submitting
-- verification_id are promoted into complaint_attachments and deleted
-- from this table inside the same transaction.
--
-- Scoping: every row belongs to exactly one guest_verifications row.
-- ON DELETE CASCADE means if the verification row is purged, its
-- staged uploads go with it.
--
-- Expiry: expires_at mirrors the parent guest_verifications session
-- window (30 min). A background sweep (deferred, not in showcase) can
-- delete WHERE expires_at < NOW(). For the showcase, orphaned rows are
-- harmless; storage_key cleanup happens at promotion time.
-- ---------------------------------------------------------------------
CREATE TABLE guest_staged_attachments (
    staged_attachment_id    BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    verification_id         BIGINT UNSIGNED NOT NULL,

    -- File metadata (mirrors complaint_attachments shape so promotion
    -- is a straight column copy)
    original_filename       VARCHAR(255)    NOT NULL,
    stored_filename         VARCHAR(255)    NOT NULL,
    file_extension          VARCHAR(10)     NOT NULL,
    mime_type               VARCHAR(127)    NOT NULL,
    file_size_bytes         BIGINT UNSIGNED NOT NULL,
    sha256_hex              CHAR(64)        NOT NULL,

    -- Storage location
    storage_provider        ENUM('local','s3') NOT NULL DEFAULT 'local',
    storage_key             VARCHAR(512)    NOT NULL,

    -- Virus scan: showcase ships with 'skipped'; field is here so the
    -- promotion code path doesn't need to change when scanning lands.
    virus_scan_status       ENUM('pending','clean','infected','skipped')
                            NOT NULL DEFAULT 'skipped',

    -- Optional: which attachment_type the guest tagged this as. Nullable
    -- because the upload endpoint may run before the type is chosen.
    attachment_type_id      TINYINT UNSIGNED NULL,

    -- Lifecycle
    expires_at              TIMESTAMP       NOT NULL,
    created_at              TIMESTAMP       NOT NULL DEFAULT CURRENT_TIMESTAMP,

    PRIMARY KEY (staged_attachment_id),

    CONSTRAINT fk_gsa_verification
        FOREIGN KEY (verification_id)
        REFERENCES guest_verifications (verification_id)
        ON DELETE CASCADE,

    CONSTRAINT fk_gsa_attachment_type
        FOREIGN KEY (attachment_type_id)
        REFERENCES attachment_types (attachment_type_id)
        ON DELETE RESTRICT,

    -- Lookups during complaint submit ("give me all staged for this session")
    INDEX idx_gsa_verification (verification_id),

    -- Future sweep job: DELETE WHERE expires_at < NOW()
    INDEX idx_gsa_expires_at (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- ---------------------------------------------------------------------
-- complaint_sequences
-- ---------------------------------------------------------------------
-- One row per calendar year. last_value is the most recently issued
-- sequence number for that year. Tracking ID format: CM-YY-NNNNN where
-- YY is two-digit year and NNNNN is the zero-padded sequence (so 99999
-- complaints per year before format strain — fine for showcase).
--
-- Concurrency: the service layer must use one of these patterns inside
-- the same transaction as the complaint INSERT:
--
--   Pattern A (recommended, atomic upsert):
--     INSERT INTO complaint_sequences (year, last_value)
--     VALUES (:yy, 1)
--     ON DUPLICATE KEY UPDATE last_value = last_value + 1;
--     SELECT last_value FROM complaint_sequences WHERE year = :yy;
--
--   Pattern B (explicit lock):
--     SELECT last_value FROM complaint_sequences
--     WHERE year = :yy FOR UPDATE;
--     UPDATE complaint_sequences SET last_value = last_value + 1
--     WHERE year = :yy;
--
-- Pattern A is preferred — single statement, handles the "first complaint
-- of the year" case without a separate INSERT, and InnoDB's row lock on
-- the unique key serializes concurrent inserts cleanly.
-- ---------------------------------------------------------------------
CREATE TABLE complaint_sequences (
    `year`            SMALLINT UNSIGNED NOT NULL,
    last_value      INT UNSIGNED      NOT NULL DEFAULT 0,
    created_at      TIMESTAMP         NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP         NOT NULL
                                      DEFAULT CURRENT_TIMESTAMP
                                      ON UPDATE CURRENT_TIMESTAMP,

    PRIMARY KEY (`year`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- =====================================================================
-- End of migration 002
-- =====================================================================