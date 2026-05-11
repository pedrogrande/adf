-- ============================================================
-- Project Manager Database Schema
-- Private schema: NO other agents can write to these tables
-- Only the Project Manager agent's toolkit has write access
-- ============================================================

CREATE SCHEMA IF NOT EXISTS project_manager;

-- ============================================================
-- Projects table
-- ============================================================
CREATE TABLE IF NOT EXISTS project_manager.projects (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL,
    description     TEXT,
    status          VARCHAR(50) NOT NULL DEFAULT 'active'
                        CHECK (status IN ('active', 'on_hold', 'completed', 'archived')),
    assignee        VARCHAR(255),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    due_date        TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    metadata        JSONB DEFAULT '{}'::jsonb
);

-- ============================================================
-- Tasks table (nestable via parent_task_id self-reference)
-- ============================================================
CREATE TABLE IF NOT EXISTS project_manager.tasks (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id      UUID NOT NULL REFERENCES project_manager.projects(id) ON DELETE RESTRICT,
    parent_task_id  UUID REFERENCES project_manager.tasks(id) ON DELETE RESTRICT,
    title           VARCHAR(500) NOT NULL,
    description     TEXT,
    status          VARCHAR(50) NOT NULL DEFAULT 'todo'
                        CHECK (status IN ('todo', 'in_progress', 'blocked', 'done', 'archived')),
    assignee        VARCHAR(255),
    depth           INTEGER NOT NULL DEFAULT 0,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    due_date        TIMESTAMPTZ,
    completed_at    TIMESTAMPTZ,
    metadata        JSONB DEFAULT '{}'::jsonb
);

-- ============================================================
-- Task dependencies (task A depends on task B)
-- ============================================================
CREATE TABLE IF NOT EXISTS project_manager.task_dependencies (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    task_id             UUID NOT NULL REFERENCES project_manager.tasks(id) ON DELETE CASCADE,
    depends_on_task_id  UUID NOT NULL REFERENCES project_manager.tasks(id) ON DELETE CASCADE,
    dependency_type     VARCHAR(50) NOT NULL DEFAULT 'blocks'
                            CHECK (dependency_type IN ('blocks', 'related_to')),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT no_self_dependency CHECK (task_id != depends_on_task_id),
    CONSTRAINT no_duplicate_dependency UNIQUE (task_id, depends_on_task_id)
);

-- ============================================================
-- Authorised agents (access control)
-- Only agents listed here can send instructions to the Project Manager
-- ============================================================
CREATE TABLE IF NOT EXISTS project_manager.authorised_agents (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id        VARCHAR(255) NOT NULL UNIQUE,
    agent_name      VARCHAR(255),
    permission      VARCHAR(50) NOT NULL DEFAULT 'read_write'
                        CHECK (permission IN ('read', 'read_write')),
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ============================================================
-- Agent instruction audit trail
-- CC-8 Assured Audit Trail at logged level
-- ============================================================
CREATE TABLE IF NOT EXISTS project_manager.agent_instructions (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    agent_id        VARCHAR(255) NOT NULL,
    instruction     TEXT NOT NULL,
    instruction_type VARCHAR(50) NOT NULL
                        CHECK (instruction_type IN ('create', 'update', 'archive', 'query', 'add_dependency', 'remove_dependency')),
    status          VARCHAR(50) NOT NULL DEFAULT 'pending'
                        CHECK (status IN ('pending', 'completed', 'failed', 'denied')),
    result          TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    completed_at    TIMESTAMPTZ
);

-- ============================================================
-- Indexes for performance
-- ============================================================
CREATE INDEX IF NOT EXISTS idx_tasks_project_id ON project_manager.tasks(project_id);
CREATE INDEX IF NOT EXISTS idx_tasks_parent_task_id ON project_manager.tasks(parent_task_id);
CREATE INDEX IF NOT EXISTS idx_tasks_status ON project_manager.tasks(status);
CREATE INDEX IF NOT EXISTS idx_tasks_assignee ON project_manager.tasks(assignee);
CREATE INDEX IF NOT EXISTS idx_projects_status ON project_manager.projects(status);
CREATE INDEX IF NOT EXISTS idx_projects_assignee ON project_manager.projects(assignee);
CREATE INDEX IF NOT EXISTS idx_task_dependencies_task_id ON project_manager.task_dependencies(task_id);
CREATE INDEX IF NOT EXISTS idx_task_dependencies_depends_on ON project_manager.task_dependencies(depends_on_task_id);
CREATE INDEX IF NOT EXISTS idx_agent_instructions_agent_id ON project_manager.agent_instructions(agent_id);

-- ============================================================
-- Prevent deletion: only archival is allowed
-- Triggers to enforce soft-delete (no DELETE on projects/tasks)
-- ============================================================

-- Prevent DELETE on projects
CREATE OR REPLACE FUNCTION project_manager.prevent_project_delete()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Deletion is not allowed. Use archival (SET status = ''archived'') instead.';
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_prevent_project_delete
BEFORE DELETE ON project_manager.projects
FOR EACH ROW EXECUTE FUNCTION project_manager.prevent_project_delete();

-- Prevent DELETE on tasks
CREATE OR REPLACE FUNCTION project_manager.prevent_task_delete()
RETURNS TRIGGER AS $$
BEGIN
    RAISE EXCEPTION 'Deletion is not allowed. Use archival (SET status = ''archived'') instead.';
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_prevent_task_delete
BEFORE DELETE ON project_manager.tasks
FOR EACH ROW EXECUTE FUNCTION project_manager.prevent_task_delete();

-- ============================================================
-- Auto-update updated_at timestamp
-- ============================================================
CREATE OR REPLACE FUNCTION project_manager.update_timestamp()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_projects_updated_at
BEFORE UPDATE ON project_manager.projects
FOR EACH ROW EXECUTE FUNCTION project_manager.update_timestamp();

CREATE OR REPLACE TRIGGER trg_tasks_updated_at
BEFORE UPDATE ON project_manager.tasks
FOR EACH ROW EXECUTE FUNCTION project_manager.update_timestamp();

-- ============================================================
-- Circular dependency prevention
-- Trigger that checks for cycles before inserting a dependency
-- ============================================================
CREATE OR REPLACE FUNCTION project_manager.prevent_circular_dependency()
RETURNS TRIGGER AS $$
BEGIN
    -- Check if adding this dependency creates a cycle
    -- A cycle exists if depends_on_task_id can reach task_id through existing dependencies
    IF EXISTS (
        WITH RECURSIVE dep_chain AS (
            SELECT task_id, depends_on_task_id FROM project_manager.task_dependencies
            WHERE task_id = NEW.depends_on_task_id
            UNION ALL
            SELECT td.task_id, td.depends_on_task_id
            FROM project_manager.task_dependencies td
            JOIN dep_chain dc ON td.task_id = dc.depends_on_task_id
        )
        SELECT 1 FROM dep_chain WHERE depends_on_task_id = NEW.task_id
    ) THEN
        RAISE EXCEPTION 'Circular dependency detected: adding dependency from task % to task % would create a cycle.', NEW.task_id, NEW.depends_on_task_id;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE OR REPLACE TRIGGER trg_prevent_circular_dependency
BEFORE INSERT ON project_manager.task_dependencies
FOR EACH ROW EXECUTE FUNCTION project_manager.prevent_circular_dependency();

-- ============================================================
-- Seed: Add the human owner as initial authorised user
-- ============================================================
INSERT INTO project_manager.authorised_agents (agent_id, agent_name, permission)
VALUES ('human_owner', 'Human Owner (Peter)', 'read_write')
ON CONFLICT (agent_id) DO NOTHING;