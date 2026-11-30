CREATE SCHEMA IF NOT EXISTS banking;

CREATE TABLE IF NOT EXISTS banking.customers (
    customer_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,

    email VARCHAR(255) NOT NULL UNIQUE,
    phone VARCHAR(30) UNIQUE,

    date_of_birth DATE,

    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_customer_status
        CHECK (status IN ('ACTIVE', 'SUSPENDED', 'CLOSED'))
);

CREATE TABLE IF NOT EXISTS banking.accounts (
    account_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    customer_id BIGINT NOT NULL,

    account_number VARCHAR(20) NOT NULL UNIQUE,

    account_type VARCHAR(20) NOT NULL,

    currency CHAR(3) NOT NULL DEFAULT 'EGP',

    balance NUMERIC(19, 4) NOT NULL DEFAULT 0.0000,

    status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_account_customer
        FOREIGN KEY (customer_id)
        REFERENCES banking.customers(customer_id),

    CONSTRAINT chk_account_type
        CHECK (account_type IN ('SAVINGS', 'CURRENT')),

    CONSTRAINT chk_account_status
        CHECK (status IN ('ACTIVE', 'FROZEN', 'CLOSED')),

    CONSTRAINT chk_account_balance
        CHECK (balance >= 0),

    CONSTRAINT chk_account_currency
        CHECK (currency ~ '^[A-Z]{3}$')
);

CREATE TABLE IF NOT EXISTS banking.transfers (
    transfer_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    source_account_id BIGINT NOT NULL,
    destination_account_id BIGINT NOT NULL,

    amount NUMERIC(19, 4) NOT NULL,

    currency CHAR(3) NOT NULL DEFAULT 'EGP',

    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',

    reference_number UUID NOT NULL DEFAULT gen_random_uuid(),

    idempotency_key UUID NOT NULL UNIQUE,

    description TEXT,

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,

    CONSTRAINT fk_transfer_source_account
        FOREIGN KEY (source_account_id)
        REFERENCES banking.accounts(account_id),

    CONSTRAINT fk_transfer_destination_account
        FOREIGN KEY (destination_account_id)
        REFERENCES banking.accounts(account_id),

    CONSTRAINT chk_transfer_amount
        CHECK (amount > 0),

    CONSTRAINT chk_transfer_different_accounts
        CHECK (source_account_id <> destination_account_id),

    CONSTRAINT chk_transfer_status
        CHECK (status IN ('PENDING', 'COMPLETED', 'FAILED')),

    CONSTRAINT chk_transfer_currency
        CHECK (currency ~ '^[A-Z]{3}$'),

    CONSTRAINT chk_transfer_completion_time
        CHECK (
            (status = 'COMPLETED' AND completed_at IS NOT NULL)
            OR
            (status <> 'COMPLETED')
        )
);

CREATE TABLE IF NOT EXISTS banking.ledger_transactions (
    ledger_transaction_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    transfer_id BIGINT,
    reversal_of BIGINT,

    transaction_type VARCHAR(30) NOT NULL,

    status VARCHAR(20) NOT NULL DEFAULT 'PENDING',

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    posted_at TIMESTAMPTZ,

    CONSTRAINT fk_ledger_transfer
        FOREIGN KEY (transfer_id)
        REFERENCES banking.transfers(transfer_id),

    CONSTRAINT fk_ledger_reversal
        FOREIGN KEY (reversal_of)
        REFERENCES banking.ledger_transactions(ledger_transaction_id),

    CONSTRAINT chk_ledger_transaction_type
        CHECK (
            transaction_type IN (
                'DEPOSIT',
                'WITHDRAWAL',
                'TRANSFER',
                'FEE'
            )
        ),

    CONSTRAINT chk_ledger_transaction_status
        CHECK (status IN ('PENDING', 'POSTED', 'REVERSED')),

    CONSTRAINT chk_ledger_posted_at
        CHECK (
            (status = 'POSTED' AND posted_at IS NOT NULL)
            OR
            (status <> 'POSTED' AND posted_at IS NULL)
        ),

    CONSTRAINT chk_ledger_reversal_reference
        CHECK (
            reversal_of IS NULL OR transfer_id IS NULL
        )
);


CREATE TABLE IF NOT EXISTS banking.ledger_entries (
    ledger_entry_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    ledger_transaction_id BIGINT NOT NULL,
    account_id BIGINT NOT NULL,

    entry_type VARCHAR(10) NOT NULL,

    amount NUMERIC(19, 4) NOT NULL,

    currency CHAR(3) NOT NULL DEFAULT 'EGP',

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_entry_ledger_transaction
        FOREIGN KEY (ledger_transaction_id)
        REFERENCES banking.ledger_transactions(ledger_transaction_id),

    CONSTRAINT fk_entry_account
        FOREIGN KEY (account_id)
        REFERENCES banking.accounts(account_id),

    CONSTRAINT chk_entry_type
        CHECK (entry_type IN ('DEBIT', 'CREDIT')),

    CONSTRAINT chk_entry_amount
        CHECK (amount > 0),

    CONSTRAINT chk_entry_currency
        CHECK (currency ~ '^[A-Z]{3}$')
);

-- Accounts
CREATE INDEX IF NOT EXISTS idx_accounts_customer_id
    ON banking.accounts(customer_id);

-- Transfers
CREATE INDEX IF NOT EXISTS idx_transfers_source_account
    ON banking.transfers(source_account_id);

CREATE INDEX IF NOT EXISTS idx_transfers_destination_account
    ON banking.transfers(destination_account_id);

CREATE INDEX IF NOT EXISTS idx_transfers_created_at
    ON banking.transfers(created_at);

-- Ledger transactions
CREATE INDEX IF NOT EXISTS idx_ledger_transactions_created_at
    ON banking.ledger_transactions(created_at);

-- One original ledger transaction per transfer
CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_original_transfer
    ON banking.ledger_transactions(transfer_id)
    WHERE reversal_of IS NULL
      AND transfer_id IS NOT NULL;

-- One reversal per original transaction
CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_reversal_reference
    ON banking.ledger_transactions(reversal_of)
    WHERE reversal_of IS NOT NULL;

-- Ledger entries
CREATE INDEX IF NOT EXISTS idx_ledger_entries_transaction_id
    ON banking.ledger_entries(ledger_transaction_id);

-- Efficient account transaction history
CREATE INDEX IF NOT EXISTS idx_ledger_entries_account_history
    ON banking.ledger_entries(account_id, created_at DESC);
