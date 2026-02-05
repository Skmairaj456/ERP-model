-- PP ERP — Full schema for Supabase SQL Editor
-- Copy-paste this entire file into Supabase Dashboard → SQL Editor → New query → Run

-- Enable UUID generation (Supabase usually has this)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- =============================================================================
-- 1. tenant
-- =============================================================================
CREATE TABLE IF NOT EXISTS tenant (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    slug VARCHAR(64) NOT NULL UNIQUE,
    name VARCHAR(256) NOT NULL,
    plan VARCHAR(32) NOT NULL DEFAULT 'starter',
    settings JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_tenant_slug ON tenant(slug);

-- =============================================================================
-- 2. app_user (per-tenant authentication)
-- =============================================================================
CREATE TABLE IF NOT EXISTS app_user (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    email VARCHAR(256) NOT NULL,
    password_hash VARCHAR(256) NOT NULL,
    name VARCHAR(256),
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(email, tenant_id)
);
CREATE INDEX IF NOT EXISTS idx_app_user_tenant ON app_user(tenant_id);
CREATE INDEX IF NOT EXISTS idx_app_user_email ON app_user(email);

-- =============================================================================
-- 2b. role (per-tenant RBAC)
-- =============================================================================
CREATE TABLE IF NOT EXISTS role (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    name VARCHAR(64) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(tenant_id, name)
);
CREATE INDEX IF NOT EXISTS idx_role_tenant ON role(tenant_id);

-- =============================================================================
-- 2c. user_role (user <-> role many-to-many)
-- =============================================================================
CREATE TABLE IF NOT EXISTS user_role (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES app_user(id) ON DELETE CASCADE,
    role_id UUID NOT NULL REFERENCES role(id) ON DELETE CASCADE,
    UNIQUE(user_id, role_id)
);
CREATE INDEX IF NOT EXISTS idx_user_role_user ON user_role(user_id);
CREATE INDEX IF NOT EXISTS idx_user_role_role ON user_role(role_id);

-- =============================================================================
-- 2d. role_permission (role -> permission string)
-- =============================================================================
CREATE TABLE IF NOT EXISTS role_permission (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    role_id UUID NOT NULL REFERENCES role(id) ON DELETE CASCADE,
    permission VARCHAR(128) NOT NULL,
    UNIQUE(role_id, permission)
);
CREATE INDEX IF NOT EXISTS idx_role_permission_role ON role_permission(role_id);

-- =============================================================================
-- 3. party
-- =============================================================================
CREATE TABLE IF NOT EXISTS party (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    type VARCHAR(32) NOT NULL DEFAULT 'organization',
    name VARCHAR(256) NOT NULL,
    legal_name VARCHAR(256),
    email VARCHAR(256),
    phone VARCHAR(64),
    address JSONB,
    gstin VARCHAR(32),
    pan VARCHAR(16),
    tax_status VARCHAR(32),
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by UUID
);
CREATE INDEX IF NOT EXISTS idx_party_tenant ON party(tenant_id);
CREATE INDEX IF NOT EXISTS idx_party_email ON party(email);
CREATE INDEX IF NOT EXISTS idx_party_gstin ON party(gstin);

-- =============================================================================
-- 3. party_role
-- =============================================================================
CREATE TABLE IF NOT EXISTS party_role (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    party_id UUID NOT NULL REFERENCES party(id) ON DELETE CASCADE,
    role VARCHAR(32) NOT NULL,
    effective_from VARCHAR(32),
    effective_to VARCHAR(32),
    metadata JSONB
);
CREATE INDEX IF NOT EXISTS idx_party_role_tenant ON party_role(tenant_id);

-- =============================================================================
-- 4. product
-- =============================================================================
CREATE TABLE IF NOT EXISTS product (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    sku VARCHAR(64) NOT NULL,
    name VARCHAR(256) NOT NULL,
    type VARCHAR(32) NOT NULL DEFAULT 'goods',
    unit VARCHAR(16) NOT NULL DEFAULT 'pcs',
    default_price NUMERIC(18, 4),
    tax_code VARCHAR(32),
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_product_tenant ON product(tenant_id);
CREATE INDEX IF NOT EXISTS idx_product_sku ON product(sku);

-- =============================================================================
-- 5. warehouse
-- =============================================================================
CREATE TABLE IF NOT EXISTS warehouse (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    code VARCHAR(32) NOT NULL,
    name VARCHAR(128) NOT NULL,
    address JSONB,
    is_default BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_warehouse_tenant ON warehouse(tenant_id);

-- =============================================================================
-- 6. workflow_definition
-- =============================================================================
CREATE TABLE IF NOT EXISTS workflow_definition (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    key VARCHAR(64) NOT NULL,
    name VARCHAR(128) NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    definition JSONB NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_workflow_def_tenant ON workflow_definition(tenant_id);
CREATE INDEX IF NOT EXISTS idx_workflow_def_key ON workflow_definition(key);

-- =============================================================================
-- 7. workflow_instance
-- =============================================================================
CREATE TABLE IF NOT EXISTS workflow_instance (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    workflow_definition_id UUID NOT NULL REFERENCES workflow_definition(id) ON DELETE CASCADE,
    entity_type VARCHAR(64) NOT NULL,
    entity_id UUID NOT NULL,
    current_state VARCHAR(64) NOT NULL,
    context JSONB,
    started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    completed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_workflow_inst_tenant ON workflow_instance(tenant_id);
CREATE INDEX IF NOT EXISTS idx_workflow_inst_entity ON workflow_instance(entity_type, entity_id);

-- =============================================================================
-- 8. transaction
-- =============================================================================
CREATE TABLE IF NOT EXISTS transaction (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    org_id UUID REFERENCES tenant(id) ON DELETE SET NULL,
    type VARCHAR(32) NOT NULL,
    number VARCHAR(64) NOT NULL,
    party_id UUID REFERENCES party(id) ON DELETE SET NULL,
    date DATE NOT NULL,
    due_date DATE,
    status VARCHAR(32) NOT NULL DEFAULT 'draft',
    workflow_instance_id UUID REFERENCES workflow_instance(id) ON DELETE SET NULL,
    source_transaction_id UUID REFERENCES transaction(id) ON DELETE SET NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'INR',
    total_amount NUMERIC(18, 2) NOT NULL DEFAULT 0,
    tax_amount NUMERIC(18, 2) NOT NULL DEFAULT 0,
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by UUID
);
CREATE INDEX IF NOT EXISTS idx_transaction_tenant ON transaction(tenant_id);
CREATE INDEX IF NOT EXISTS idx_transaction_type ON transaction(type);
CREATE INDEX IF NOT EXISTS idx_transaction_status ON transaction(status);
CREATE INDEX IF NOT EXISTS idx_transaction_number ON transaction(number);

-- =============================================================================
-- 9. transaction_line
-- =============================================================================
CREATE TABLE IF NOT EXISTS transaction_line (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    transaction_id UUID NOT NULL REFERENCES transaction(id) ON DELETE CASCADE,
    sequence INTEGER NOT NULL DEFAULT 0,
    type VARCHAR(32) NOT NULL DEFAULT 'item',
    product_id UUID REFERENCES product(id) ON DELETE SET NULL,
    description VARCHAR(512),
    quantity NUMERIC(18, 4) NOT NULL DEFAULT 1,
    unit VARCHAR(16) NOT NULL DEFAULT 'pcs',
    unit_price NUMERIC(18, 4) NOT NULL DEFAULT 0,
    amount NUMERIC(18, 2) NOT NULL DEFAULT 0,
    tax_code VARCHAR(32),
    metadata JSONB
);
CREATE INDEX IF NOT EXISTS idx_transaction_line_tenant ON transaction_line(tenant_id);

-- =============================================================================
-- 10. stock
-- =============================================================================
CREATE TABLE IF NOT EXISTS stock (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES product(id) ON DELETE CASCADE,
    warehouse_id UUID NOT NULL REFERENCES warehouse(id) ON DELETE CASCADE,
    quantity NUMERIC(18, 4) NOT NULL DEFAULT 0,
    reserved_quantity NUMERIC(18, 4) NOT NULL DEFAULT 0,
    unit VARCHAR(16) NOT NULL DEFAULT 'pcs',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE(tenant_id, product_id, warehouse_id)
);
CREATE INDEX IF NOT EXISTS idx_stock_tenant ON stock(tenant_id);

-- =============================================================================
-- 11. stock_movement
-- =============================================================================
CREATE TABLE IF NOT EXISTS stock_movement (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    product_id UUID NOT NULL REFERENCES product(id) ON DELETE CASCADE,
    warehouse_id UUID NOT NULL REFERENCES warehouse(id) ON DELETE CASCADE,
    type VARCHAR(32) NOT NULL,
    quantity NUMERIC(18, 4) NOT NULL,
    reference_type VARCHAR(64),
    reference_id UUID,
    created_by UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_stock_movement_tenant ON stock_movement(tenant_id);

-- =============================================================================
-- 12. workflow_instance_history
-- =============================================================================
CREATE TABLE IF NOT EXISTS workflow_instance_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    workflow_instance_id UUID NOT NULL REFERENCES workflow_instance(id) ON DELETE CASCADE,
    from_state VARCHAR(64) NOT NULL,
    to_state VARCHAR(64) NOT NULL,
    event VARCHAR(64) NOT NULL,
    actor_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_workflow_history_tenant ON workflow_instance_history(tenant_id);

-- =============================================================================
-- 13. lead
-- =============================================================================
CREATE TABLE IF NOT EXISTS lead (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    name VARCHAR(256) NOT NULL,
    email VARCHAR(256),
    phone VARCHAR(64),
    company_name VARCHAR(256),
    source VARCHAR(32) NOT NULL DEFAULT 'other',
    status VARCHAR(32) NOT NULL DEFAULT 'new',
    assigned_to_id UUID REFERENCES party(id) ON DELETE SET NULL,
    converted_party_id UUID REFERENCES party(id) ON DELETE SET NULL,
    converted_at TIMESTAMPTZ,
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by UUID
);
CREATE INDEX IF NOT EXISTS idx_lead_tenant ON lead(tenant_id);
CREATE INDEX IF NOT EXISTS idx_lead_status ON lead(status);

-- =============================================================================
-- 14. pipeline
-- =============================================================================
CREATE TABLE IF NOT EXISTS pipeline (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    name VARCHAR(128) NOT NULL,
    is_default BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_pipeline_tenant ON pipeline(tenant_id);

-- =============================================================================
-- 15. pipeline_stage
-- =============================================================================
CREATE TABLE IF NOT EXISTS pipeline_stage (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    pipeline_id UUID NOT NULL REFERENCES pipeline(id) ON DELETE CASCADE,
    name VARCHAR(64) NOT NULL,
    sequence INTEGER NOT NULL DEFAULT 0,
    is_won BOOLEAN NOT NULL DEFAULT false,
    is_lost BOOLEAN NOT NULL DEFAULT false
);
CREATE INDEX IF NOT EXISTS idx_pipeline_stage_tenant ON pipeline_stage(tenant_id);

-- =============================================================================
-- 16. deal
-- =============================================================================
CREATE TABLE IF NOT EXISTS deal (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    party_id UUID REFERENCES party(id) ON DELETE SET NULL,
    pipeline_id UUID NOT NULL REFERENCES pipeline(id) ON DELETE CASCADE,
    pipeline_stage_id UUID NOT NULL REFERENCES pipeline_stage(id) ON DELETE CASCADE,
    name VARCHAR(256) NOT NULL,
    value NUMERIC(18, 2) NOT NULL DEFAULT 0,
    currency VARCHAR(3) NOT NULL DEFAULT 'INR',
    expected_close_date DATE,
    closed_at TIMESTAMPTZ,
    source_transaction_id UUID REFERENCES transaction(id) ON DELETE SET NULL,
    assigned_to_id UUID REFERENCES party(id) ON DELETE SET NULL,
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_by UUID
);
CREATE INDEX IF NOT EXISTS idx_deal_tenant ON deal(tenant_id);

-- =============================================================================
-- 17. activity
-- =============================================================================
CREATE TABLE IF NOT EXISTS activity (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    type VARCHAR(32) NOT NULL DEFAULT 'other',
    subject VARCHAR(256) NOT NULL,
    description TEXT,
    due_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    entity_type VARCHAR(64) NOT NULL,
    entity_id UUID NOT NULL,
    assigned_to_id UUID REFERENCES party(id) ON DELETE SET NULL,
    created_by_id UUID REFERENCES party(id) ON DELETE SET NULL,
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_activity_tenant ON activity(tenant_id);
CREATE INDEX IF NOT EXISTS idx_activity_entity ON activity(entity_type, entity_id);

-- =============================================================================
-- 18. payment_allocation
-- =============================================================================
CREATE TABLE IF NOT EXISTS payment_allocation (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    payment_id UUID NOT NULL REFERENCES transaction(id) ON DELETE CASCADE,
    transaction_id UUID NOT NULL REFERENCES transaction(id) ON DELETE CASCADE,
    amount_allocated NUMERIC(18, 2) NOT NULL,
    currency VARCHAR(3) NOT NULL DEFAULT 'INR',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_payment_allocation_tenant ON payment_allocation(tenant_id);

-- =============================================================================
-- 19. account
-- =============================================================================
CREATE TABLE IF NOT EXISTS account (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    code VARCHAR(32) NOT NULL,
    name VARCHAR(256) NOT NULL,
    type VARCHAR(32) NOT NULL,
    parent_id UUID REFERENCES account(id) ON DELETE SET NULL,
    is_system BOOLEAN NOT NULL DEFAULT false,
    metadata JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_account_tenant ON account(tenant_id);
CREATE INDEX IF NOT EXISTS idx_account_code ON account(code);

-- =============================================================================
-- 20. journal_line
-- =============================================================================
CREATE TABLE IF NOT EXISTS journal_line (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID NOT NULL REFERENCES tenant(id) ON DELETE CASCADE,
    transaction_id UUID NOT NULL REFERENCES transaction(id) ON DELETE CASCADE,
    account_id UUID NOT NULL REFERENCES account(id) ON DELETE CASCADE,
    debit NUMERIC(18, 2) NOT NULL DEFAULT 0,
    credit NUMERIC(18, 2) NOT NULL DEFAULT 0,
    narrative VARCHAR(512),
    reference_type VARCHAR(64),
    reference_id UUID,
    sequence INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_journal_line_tenant ON journal_line(tenant_id);

-- =============================================================================
-- Seed: one tenant (optional — run if you want sample data)
-- =============================================================================
-- INSERT INTO tenant (id, slug, name, plan) VALUES (uuid_generate_v4(), 'acme', 'Acme Inc', 'starter');
