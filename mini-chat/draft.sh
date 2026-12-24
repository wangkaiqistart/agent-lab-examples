curl -i http://127.0.0.1:8765/drafts \
  -H 'Content-Type: application/json' \
  -d '{"messages":[{"role":"user","content":"周五发版吗"}]}'
