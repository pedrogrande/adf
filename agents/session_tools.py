"""
Session Management Toolkit for AgentOS.

Wraps AgentOSClient session methods as agent-callable tools.
Supports all session types: agent, team, and workflow.

Usage:
    from agents.session_tools import SessionTools
    tools = [SessionTools(base_url="http://localhost:7778")]

Requires a running AgentOS instance at the configured base_url.
"""

import asyncio
import json
from typing import Any, Dict, List, Optional

from agno.client import AgentOSClient
from agno.db.base import SessionType
from agno.tools import Toolkit
from agno.utils.log import logger

try:
    import httpx
except ImportError:
    raise ImportError("`httpx` not installed. Run `uv pip install httpx`")

try:
    from agno.exceptions import RemoteServerUnavailableError
except ImportError:
    RemoteServerUnavailableError = None


class SessionTools(Toolkit):
    """Toolkit for managing AgentOS sessions (create, list, get, get_runs, rename, delete).

    Each method wraps the corresponding AgentOSClient async method.
    Sync variants use asyncio.run() for compatibility with agent.run().
    Async variants call the client directly for agent.arun() contexts.
    """

    def __init__(
        self,
        base_url: str = "http://localhost:7778",
        db_id: Optional[str] = None,
        timeout: float = 60.0,
        **kwargs,
    ):
        self.base_url = base_url
        self.db_id = db_id
        self.timeout = timeout
        self._client = AgentOSClient(base_url=base_url, timeout=timeout)

        tools = [
            self.create_session,
            self.list_sessions,
            self.get_session,
            self.get_session_runs,
            self.rename_session,
            self.delete_session,
        ]

        async_tools = [
            (self.acreate_session, "create_session"),
            (self.alist_sessions, "list_sessions"),
            (self.aget_session, "get_session"),
            (self.aget_session_runs, "get_session_runs"),
            (self.arename_session, "rename_session"),
            (self.adelete_session, "delete_session"),
        ]

        super().__init__(
            name="session_management",
            tools=tools,
            async_tools=async_tools,
            **kwargs,
        )

    # ── Error handling helper ──────────────────────────────────

    @staticmethod
    def _handle_error(e: Exception) -> str:
        """Return a user-friendly error message for common failures."""
        if RemoteServerUnavailableError and isinstance(e, RemoteServerUnavailableError):
            return f"AgentOS server unavailable at the configured URL. Is AgentOS running? Error: {e}"
        if isinstance(e, httpx.HTTPStatusError):
            return f"HTTP error {e.response.status_code}: {e.response.text[:500]}"
        return f"Error: {e}"

    # ── Sync wrappers (use asyncio.run) ────────────────────────

    def create_session(
        self,
        session_type: str = "AGENT",
        agent_id: Optional[str] = None,
        team_id: Optional[str] = None,
        workflow_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_name: Optional[str] = None,
        db_id: Optional[str] = None,
    ) -> str:
        """Create a new session on AgentOS.

        Use this to start a new conversation session for an agent, team, or workflow.
        The session persists across multiple runs, maintaining conversation history.

        Args:
            session_type: Type of session — "AGENT", "TEAM", or "WORKFLOW". Default: "AGENT".
            agent_id: ID of the agent (required for agent sessions).
            team_id: ID of the team (required for team sessions).
            workflow_id: ID of the workflow (required for workflow sessions).
            user_id: User ID to associate with the session.
            session_name: Human-readable name for the session.
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string with session details including session_id and session_name.
        """
        try:
            st = SessionType[session_type.upper()]
        except KeyError:
            return f'Invalid session_type "{session_type}". Must be AGENT, TEAM, or WORKFLOW.'

        try:
            result = asyncio.run(
                self._client.create_session(
                    session_type=st,
                    agent_id=agent_id,
                    team_id=team_id,
                    workflow_id=workflow_id,
                    user_id=user_id,
                    session_name=session_name,
                    db_id=db_id or self.db_id,
                )
            )
            return json.dumps(
                {
                    "session_id": result.session_id,
                    "session_name": result.session_name,
                    "session_type": session_type,
                },
                indent=2,
            )
        except Exception as e:
            return self._handle_error(e)

    def list_sessions(
        self,
        user_id: Optional[str] = None,
        session_type: Optional[str] = None,
        limit: int = 20,
        db_id: Optional[str] = None,
    ) -> str:
        """List sessions on AgentOS with optional filtering.

        Returns a paginated list of sessions. Filter by user_id or session_type
        to narrow results.

        Args:
            user_id: Filter sessions by user ID.
            session_type: Filter by type — "AGENT", "TEAM", or "WORKFLOW".
            limit: Maximum number of sessions to return. Default: 20.
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string with list of sessions (session_id, session_name, etc.).
        """
        st = None
        if session_type:
            try:
                st = SessionType[session_type.upper()]
            except KeyError:
                return f'Invalid session_type "{session_type}". Must be AGENT, TEAM, or WORKFLOW.'

        try:
            result = asyncio.run(
                self._client.get_sessions(
                    user_id=user_id,
                    session_type=st,
                    limit=limit,
                    db_id=db_id or self.db_id,
                )
            )
            sessions = [
                {
                    "session_id": s.session_id,
                    "session_name": s.session_name,
                }
                for s in result.data
            ]
            return json.dumps(
                {"total": len(sessions), "sessions": sessions},
                indent=2,
            )
        except Exception as e:
            return self._handle_error(e)

    def get_session(
        self,
        session_id: str,
        session_type: str = "AGENT",
        db_id: Optional[str] = None,
    ) -> str:
        """Get detailed information about a specific session.

        Returns full session details including metadata, configuration, and run history.

        Args:
            session_id: The ID of the session to retrieve.
            session_type: Type of session — "AGENT", "TEAM", or "WORKFLOW". Default: "AGENT".
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string with full session details.
        """
        try:
            st = SessionType[session_type.upper()]
        except KeyError:
            return f'Invalid session_type "{session_type}". Must be AGENT, TEAM, or WORKFLOW.'

        try:
            result = asyncio.run(
                self._client.get_session(
                    session_id=session_id,
                    session_type=st,
                    db_id=db_id or self.db_id,
                )
            )
            # Convert to dict — handle both dict-like and object attributes
            if hasattr(result, "model_dump"):
                data = result.model_dump()
            elif hasattr(result, "__dict__"):
                data = {
                    k: v for k, v in result.__dict__.items() if not k.startswith("_")
                }
            else:
                data = str(result)
            return json.dumps(data, indent=2, default=str)
        except Exception as e:
            return self._handle_error(e)

    def get_session_runs(
        self,
        session_id: str,
        db_id: Optional[str] = None,
    ) -> str:
        """Get all runs (executions) for a specific session.

        Each run represents a single interaction within the session.
        Returns run IDs and content previews.

        Args:
            session_id: The ID of the session to get runs for.
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string with list of runs (run_id, content preview, etc.).
        """
        try:
            runs = asyncio.run(
                self._client.get_session_runs(
                    session_id=session_id,
                    db_id=db_id or self.db_id,
                )
            )
            run_list = []
            for run in runs:
                run_data = {"run_id": getattr(run, "run_id", None)}
                content = getattr(run, "content", None)
                if content:
                    preview = str(content)[:500]
                    run_data["content_preview"] = preview
                run_list.append(run_data)
            return json.dumps(
                {
                    "session_id": session_id,
                    "total_runs": len(run_list),
                    "runs": run_list,
                },
                indent=2,
            )
        except Exception as e:
            return self._handle_error(e)

    def rename_session(
        self,
        session_id: str,
        session_name: str,
        db_id: Optional[str] = None,
    ) -> str:
        """Rename an existing session.

        Useful for organizing and categorizing sessions with meaningful names.

        Args:
            session_id: The ID of the session to rename.
            session_name: The new name for the session.
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string confirming the rename with the new session name.
        """
        try:
            result = asyncio.run(
                self._client.rename_session(
                    session_id=session_id,
                    session_name=session_name,
                    db_id=db_id or self.db_id,
                )
            )
            return json.dumps(
                {
                    "session_id": session_id,
                    "session_name": result.session_name,
                    "status": "renamed",
                },
                indent=2,
            )
        except Exception as e:
            return self._handle_error(e)

    def delete_session(
        self,
        session_id: str,
        db_id: Optional[str] = None,
    ) -> str:
        """Delete a session and all its associated runs.

        WARNING: This action cannot be undone. All conversation history
        for this session will be permanently removed.

        Args:
            session_id: The ID of the session to delete.
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string confirming the deletion.
        """
        try:
            asyncio.run(
                self._client.delete_session(
                    session_id=session_id,
                    db_id=db_id or self.db_id,
                )
            )
            return json.dumps(
                {"session_id": session_id, "status": "deleted"},
                indent=2,
            )
        except Exception as e:
            return self._handle_error(e)

    # ── Async variants (call client directly) ──────────────────

    async def acreate_session(
        self,
        session_type: str = "AGENT",
        agent_id: Optional[str] = None,
        team_id: Optional[str] = None,
        workflow_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_name: Optional[str] = None,
        db_id: Optional[str] = None,
    ) -> str:
        """Create a new session on AgentOS (async).

        Use this to start a new conversation session for an agent, team, or workflow.
        The session persists across multiple runs, maintaining conversation history.

        Args:
            session_type: Type of session — "AGENT", "TEAM", or "WORKFLOW". Default: "AGENT".
            agent_id: ID of the agent (required for agent sessions).
            team_id: ID of the team (required for team sessions).
            workflow_id: ID of the workflow (required for workflow sessions).
            user_id: User ID to associate with the session.
            session_name: Human-readable name for the session.
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string with session details including session_id and session_name.
        """
        try:
            st = SessionType[session_type.upper()]
        except KeyError:
            return f'Invalid session_type "{session_type}". Must be AGENT, TEAM, or WORKFLOW.'

        try:
            result = await self._client.create_session(
                session_type=st,
                agent_id=agent_id,
                team_id=team_id,
                workflow_id=workflow_id,
                user_id=user_id,
                session_name=session_name,
                db_id=db_id or self.db_id,
            )
            return json.dumps(
                {
                    "session_id": result.session_id,
                    "session_name": result.session_name,
                    "session_type": session_type,
                },
                indent=2,
            )
        except Exception as e:
            return self._handle_error(e)

    async def alist_sessions(
        self,
        user_id: Optional[str] = None,
        session_type: Optional[str] = None,
        limit: int = 20,
        db_id: Optional[str] = None,
    ) -> str:
        """List sessions on AgentOS with optional filtering (async).

        Returns a paginated list of sessions. Filter by user_id or session_type
        to narrow results.

        Args:
            user_id: Filter sessions by user ID.
            session_type: Filter by type — "AGENT", "TEAM", or "WORKFLOW".
            limit: Maximum number of sessions to return. Default: 20.
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string with list of sessions (session_id, session_name, etc.).
        """
        st = None
        if session_type:
            try:
                st = SessionType[session_type.upper()]
            except KeyError:
                return f'Invalid session_type "{session_type}". Must be AGENT, TEAM, or WORKFLOW.'

        try:
            result = await self._client.get_sessions(
                user_id=user_id,
                session_type=st,
                limit=limit,
                db_id=db_id or self.db_id,
            )
            sessions = [
                {
                    "session_id": s.session_id,
                    "session_name": s.session_name,
                }
                for s in result.data
            ]
            return json.dumps(
                {"total": len(sessions), "sessions": sessions},
                indent=2,
            )
        except Exception as e:
            return self._handle_error(e)

    async def aget_session(
        self,
        session_id: str,
        session_type: str = "AGENT",
        db_id: Optional[str] = None,
    ) -> str:
        """Get detailed information about a specific session (async).

        Returns full session details including metadata, configuration, and run history.

        Args:
            session_id: The ID of the session to retrieve.
            session_type: Type of session — "AGENT", "TEAM", or "WORKFLOW". Default: "AGENT".
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string with full session details.
        """
        try:
            st = SessionType[session_type.upper()]
        except KeyError:
            return f'Invalid session_type "{session_type}". Must be AGENT, TEAM, or WORKFLOW.'

        try:
            result = await self._client.get_session(
                session_id=session_id,
                session_type=st,
                db_id=db_id or self.db_id,
            )
            if hasattr(result, "model_dump"):
                data = result.model_dump()
            elif hasattr(result, "__dict__"):
                data = {
                    k: v for k, v in result.__dict__.items() if not k.startswith("_")
                }
            else:
                data = str(result)
            return json.dumps(data, indent=2, default=str)
        except Exception as e:
            return self._handle_error(e)

    async def aget_session_runs(
        self,
        session_id: str,
        db_id: Optional[str] = None,
    ) -> str:
        """Get all runs (executions) for a specific session (async).

        Each run represents a single interaction within the session.
        Returns run IDs and content previews.

        Args:
            session_id: The ID of the session to get runs for.
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string with list of runs (run_id, content preview, etc.).
        """
        try:
            runs = await self._client.get_session_runs(
                session_id=session_id,
                db_id=db_id or self.db_id,
            )
            run_list = []
            for run in runs:
                run_data = {"run_id": getattr(run, "run_id", None)}
                content = getattr(run, "content", None)
                if content:
                    preview = str(content)[:500]
                    run_data["content_preview"] = preview
                run_list.append(run_data)
            return json.dumps(
                {
                    "session_id": session_id,
                    "total_runs": len(run_list),
                    "runs": run_list,
                },
                indent=2,
            )
        except Exception as e:
            return self._handle_error(e)

    async def arename_session(
        self,
        session_id: str,
        session_name: str,
        db_id: Optional[str] = None,
    ) -> str:
        """Rename an existing session (async).

        Useful for organizing and categorizing sessions with meaningful names.

        Args:
            session_id: The ID of the session to rename.
            session_name: The new name for the session.
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string confirming the rename with the new session name.
        """
        try:
            result = await self._client.rename_session(
                session_id=session_id,
                session_name=session_name,
                db_id=db_id or self.db_id,
            )
            return json.dumps(
                {
                    "session_id": session_id,
                    "session_name": result.session_name,
                    "status": "renamed",
                },
                indent=2,
            )
        except Exception as e:
            return self._handle_error(e)

    async def adelete_session(
        self,
        session_id: str,
        db_id: Optional[str] = None,
    ) -> str:
        """Delete a session and all its associated runs (async).

        WARNING: This action cannot be undone. All conversation history
        for this session will be permanently removed.

        Args:
            session_id: The ID of the session to delete.
            db_id: Database ID (required when multiple DBs are configured). Falls back to toolkit default.

        Returns:
            JSON string confirming the deletion.
        """
        try:
            await self._client.delete_session(
                session_id=session_id,
                db_id=db_id or self.db_id,
            )
            return json.dumps(
                {"session_id": session_id, "status": "deleted"},
                indent=2,
            )
        except Exception as e:
            return self._handle_error(e)
