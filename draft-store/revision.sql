UPDATE drafts
SET body = :body, revision = revision + 1
WHERE id = :id AND revision = :expected;
