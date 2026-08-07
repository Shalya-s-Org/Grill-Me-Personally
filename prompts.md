# 📝 Prompt Log

All user prompts given during the Grill Me Personally project build.

---

## Prompt 1 — Initial Project Plan & Documentation Request
**Timestamp**: 2026-08-07T21:32:20+05:30

```
# 🎤 AI Interview Agent — Project Plan

## What We're Building

An **AI-powered Technical Interview Agent** that conducts personalized, multi-turn mock interviews for graduates of a 31-day AI Engineering Cohort. Think of it as a **smart interviewer that knows your learning journey** — it reads your curriculum and candidate profile, then conducts a realistic technical interview tailored specifically to what you've learned.

### The Product in One Sentence
> A conversational AI interviewer that adapts its questions in real-time based on your answers, probes deeper on weak areas, and delivers actionable feedback — all through a beautiful web interface.

---

## 🏗️ Architecture Overview

[...full architecture mermaid diagram...]

## 🧩 Core Components

1. Interview Engine (The Brain)
2. Context Engine (The Memory)
3. Question Generator (The Strategist)
4. Feedback Evaluator (The Judge)
5. Beautiful Web Frontend (The Experience)

## 🛠️ Tech Stack
- Backend: Python + FastAPI
- AI Model: Google Gemini (gemini-2.0-flash)
- Frontend: HTML + CSS + Vanilla JS
- Session Store: In-memory (dict)
- API Client: google-genai SDK

## 📡 API Endpoints
- POST /api/interview/start
- POST /api/interview/respond
- POST /api/interview/end
- GET /api/interview/status/{session_id}
- GET /api/candidates
- GET /api/curriculum/summary

## 📋 Step-by-Step Build Guide (Phases 1-5, Steps 1-13)

[...full 13-step build guide...]

## 🎯 Key Design Decisions
- In-memory sessions (no DB)
- Gemini Flash (not Pro)
- Vanilla frontend (no React)
- Adaptive follow-ups via meta-prompting

The @memory-bank folders consists of the required json files, i want you to first make a prd.md, design.md, prompts.md, architecture.md, trd.md, appflow, backend schema and then the implementation plan
```

---

## Prompt 2 — Continue & File Placement
**Timestamp**: 2026-08-07T21:43:15+05:30

```
Continue, place everything in @memory-bank, except prompts.md it will act like a log for all the prompts i give you, you must place my prompts there
```

---
