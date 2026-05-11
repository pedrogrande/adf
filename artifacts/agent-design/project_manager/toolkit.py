"""
Project Manager Toolkit — 13 tools for project, task, and dependency management.

Authority boundary: Assembles, stores, retrieves, and archives structural records.
NEVER: interprets content, suggests priorities, decides what to work on,
       deletes records, allows unauthorised access, fabricates records.

Identity: Structural registry keeper. Content-agnostic.
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from agno.tools import Toolkit
from agno.utils.log import logger

try:
    import psycopg
    from psycopg.rows import dict_row
except ImportError:
    raise ImportError(
        "`psycopg` not installed. Run: uv pip install psycopg[binary]"
    )


class ProjectManagerToolkit(Toolkit):
    """
    Custom toolkit for the Project Manager agent.

    All database operations go through this toolkit.
    The private 'project_manager' schema is the single source of truth.
    No other agents have direct database write access.
    """

    def __init__(
        self,
        db_url: str = "postgresql+psycopg://ai:ai@localhost:5532/ai",
        schema: str = "project_manager",
        **kwargs,
    ):
        self.db_url = db_url
        self.schema = schema

        tools = [
            # Projects
            self.create_project,
            self.update_project,
            self.archive_project,
            self.get_project,
            self.list_projects,
            # Tasks
            self.create_task,
            self.update_task,
            self.archive_task,
            self.get_task,
            self.list_tasks,
            # Dependencies
            self.add_dependency,
            self.remove_dependency,
            self.list_dependencies,
        ]

        super().__init__(name="project_manager_toolkit", tools=tools, **kwargs)

    def _get_connection(self):
        """Get a database connection."""
        conn = psycopg.connect(self.db_url, row_factory=dict_row)
        return conn

    def _execute_query(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        """Execute a query and return results."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(query, params)
                if cur.description:  # SELECT queries
                    results = cur.fetchall()
                    return [dict(row) for row in results]
                conn.commit()
                return []
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()

    def _execute_and_return(self, query: str, params: tuple = (), return_query: str = "", return_params: tuple = ()) -> Dict[str, Any]:
        """Execute an INSERT/UPDATE and return the record."""
        conn = self._get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(query, params)
                if return_query:
                    cur.execute(return_query, return_params)
                    result = cur.fetchone()
                    conn.commit()
                    return dict(result) if result else {}
                conn.commit()
                return {"success": True}
        except Exception as e:
            conn.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            conn.close()

    # ============================================================
    # PROJECT TOOLS
    # ============================================================

    def create_project(
        self,
        name: str,
        description: str = "",
        assignee: str = "",
        due_date: str = "",
    ) -> str:
        """
        Create a new project.

        Args:
            name: The project name (required)
            description: Optional project description
            assignee: Optional person or agent assigned to this project
            due_date: Optional due date in ISO format (YYYY-MM-DD)
        Returns:
            JSON string with the created project details
        """
        if not name or not name.strip():
            return json.dumps({"error": "Project name is required"})

        query = f"""
            INSERT INTO {self.schema}.projects (name, description, assignee, due_date)
            VALUES (%s, %s, %s, %s)
            RETURNING id, name, status, assignee, created_at, due_date
        """
        params = (
            name.strip(),
            description or None,
            assignee or None,
            due_date or None,
        )
        result = self._execute_and_return(query, params)
        if "error" in result:
            return json.dumps(result)
        return json.dumps({"success": True, "project": result})

    def update_project(
        self,
        project_id: str,
        name: str = "",
        description: str = "",
        status: str = "",
        assignee: str = "",
        due_date: str = "",
    ) -> str:
        """
        Update a project's fields. Only provided fields are changed.

        Args:
            project_id: The UUID of the project to update (required)
            name: New project name (optional)
            description: New description (optional)
            status: New status: active, on_hold, completed, archived (optional)
            assignee: New assignee (optional)
            due_date: New due date in ISO format (optional)
        Returns:
            JSON string with the updated project details
        """
        updates = []
        params = []
        idx = 1

        if name:
            updates.append(f"name = %s")
            params.append(name.strip())
            idx += 1
        if description:
            updates.append(f"description = %s")
            params.append(description)
            idx += 1
        if status:
            valid_statuses = ["active", "on_hold", "completed", "archived"]
            if status not in valid_statuses:
                return json.dumps({"error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}"})
            updates.append(f"status = %s")
            params.append(status)
            idx += 1
        if assignee:
            updates.append(f"assignee = %s")
            params.append(assignee)
            idx += 1
        if due_date is not None:  # Allow empty string to clear due_date
            updates.append(f"due_date = %s")
            params.append(due_date or None)
            idx += 1

        if not updates:
            return json.dumps({"error": "No fields provided to update"})

        params.append(project_id)
        query = f"""
            UPDATE {self.schema}.projects
            SET {', '.join(updates)}
            WHERE id = %s
            RETURNING id, name, status, assignee, created_at, updated_at, due_date
        """
        try:
            result = self._execute_and_return(query, tuple(params))
            if not result:
                return json.dumps({"error": f"Project {project_id} not found"})
            return json.dumps({"success": True, "project": result})
        except Exception as e:
            return json.dumps({"error": f"Failed to update project: {str(e)}"})

    def archive_project(self, project_id: str) -> str:
        """
        Archive a project. This is a soft delete — the project is marked as archived, NOT deleted.
        All tasks under this project remain accessible but should also be archived.

        Args:
            project_id: The UUID of the project to archive (required)
        Returns:
            JSON string confirming the archival
        """
        query = f"""
            UPDATE {self.schema}.projects
            SET status = 'archived'
            WHERE id = %s AND status != 'archived'
            RETURNING id, name, status
        """
        try:
            result = self._execute_and_return(query, (project_id,))
            if not result:
                return json.dumps({"error": f"Project {project_id} not found or already archived"})
            return json.dumps({"success": True, "project": result, "note": "Project archived. Consider archiving associated tasks as well."})
        except Exception as e:
            return json.dumps({"error": f"Failed to archive project: {str(e)}"})

    def get_project(self, project_id: str) -> str:
        """
        Get details of a specific project.

        Args:
            project_id: The UUID of the project (required)
        Returns:
            JSON string with project details
        """
        query = f"""
            SELECT id, name, description, status, assignee,
                   created_at, updated_at, due_date, completed_at, metadata
            FROM {self.schema}.projects
            WHERE id = %s
        """
        results = self._execute_query(query, (project_id,))
        if not results:
            return json.dumps({"error": f"Project {project_id} not found"})
        return json.dumps({"project": results[0]})

    def list_projects(self, status: str = "") -> str:
        """
        List projects, optionally filtered by status.

        Args:
            status: Optional status filter: active, on_hold, completed, archived.
                   If not provided, returns all non-archived projects.
        Returns:
            JSON string with list of projects
        """
        if status:
            valid_statuses = ["active", "on_hold", "completed", "archived"]
            if status not in valid_statuses:
                return json.dumps({"error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}"})
            query = f"""
                SELECT id, name, status, assignee, created_at, updated_at, due_date
                FROM {self.schema}.projects
                WHERE status = %s
                ORDER BY created_at DESC
            """
            results = self._execute_query(query, (status,))
        else:
            query = f"""
                SELECT id, name, status, assignee, created_at, updated_at, due_date
                FROM {self.schema}.projects
                WHERE status != 'archived'
                ORDER BY created_at DESC
            """
            results = self._execute_query(query)

        if not results:
            filter_msg = f" with status '{status}'" if status else " (excluding archived)"
            return json.dumps({"projects": [], "message": f"No projects found{filter_msg}"})
        return json.dumps({"projects": results, "count": len(results)})

    # ============================================================
    # TASK TOOLS
    # ============================================================

    def create_task(
        self,
        project_id: str,
        title: str,
        parent_task_id: str = "",
        description: str = "",
        assignee: str = "",
        due_date: str = "",
    ) -> str:
        """
        Create a new task under a project, or as a subtask of an existing task.

        Args:
            project_id: The UUID of the project this task belongs to (required)
            title: The task title (required)
            parent_task_id: Optional UUID of the parent task for nesting
            description: Optional task description
            assignee: Optional person or agent assigned to this task
            due_date: Optional due date in ISO format (YYYY-MM-DD)
        Returns:
            JSON string with the created task details
        """
        if not title or not title.strip():
            return json.dumps({"error": "Task title is required"})
        if not project_id:
            return json.dumps({"error": "Project ID is required"})

        # Verify project exists
        project_check = self._execute_query(
            f"SELECT id FROM {self.schema}.projects WHERE id = %s",
            (project_id,),
        )
        if not project_check:
            return json.dumps({"error": f"Project {project_id} not found"})

        # Calculate depth based on parent
        depth = 0
        parent_project_id = project_id  # Will validate parent belongs to same project

        if parent_task_id:
            parent_check = self._execute_query(
                f"SELECT id, project_id, depth FROM {self.schema}.tasks WHERE id = %s",
                (parent_task_id,),
            )
            if not parent_check:
                return json.dumps({"error": f"Parent task {parent_task_id} not found"})
            if str(parent_check[0]["project_id"]) != project_id:
                return json.dumps({"error": "Parent task must belong to the same project"})
            depth = parent_check[0]["depth"] + 1

        query = f"""
            INSERT INTO {self.schema}.tasks (project_id, parent_task_id, title, description, assignee, depth, due_date)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING id, project_id, parent_task_id, title, status, assignee, depth, created_at, due_date
        """
        params = (
            project_id,
            parent_task_id or None,
            title.strip(),
            description or None,
            assignee or None,
            depth,
            due_date or None,
        )
        try:
            result = self._execute_and_return(query, params)
            return json.dumps({"success": True, "task": result})
        except Exception as e:
            return json.dumps({"error": f"Failed to create task: {str(e)}"})

    def update_task(
        self,
        task_id: str,
        title: str = "",
        description: str = "",
        status: str = "",
        assignee: str = "",
        due_date: str = "",
        parent_task_id: str = "",
    ) -> str:
        """
        Update a task's fields. Only provided fields are changed.

        Args:
            task_id: The UUID of the task to update (required)
            title: New task title (optional)
            description: New description (optional)
            status: New status: todo, in_progress, blocked, done, archived (optional)
            assignee: New assignee (optional)
            due_date: New due date in ISO format (optional)
            parent_task_id: New parent task for reparenting (optional, empty string to clear)
        Returns:
            JSON string with the updated task details
        """
        updates = []
        params = []

        if title:
            updates.append("title = %s")
            params.append(title.strip())
        if description:
            updates.append("description = %s")
            params.append(description)
        if status:
            valid_statuses = ["todo", "in_progress", "blocked", "done", "archived"]
            if status not in valid_statuses:
                return json.dumps({"error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}"})
            updates.append("status = %s")
            params.append(status)
            # Set completed_at when marking as done
            if status == "done":
                updates.append("completed_at = NOW()")
        if assignee:
            updates.append("assignee = %s")
            params.append(assignee)
        if due_date is not None:
            updates.append("due_date = %s")
            params.append(due_date or None)

        # Reparenting: validate parent belongs to same project
        if parent_task_id is not None:
            if parent_task_id == "":  # Clear parent
                updates.append("parent_task_id = NULL")
                updates.append("depth = 0")
            else:
                # Verify parent task exists and belongs to same project
                task_check = self._execute_query(
                    f"SELECT project_id FROM {self.schema}.tasks WHERE id = %s",
                    (task_id,),
                )
                if not task_check:
                    return json.dumps({"error": f"Task {task_id} not found"})

                parent_check = self._execute_query(
                    f"SELECT project_id, depth FROM {self.schema}.tasks WHERE id = %s",
                    (parent_task_id,),
                )
                if not parent_check:
                    return json.dumps({"error": f"Parent task {parent_task_id} not found"})
                if str(parent_check[0]["project_id"]) != str(task_check[0]["project_id"]):
                    return json.dumps({"error": "Parent task must belong to the same project"})
                updates.append("parent_task_id = %s")
                params.append(parent_task_id)
                updates.append("depth = %s")
                params.append(parent_check[0]["depth"] + 1)

        if not updates:
            return json.dumps({"error": "No fields provided to update"})

        params.append(task_id)
        query = f"""
            UPDATE {self.schema}.tasks
            SET {', '.join(updates)}
            WHERE id = %s
            RETURNING id, project_id, parent_task_id, title, status, assignee, depth, created_at, updated_at, due_date
        """
        try:
            result = self._execute_and_return(query, tuple(params))
            if not result:
                return json.dumps({"error": f"Task {task_id} not found"})
            return json.dumps({"success": True, "task": result})
        except Exception as e:
            return json.dumps({"error": f"Failed to update task: {str(e)}"})

    def archive_task(self, task_id: str) -> str:
        """
        Archive a task. This is a soft delete — the task is marked as archived, NOT deleted.

        Args:
            task_id: The UUID of the task to archive (required)
        Returns:
            JSON string confirming the archival
        """
        query = f"""
            UPDATE {self.schema}.tasks
            SET status = 'archived'
            WHERE id = %s AND status != 'archived'
            RETURNING id, title, status
        """
        try:
            result = self._execute_and_return(query, (task_id,))
            if not result:
                return json.dumps({"error": f"Task {task_id} not found or already archived"})
            return json.dumps({"success": True, "task": result, "note": "Task archived."})
        except Exception as e:
            return json.dumps({"error": f"Failed to archive task: {str(e)}"})

    def get_task(self, task_id: str) -> str:
        """
        Get details of a specific task, including its dependencies.

        Args:
            task_id: The UUID of the task (required)
        Returns:
            JSON string with task details and dependencies
        """
        query = f"""
            SELECT id, project_id, parent_task_id, title, description, status,
                   assignee, depth, created_at, updated_at, due_date, completed_at, metadata
            FROM {self.schema}.tasks
            WHERE id = %s
        """
        results = self._execute_query(query, (task_id,))
        if not results:
            return json.dumps({"error": f"Task {task_id} not found"})

        task = results[0]

        # Get dependencies
        dep_query = f"""
            SELECT td.id, td.task_id, td.depends_on_task_id, td.dependency_type, td.created_at,
                   t.title as depends_on_title
            FROM {self.schema}.task_dependencies td
            JOIN {self.schema}.tasks t ON td.depends_on_task_id = t.id
            WHERE td.task_id = %s
        """
        dependencies = self._execute_query(dep_query, (task_id,))

        # Get subtasks
        subtask_query = f"""
            SELECT id, title, status, assignee, depth
            FROM {self.schema}.tasks
            WHERE parent_task_id = %s AND status != 'archived'
            ORDER BY created_at
        """
        subtasks = self._execute_query(subtask_query, (task_id,))

        task["dependencies"] = dependencies
        task["subtasks"] = subtasks

        return json.dumps({"task": task})

    def list_tasks(
        self,
        project_id: str = "",
        status: str = "",
        assignee: str = "",
        parent_task_id: str = "",
    ) -> str:
        """
        List tasks, optionally filtered by project, status, assignee, or parent.

        Args:
            project_id: Filter by project UUID (optional)
            status: Filter by status: todo, in_progress, blocked, done, archived (optional)
            assignee: Filter by assignee name (optional)
            parent_task_id: Filter by parent task UUID (optional, "none" for root tasks only)
        Returns:
            JSON string with list of tasks
        """
        conditions = []
        params = []
        idx = 1

        if project_id:
            conditions.append(f"project_id = %s")
            params.append(project_id)
            idx += 1
        if status:
            valid_statuses = ["todo", "in_progress", "blocked", "done", "archived"]
            if status not in valid_statuses:
                return json.dumps({"error": f"Invalid status. Must be one of: {', '.join(valid_statuses)}"})
            conditions.append(f"status = %s")
            params.append(status)
            idx += 1
        else:
            # Default: exclude archived
            conditions.append(f"status != 'archived'")
            idx += 1
        if assignee:
            conditions.append(f"assignee = %s")
            params.append(assignee)
            idx += 1
        if parent_task_id:
            if parent_task_id == "none":
                conditions.append("parent_task_id IS NULL")
            else:
                conditions.append("parent_task_id = %s")
                params.append(parent_task_id)
            idx += 1

        where_clause = " AND ".join(conditions) if conditions else "1=1"
        query = f"""
            SELECT id, project_id, parent_task_id, title, status, assignee, depth, created_at, updated_at, due_date
            FROM {self.schema}.tasks
            WHERE {where_clause}
            ORDER BY created_at DESC
        """
        results = self._execute_query(query, tuple(params))

        if not results:
            filter_desc = []
            if project_id:
                filter_desc.append(f"project '{project_id}'")
            if status:
                filter_desc.append(f"status '{status}'")
            if assignee:
                filter_desc.append(f"assignee '{assignee}'")
            filter_msg = f" with filters: {', '.join(filter_desc)}" if filter_desc else ""
            return json.dumps({"tasks": [], "message": f"No tasks found{filter_msg}"})

        return json.dumps({"tasks": results, "count": len(results)})

    # ============================================================
    # DEPENDENCY TOOLS
    # ============================================================

    def add_dependency(
        self,
        task_id: str,
        depends_on_task_id: str,
        dependency_type: str = "blocks",
    ) -> str:
        """
        Add a dependency: task A depends on task B.
        Circular dependencies are automatically prevented by a database trigger.

        Args:
            task_id: The UUID of the task that has the dependency (required)
            depends_on_task_id: The UUID of the task it depends on (required)
            dependency_type: Type of dependency: 'blocks' or 'related_to' (default: blocks)
        Returns:
            JSON string with the created dependency
        """
        if task_id == depends_on_task_id:
            return json.dumps({"error": "A task cannot depend on itself"})

        valid_types = ["blocks", "related_to"]
        if dependency_type not in valid_types:
            return json.dumps({"error": f"Invalid dependency type. Must be one of: {', '.join(valid_types)}"})

        # Verify both tasks exist
        task_check = self._execute_query(
            f"SELECT id, title FROM {self.schema}.tasks WHERE id = %s",
            (task_id,),
        )
        if not task_check:
            return json.dumps({"error": f"Task {task_id} not found"})

        dep_check = self._execute_query(
            f"SELECT id, title FROM {self.schema}.tasks WHERE id = %s",
            (depends_on_task_id,),
        )
        if not dep_check:
            return json.dumps({"error": f"Task {depends_on_task_id} not found"})

        query = f"""
            INSERT INTO {self.schema}.task_dependencies (task_id, depends_on_task_id, dependency_type)
            VALUES (%s, %s, %s)
            RETURNING id, task_id, depends_on_task_id, dependency_type, created_at
        """
        try:
            result = self._execute_and_return(query, (task_id, depends_on_task_id, dependency_type))
            result["task_title"] = task_check[0]["title"]
            result["depends_on_title"] = dep_check[0]["title"]
            return json.dumps({"success": True, "dependency": result})
        except Exception as e:
            error_msg = str(e)
            if "Circular dependency" in error_msg:
                return json.dumps({"error": f"Circular dependency detected: adding this dependency would create a cycle"})
            if "duplicate_dependency" in error_msg or "unique" in error_msg.lower():
                return json.dumps({"error": "This dependency already exists"})
            return json.dumps({"error": f"Failed to add dependency: {error_msg}"})

    def remove_dependency(self, task_id: str, depends_on_task_id: str) -> str:
        """
        Remove a dependency between two tasks.

        Args:
            task_id: The UUID of the task (required)
            depends_on_task_id: The UUID of the task it depended on (required)
        Returns:
            JSON string confirming the removal
        """
        query = f"""
            DELETE FROM {self.schema}.task_dependencies
            WHERE task_id = %s AND depends_on_task_id = %s
            RETURNING id
        """
        try:
            result = self._execute_and_return(query, (task_id, depends_on_task_id))
            if not result or "id" not in result:
                return json.dumps({"error": f"Dependency between {task_id} and {depends_on_task_id} not found"})
            return json.dumps({"success": True, "removed": {"task_id": task_id, "depends_on_task_id": depends_on_task_id}})
        except Exception as e:
            return json.dumps({"error": f"Failed to remove dependency: {str(e)}"})

    def list_dependencies(self, task_id: str) -> str:
        """
        List all dependencies for a task — both what it depends on and what depends on it.

        Args:
            task_id: The UUID of the task (required)
        Returns:
            JSON string with dependency lists
        """
        # Check task exists
        task_check = self._execute_query(
            f"SELECT id, title FROM {self.schema}.tasks WHERE id = %s",
            (task_id,),
        )
        if not task_check:
            return json.dumps({"error": f"Task {task_id} not found"})

        # What this task depends on
        depends_on_query = f"""
            SELECT td.depends_on_task_id, td.dependency_type, td.created_at,
                   t.title as depends_on_title, t.status as depends_on_status
            FROM {self.schema}.task_dependencies td
            JOIN {self.schema}.tasks t ON td.depends_on_task_id = t.id
            WHERE td.task_id = %s
        """
        depends_on = self._execute_query(depends_on_query, (task_id,))

        # What depends on this task
        depended_by_query = f"""
            SELECT td.task_id, td.dependency_type, td.created_at,
                   t.title as task_title, t.status as task_status
            FROM {self.schema}.task_dependencies td
            JOIN {self.schema}.tasks t ON td.task_id = t.id
            WHERE td.depends_on_task_id = %s
        """
        depended_by = self._execute_query(depended_by_query, (task_id,))

        return json.dumps({
            "task_id": task_id,
            "task_title": task_check[0]["title"],
            "depends_on": depends_on,
            "depended_on_by": depended_by,
        })