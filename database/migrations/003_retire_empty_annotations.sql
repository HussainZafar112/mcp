-- The old generic annotation feature was replaced by operational investigations.
-- Retire its empty table, but keep any notes already written in older installs.
DO $$
BEGIN
    IF to_regclass('moroop.assistant_annotations') IS NOT NULL
    THEN
        LOCK TABLE moroop.assistant_annotations IN ACCESS EXCLUSIVE MODE;
        IF NOT EXISTS (SELECT 1 FROM moroop.assistant_annotations) THEN
            DROP TABLE moroop.assistant_annotations;
        END IF;
    END IF;
END $$;
