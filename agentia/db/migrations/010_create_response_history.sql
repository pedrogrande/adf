SET search_path TO public;

CREATE TABLE IF NOT EXISTS public.response_history (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    response_id UUID NOT NULL,
    version INTEGER NOT NULL DEFAULT 1,
    response_text TEXT,
    response_structured JSONB,
    changed_by UUID NOT NULL,
    changed_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    change_reason TEXT,
    CONSTRAINT response_history_fk_response FOREIGN KEY (response_id) REFERENCES public.response(id),
    CONSTRAINT response_history_fk_changed_by FOREIGN KEY (changed_by) REFERENCES public.users(id),
    CONSTRAINT response_history_version_check CHECK (version >= 1),
    CONSTRAINT response_history_response_version_unique UNIQUE (response_id, version)
);

CREATE INDEX IF NOT EXISTS response_history_response_id_idx ON public.response_history (response_id);
CREATE INDEX IF NOT EXISTS response_history_changed_by_idx ON public.response_history (changed_by);
CREATE INDEX IF NOT EXISTS response_history_changed_at_idx ON public.response_history (changed_at);

-- Enforce append-only: revoke update/delete for public
REVOKE UPDATE, DELETE ON public.response_history FROM public;

-- Optional: trigger to prevent update/delete as defense-in-depth
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'prevent_response_history_update_delete') THEN
        CREATE OR REPLACE FUNCTION prevent_response_history_update_delete() RETURNS trigger AS $function$
        BEGIN
            RAISE EXCEPTION 'response_history is append-only';
        END;
        $function$ LANGUAGE plpgsql;
        CREATE TRIGGER prevent_response_history_update_delete
            BEFORE UPDATE OR DELETE ON public.response_history
            FOR EACH ROW EXECUTE FUNCTION prevent_response_history_update_delete();
    END IF;
END$$;
