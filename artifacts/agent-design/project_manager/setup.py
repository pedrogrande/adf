"""
Quick-start script: Create the schema and seed some test data.
Run this once after setting up PostgreSQL.
"""

import psycopg
from psycopg.rows import dict_row

DB_URL = "postgresql+psycopg://ai:ai@localhost:5532/ai"

def setup():
    """Create the schema and seed initial data."""
    conn = psycopg.connect(DB_URL, row_factory=dict_row, autocommit=True)
    cur = conn.cursor()

    # Read and execute schema.sql
    with open("schema.sql", "r") as f:
        schema_sql = f.read()

    cur.execute(schema_sql)
    print("✅ Schema created successfully")

    # Check if we already have test data
    cur.execute("SELECT COUNT(*) as count FROM project_manager.projects")
    count = cur.fetchone()["count"]

    if count > 0:
        print(f"✅ Database already has {count} project(s). Skipping seed data.")
        conn.close()
        return

    # Seed test data
    cur.execute("""
        INSERT INTO project_manager.projects (id, name, description, status, assignee)
        VALUES
            ('a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', 'Future''s Edge Platform', 'AI training business platform', 'active', 'Peter'),
            ('a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a22', 'Assignment Marking Workflow', 'CAWDP-designed marking pipeline', 'active', 'Peter')
    """)

    cur.execute("""
        INSERT INTO project_manager.tasks (id, project_id, title, status, assignee, depth)
        VALUES
            ('b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a01', 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', 'Design landing page', 'todo', 'Peter', 0),
            ('b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a02', 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', 'Write CAWDP working paper', 'in_progress', 'Peter', 0),
            ('b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a03', 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', 'Build 77% Challenge session', 'todo', 'Rifadh', 0),
            ('b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a04', 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a22', 'Design Stage 1 specialist roster', 'done', 'Peter', 0),
            ('b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a05', 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a22', 'Create agent job descriptions', 'in_progress', 'Peter', 0)
    """)

    cur.execute("""
        INSERT INTO project_manager.task_dependencies (task_id, depends_on_task_id, dependency_type)
        VALUES
            ('b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a03', 'b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a02', 'blocks'),
            ('b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a05', 'b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a04', 'blocks')
    """)

    print("✅ Seed data created")
    print()
    print("Test data:")
    print("  Projects: 2 (Future's Edge Platform, Assignment Marking Workflow)")
    print("  Tasks: 5")
    print("  Dependencies: 2")
    print()
    print("Run the agent:")
    print("  python agent.py")
    print()
    print("Run the web UI:")
    print("  python web_ui.py")

    conn.close()


if __name__ == "__main__":
    setup()