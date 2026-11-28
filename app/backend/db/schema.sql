-- ZeroFile PostgreSQL schema (reference). The app creates these tables automatically in Phase 1.
-- Privacy: no e-filing passwords, no OTP values, no full Aadhaar are ever stored.

CREATE TABLE users (
    id           VARCHAR(36) PRIMARY KEY,
    phone        VARCHAR(15) UNIQUE NOT NULL,
    name         VARCHAR(120),
    email        VARCHAR(200),
    language     VARCHAR(20) NOT NULL DEFAULT 'English',
    role         VARCHAR(20) NOT NULL DEFAULT 'customer',   -- customer | preparer | ca | admin
    pan_masked   VARCHAR(10),                               -- ABCDE****F
    is_active    BOOLEAN NOT NULL DEFAULT TRUE,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE otp_codes (
    id          VARCHAR(36) PRIMARY KEY,
    phone       VARCHAR(15) NOT NULL,
    code_hash   VARCHAR(128) NOT NULL,                      -- HMAC hash only
    expires_at  TIMESTAMPTZ NOT NULL,
    attempts    INTEGER NOT NULL DEFAULT 0,
    used        BOOLEAN NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_otp_phone ON otp_codes(phone);

CREATE TABLE consents (
    id          VARCHAR(36) PRIMARY KEY,
    user_id     VARCHAR(36) NOT NULL REFERENCES users(id),
    purpose     VARCHAR(50) NOT NULL,                       -- tax_filing | refund_tracking | ca_sharing | marketing
    version     VARCHAR(20) NOT NULL DEFAULT 'v1',
    granted_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    revoked_at  TIMESTAMPTZ
);

CREATE TABLE eligibility_checks (
    id          VARCHAR(36) PRIMARY KEY,
    user_id     VARCHAR(36) REFERENCES users(id),
    tax_year    VARCHAR(10) NOT NULL,
    inputs      JSONB NOT NULL,
    result      JSONB NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE filings (
    id                  VARCHAR(36) PRIMARY KEY,
    user_id             VARCHAR(36) NOT NULL REFERENCES users(id),
    tax_year            VARCHAR(10) NOT NULL,
    itr_form            VARCHAR(10) NOT NULL DEFAULT 'ITR-1',
    plan                VARCHAR(20) NOT NULL DEFAULT 'nil',
    plan_name           VARCHAR(80) NOT NULL,
    price_inr           INTEGER NOT NULL,
    triage              VARCHAR(10) NOT NULL DEFAULT 'green',  -- green | amber | red
    status              VARCHAR(30) NOT NULL DEFAULT 'draft',
    inputs              JSONB NOT NULL DEFAULT '{}',
    computation         JSONB NOT NULL DEFAULT '{}',
    refund_estimate     INTEGER NOT NULL DEFAULT 0,
    acknowledgement_no  VARCHAR(30),
    preparer_id         VARCHAR(36) REFERENCES users(id),
    ca_id               VARCHAR(36) REFERENCES users(id),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_filings_user ON filings(user_id);
CREATE INDEX ix_filings_status ON filings(status);

CREATE TABLE filing_events (
    id           VARCHAR(36) PRIMARY KEY,
    filing_id    VARCHAR(36) NOT NULL REFERENCES filings(id),
    actor_id     VARCHAR(36) REFERENCES users(id),
    actor_role   VARCHAR(20) NOT NULL DEFAULT 'system',
    from_status  VARCHAR(30),
    to_status    VARCHAR(30) NOT NULL,
    note         TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE payments (
    id                   VARCHAR(36) PRIMARY KEY,
    filing_id            VARCHAR(36) NOT NULL REFERENCES filings(id),
    amount_inr           INTEGER NOT NULL,
    provider             VARCHAR(20) NOT NULL DEFAULT 'dev',
    provider_order_id    VARCHAR(64) UNIQUE,
    provider_payment_id  VARCHAR(64),
    status               VARCHAR(20) NOT NULL DEFAULT 'created',
    created_at           TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE ca_requests (
    id              VARCHAR(36) PRIMARY KEY,
    user_id         VARCHAR(36) NOT NULL REFERENCES users(id),
    filing_id       VARCHAR(36) REFERENCES filings(id),
    topic           VARCHAR(80) NOT NULL,
    note            TEXT,
    preferred_time  VARCHAR(60),
    language        VARCHAR(20) NOT NULL DEFAULT 'English',
    status          VARCHAR(20) NOT NULL DEFAULT 'requested',
    ca_id           VARCHAR(36) REFERENCES users(id),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE agent_conversations (
    id          VARCHAR(36) PRIMARY KEY,
    user_id     VARCHAR(36) REFERENCES users(id),
    history     JSONB NOT NULL DEFAULT '[]',              -- PII-masked
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE audit_log (
    id          VARCHAR(36) PRIMARY KEY,
    actor_id    VARCHAR(36),
    action      VARCHAR(60) NOT NULL,
    entity      VARCHAR(40) NOT NULL,
    entity_id   VARCHAR(36),
    detail      JSONB NOT NULL DEFAULT '{}',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
