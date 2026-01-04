#!/bin/bash
cd /Users/saloaun/vulnerabilidades/backend
/Users/saloaun/vulnerabilidades/.venv/bin/python -m uvicorn api_server:app --host 0.0.0.0 --port 8000
