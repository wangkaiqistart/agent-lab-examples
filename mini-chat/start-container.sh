docker build -t mini-chat:local .
docker run --rm --name mini-chat-demo -p 127.0.0.1:8765:8000 mini-chat:local
