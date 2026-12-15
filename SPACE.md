---
title: AskAbhi
emoji: 💬
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
suggested_hardware: cpu-basic
---

# AskAbhi

Ask about Abhishek Goyal's portfolio in English, Hindi or Hinglish.

Use GET /health for liveness, POST /api/v1/chat for questions and /docs for the interactive API.

Send a JSON body such as `{"question":"Where did Abhishek study?"}`. Cloudflare processes questions and indexed documents for embeddings. Questions and retrieved public context are processed by Groq. Avoid submitting personal or sensitive information.