"""
Web UI for Project Manager — Read-only dashboard.

This is a simple Flask app that reads from the project_manager
schema and displays projects, tasks, and dependencies.

The agent handles ALL writes. The web UI only reads.
"""

from flask import Flask, render_template_string, jsonify, request
import psycopg
from psycopg.rows import dict_row

app = Flask(__name__)

DB_URL = "postgresql+psycopg://ai:ai@localhost:5532/ai"
SCHEMA = "project_manager"


def get_connection():
    return psycopg.connect(DB_URL, row_factory=dict_row)


# ============================================================
# Dashboard HTML Template
# ============================================================
DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Project Manager Dashboard</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
               background: #FAFAF8; color: #1a1a1a; padding: 24px; }
        h1 { font-size: 24px; font-weight: 600; margin-bottom: 8px; }
        h2 { font-size: 18px; font-weight: 600; margin: 24px 0 12px; }
        .subtitle { color: #666; font-size: 14px; margin-bottom: 24px; }
        .stats { display: flex; gap: 16px; margin-bottom: 24px; flex-wrap: wrap; }
        .stat-card { background: white; border: 1px solid #e5e5e5; border-radius: 12px;
                     padding: 16px 24px; min-width: 140px; }
        .stat-value { font-size: 28px; font-weight: 700; }
        .stat-label { font-size: 13px; color: #666; margin-top: 4px; }
        .project-card { background: white; border: 1px solid #e5e5e5; border-radius: 12px;
                        padding: 20px; margin-bottom: 16px; }
        .project-header { display: flex; justify-content: space-between; align-items: center; }
        .project-name { font-size: 16px; font-weight: 600; }
        .project-status { font-size: 12px; padding: 4px 10px; border-radius: 20px; font-weight: 500; }
        .status-active { background: #dcfce7; color: #166534; }
        .status-on_hold { background: #fef3c7; color: #92400e; }
        .status-completed { background: #dbeafe; color: #1e40af; }
        .status-archived { background: #f3f4f6; color: #6b7280; }
        .task-list { margin-top: 12px; }
        .task-item { display: flex; align-items: center; padding: 8px 0; border-bottom: 1px solid #f5f5f5; }
        .task-item:last-child { border-bottom: none; }
        .task-status-dot { width: 8px; height: 8px; border-radius: 50%; margin-right: 10px; }
        .dot-todo { background: #9ca3af; }
        .dot-in_progress { background: #3b82f6; }
        .dot-blocked { background: #ef4444; }
        .dot-done { background: #22c55e; }
        .task-title { font-size: 14px; }
        .task-assignee { font-size: 12px; color: #666; margin-left: auto; }
        .task-depth-1 { margin-left: 24px; }
        .task-depth-2 { margin-left: 48px; }
        .empty-state { color: #999; font-size: 14px; padding: 24px; text-align: center; }
        .back-link { display: inline-block; margin-bottom: 16px; color: #3b82f6; text-decoration: none;
                     font-size: 14px; }
        .back-link:hover { text-decoration: underline; }
    </style>
</head>
<body>
    {% if project_id %}
        <a href="/" class="back-link">← All Projects</a>
        <h1>{{ project.name }}</h1>
        <p class="subtitle">
            Status: <span class="project-status status-{{ project.status }}">{{ project.status }}</span>
            {% if project.assignee %} · Assignee: {{ project.assignee }}{% endif %}
            {% if project.due_date %} · Due: {{ project.due_date.strftime('%Y-%m-%d') }}{% endif %}
        </p>

        <div class="stats">
            <div class="stat-card">
                <div class="stat-value">{{ stats.todo }}</div>
                <div class="stat-label">To Do</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ stats.in_progress }}</div>
                <div class="stat-label">In Progress</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ stats.blocked }}</div>
                <div class="stat-label">Blocked</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ stats.done }}</div>
                <div class="stat-label">Done</div>
            </div>
        </div>

        <h2>Tasks</h2>
        {% if tasks %}
        <div class="task-list">
            {% for task in tasks %}
            <div class="task-item task-depth-{{ task.depth }}">
                <div class="task-status-dot dot-{{ task.status }}"></div>
                <span class="task-title">{{ task.title }}</span>
                {% if task.assignee %}<span class="task-assignee">{{ task.assignee }}</span>{% endif %}
            </div>
            {% endfor %}
        </div>
        {% else %}
        <div class="empty-state">No tasks yet. Create tasks through the Project Manager agent.</div>
        {% endif %}

    {% else %}
        <h1>Project Manager</h1>
        <p class="subtitle">Structural registry · Read-only dashboard</p>

        <div class="stats">
            <div class="stat-card">
                <div class="stat-value">{{ stats.projects }}</div>
                <div class="stat-label">Active Projects</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ stats.tasks }}</div>
                <div class="stat-label">Active Tasks</div>
            </div>
            <div class="stat-card">
                <div class="stat-value">{{ stats.done }}</div>
                <div class="stat-label">Completed Tasks</div>
            </div>
        </div>

        <h2>Projects</h2>
        {% if projects %}
            {% for p in projects %}
            <a href="/project/{{ p.id }}" style="text-decoration: none; color: inherit;">
                <div class="project-card">
                    <div class="project-header">
                        <span class="project-name">{{ p.name }}</span>
                        <span class="project-status status-{{ p.status }}">{{ p.status }}</span>
                    </div>
                    <div style="margin-top: 8px; font-size: 13px; color: #666;">
                        {{ p.todo_count or 0 }} todo · {{ p.in_progress_count or 0 }} in progress · {{ p.done_count or 0 }} done
                    </div>
                </div>
            </a>
            {% endfor %}
        {% else %}
            <div class="empty-state">No projects yet. Create projects through the Project Manager agent.</div>
        {% endif %}
    {% endif %}
</body>
</html>
"""


@app.route("/")
def dashboard():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Get projects with task counts
            cur.execute(f"""
                SELECT p.id, p.name, p.status, p.assignee, p.due_date,
                       COUNT(t.id) FILTER (WHERE t.status = 'todo') AS todo_count,
                       COUNT(t.id) FILTER (WHERE t.status = 'in_progress') AS in_progress_count,
                       COUNT(t.id) FILTER (WHERE t.status = 'done') AS done_count
                FROM {SCHEMA}.projects p
                LEFT JOIN {SCHEMA}.tasks t ON t.project_id = p.id AND t.status != 'archived'
                WHERE p.status != 'archived'
                GROUP BY p.id
                ORDER BY p.created_at DESC
            """)
            projects = [dict(row) for row in cur.fetchall()]

            # Get stats
            cur.execute(f"""
                SELECT
                    (SELECT COUNT(*) FROM {SCHEMA}.projects WHERE status != 'archived') AS projects,
                    (SELECT COUNT(*) FROM {SCHEMA}.tasks WHERE status NOT IN ('archived', 'done')) AS tasks,
                    (SELECT COUNT(*) FROM {SCHEMA}.tasks WHERE status = 'done') AS done
            """)
            stats = dict(cur.fetchone())

        return render_template_string(
            DASHBOARD_TEMPLATE,
            projects=projects,
            stats=stats,
            project_id=None,
        )
    finally:
        conn.close()


@app.route("/project/<project_id>")
def project_detail(project_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            # Get project
            cur.execute(
                f"SELECT * FROM {SCHEMA}.projects WHERE id = %s",
                (project_id,),
            )
            project = dict(cur.fetchone()) if cur.rowcount > 0 else None

            if not project:
                return "Project not found", 404

            # Get tasks
            cur.execute(
                f"""
                SELECT id, title, status, assignee, depth, parent_task_id,
                       created_at, due_date
                FROM {SCHEMA}.tasks
                WHERE project_id = %s AND status != 'archived'
                ORDER BY depth, created_at
                """,
                (project_id,),
            )
            tasks = [dict(row) for row in cur.fetchall()]

            # Get stats
            cur.execute(
                f"""
                SELECT
                    COUNT(*) FILTER (WHERE status = 'todo') AS todo,
                    COUNT(*) FILTER (WHERE status = 'in_progress') AS in_progress,
                    COUNT(*) FILTER (WHERE status = 'blocked') AS blocked,
                    COUNT(*) FILTER (WHERE status = 'done') AS done
                FROM {SCHEMA}.tasks
                WHERE project_id = %s AND status != 'archived'
                """,
                (project_id,),
            )
            stats = dict(cur.fetchone())

        return render_template_string(
            DASHBOARD_TEMPLATE,
            project_id=project_id,
            project=project,
            tasks=tasks,
            stats=stats,
            projects=None,
        )
    finally:
        conn.close()


# ============================================================
# API endpoints for programmatic read access
# ============================================================
@app.route("/api/projects", methods=["GET"])
def api_projects():
    status_filter = request.args.get("status", "")
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            if status_filter:
                cur.execute(
                    f"SELECT * FROM {SCHEMA}.projects WHERE status = %s ORDER BY created_at DESC",
                    (status_filter,),
                )
            else:
                cur.execute(
                    f"SELECT * FROM {SCHEMA}.projects WHERE status != 'archived' ORDER BY created_at DESC"
                )
            projects = [dict(row) for row in cur.fetchall()]
        return jsonify(projects)
    finally:
        conn.close()


@app.route("/api/projects/<project_id>", methods=["GET"])
def api_project_detail(project_id):
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(f"SELECT * FROM {SCHEMA}.projects WHERE id = %s", (project_id,))
            project = dict(cur.fetchone()) if cur.rowcount > 0 else None
            if not project:
                return jsonify({"error": "Project not found"}), 404

            cur.execute(
                f"SELECT * FROM {SCHEMA}.tasks WHERE project_id = %s AND status != 'archived' ORDER BY created_at",
                (project_id,),
            )
            tasks = [dict(row) for row in cur.fetchall()]

        # Convert UUIDs and dates to strings for JSON
        for t in tasks:
            for k, v in t.items():
                if hasattr(v, "hex"):
                    t[k] = str(v)
                if hasattr(v, "isoformat"):
                    t[k] = v.isoformat()
        for k, v in project.items():
            if hasattr(v, "hex"):
                project[k] = str(v)
            if hasattr(v, "isoformat"):
                project[k] = v.isoformat()

        return jsonify({"project": project, "tasks": tasks})
    finally:
        conn.close()


@app.route("/api/tasks", methods=["GET"])
def api_tasks():
    project_id = request.args.get("project_id", "")
    status_filter = request.args.get("status", "")
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            conditions = [f"status != 'archived'"]
            params = []

            if project_id:
                conditions.append("project_id = %s")
                params.append(project_id)
            if status_filter:
                conditions.append("status = %s")
                params.append(status_filter)

            query = f"SELECT * FROM {SCHEMA}.tasks WHERE {' AND '.join(conditions)} ORDER BY created_at DESC"
            cur.execute(query, tuple(params))
            tasks = [dict(row) for row in cur.fetchall()]

        # Convert UUIDs and dates for JSON
        for t in tasks:
            for k, v in t.items():
                if hasattr(v, "hex"):
                    t[k] = str(v)
                if hasattr(v, "isoformat"):
                    t[k] = v.isoformat()

        return jsonify(tasks)
    finally:
        conn.close()


if __name__ == "__main__":
    app.run(debug=True, port=5000)