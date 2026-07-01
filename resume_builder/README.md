# 📄 ResumeAI – AI-Powered Resume Builder

Build beautiful, professional resumes with AI suggestions in seconds.

## ✨ Features
- **3 Templates** – Modern (orange), Classic (navy), Minimal (black)
- **Live Preview** – See changes instantly as you type
- **AI Suggestions** – Groq-powered summary writing, bullet improvement, skill suggestions
- **PDF Export** – Clean, professional PDF download
- **Zero signup** – Works instantly, no account needed

## 🚀 Run Locally

```bash
pip install -r requirements.txt
cp .env.example .env        # Add your GROQ_API_KEY
python app.py               # Open http://localhost:5000
```

## ☁️ Deploy on Render

1. Push to GitHub
2. render.com → New Web Service → connect repo
3. Add env vars: `GROQ_API_KEY`, `SECRET_KEY`
4. Deploy → Live!

## 🔑 Get Free Groq API Key
→ console.groq.com → Sign up → API Keys → Create Key (Free, no card needed)

## 🛠 Tech Stack
- **Backend**: Python, Flask
- **AI**: Groq (llama-3.3-70b-versatile)
- **PDF**: ReportLab
- **Frontend**: Vanilla HTML/CSS/JS (no frameworks)
