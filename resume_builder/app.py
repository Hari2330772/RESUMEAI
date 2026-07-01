"""
ResumeAI - AI-Powered Resume Builder
Flask backend with Groq AI suggestions + ReportLab PDF generation
"""
import os, json, io
from flask import Flask, request, jsonify, render_template, send_file
from groq import Groq
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer,
                                 HRFlowable, Table, TableStyle)
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "resumeai-secret")
groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY", ""))

# ── AI Suggestion endpoint ────────────────────────────────────────────────────
@app.route("/ai-suggest", methods=["POST"])
def ai_suggest():
    data = request.json
    field   = data.get("field", "")
    context = data.get("context", "")
    prompt_map = {
        "summary": f"Write a powerful 3-sentence professional summary for a resume. Role: {context}. Be specific, confident, action-oriented. Return ONLY the summary text.",
        "experience": f"Improve this job experience bullet point to be more impactful with quantifiable results: '{context}'. Return ONLY 3 improved bullet points, one per line starting with •",
        "skills": f"Suggest 10 relevant technical and soft skills for this role: {context}. Return ONLY a comma-separated list of skills.",
        "objective": f"Write a concise career objective (2 sentences) for: {context}. Return ONLY the objective text.",
    }
    prompt = prompt_map.get(field, f"Help improve this resume section: {context}")
    try:
        resp = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are an expert resume writer. Be concise and professional."},
                {"role": "user", "content": prompt}
            ],
            max_tokens=400,
        )
        return jsonify({"suggestion": resp.choices[0].message.content.strip()})
    except Exception as e:
        # Fallback to smaller model
        try:
            resp = groq_client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=400,
            )
            return jsonify({"suggestion": resp.choices[0].message.content.strip()})
        except:
            return jsonify({"error": str(e)}), 500


# ── PDF Generation ────────────────────────────────────────────────────────────
@app.route("/generate-pdf", methods=["POST"])
def generate_pdf():
    data     = request.json
    template = data.get("template", "modern")
    resume   = data.get("resume", {})

    buf = io.BytesIO()
    if template == "modern":
        _build_modern_pdf(buf, resume)
    elif template == "classic":
        _build_classic_pdf(buf, resume)
    else:
        _build_minimal_pdf(buf, resume)

    buf.seek(0)
    name = (resume.get("personal", {}).get("name", "resume") or "resume").replace(" ", "_")
    return send_file(buf, mimetype="application/pdf",
                     download_name=f"{name}_resume.pdf", as_attachment=True)


def _color(hex_str):
    hex_str = hex_str.lstrip("#")
    r, g, b = int(hex_str[0:2],16), int(hex_str[2:4],16), int(hex_str[4:6],16)
    return colors.Color(r/255, g/255, b/255)

ACCENT_MODERN  = _color("f97316")   # orange
ACCENT_CLASSIC = _color("1e3a5f")   # navy
ACCENT_MINIMAL = _color("111827")   # near-black

def _build_modern_pdf(buf, r):
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=15*mm, rightMargin=15*mm,
                            topMargin=12*mm, bottomMargin=12*mm)
    ac = ACCENT_MODERN
    story = []
    p = r.get("personal", {})

    # Header
    name_style = ParagraphStyle("name", fontSize=26, leading=30,
                                textColor=ac, fontName="Helvetica-Bold")
    info_style = ParagraphStyle("info", fontSize=9, leading=13,
                                textColor=colors.HexColor("#555555"))
    story.append(Paragraph(p.get("name","Your Name"), name_style))
    story.append(Paragraph(p.get("title",""), ParagraphStyle("title2",fontSize=12,
                           textColor=colors.HexColor("#444"), fontName="Helvetica")))
    contact = " · ".join(filter(None, [p.get("email"), p.get("phone"), p.get("location"), p.get("linkedin")]))
    story.append(Paragraph(contact, info_style))
    story.append(Spacer(1, 4*mm))
    story.append(HRFlowable(width="100%", thickness=2, color=ac))
    story.append(Spacer(1, 3*mm))

    sec = ParagraphStyle("sec", fontSize=11, fontName="Helvetica-Bold",
                         textColor=ac, spaceAfter=2*mm, spaceBefore=4*mm)
    body = ParagraphStyle("body", fontSize=9.5, leading=14,
                          textColor=colors.HexColor("#222"))
    sub  = ParagraphStyle("sub", fontSize=9.5, fontName="Helvetica-Bold",
                          textColor=colors.HexColor("#111"))

    def section(title): story.append(Paragraph(title.upper(), sec))

    # Summary
    if r.get("summary"):
        section("Professional Summary")
        story.append(Paragraph(r["summary"], body))

    # Experience
    if r.get("experience"):
        section("Experience")
        for exp in r["experience"]:
            t = Table([[Paragraph(f"{exp.get('title','')} — {exp.get('company','')}", sub),
                        Paragraph(f"{exp.get('start','')} – {exp.get('end','Present')}", info_style)]],
                      colWidths=["70%","30%"])
            t.setStyle(TableStyle([("ALIGN",(1,0),(1,0),"RIGHT"),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
            story.append(t)
            if exp.get("location"):
                story.append(Paragraph(exp["location"], info_style))
            for b in (exp.get("bullets") or []):
                if b.strip():
                    story.append(Paragraph(f"• {b.strip().lstrip('•').strip()}", body))
            story.append(Spacer(1, 2*mm))

    # Education
    if r.get("education"):
        section("Education")
        for edu in r["education"]:
            t = Table([[Paragraph(f"{edu.get('degree','')} — {edu.get('school','')}", sub),
                        Paragraph(f"{edu.get('year','')}", info_style)]],
                      colWidths=["70%","30%"])
            t.setStyle(TableStyle([("ALIGN",(1,0),(1,0),"RIGHT"),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
            story.append(t)
            if edu.get("gpa"):
                story.append(Paragraph(f"GPA: {edu['gpa']}", body))
            story.append(Spacer(1, 2*mm))

    # Skills
    if r.get("skills"):
        section("Skills")
        skills_text = "  •  ".join(s for s in r["skills"] if s.strip())
        story.append(Paragraph(skills_text, body))

    # Projects
    if r.get("projects"):
        section("Projects")
        for proj in r["projects"]:
            story.append(Paragraph(proj.get("name",""), sub))
            if proj.get("tech"):
                story.append(Paragraph(f"Tech: {proj['tech']}", info_style))
            if proj.get("desc"):
                story.append(Paragraph(proj["desc"], body))
            if proj.get("link"):
                story.append(Paragraph(f"🔗 {proj['link']}", info_style))
            story.append(Spacer(1, 2*mm))

    # Certifications
    if r.get("certifications"):
        section("Certifications")
        for c in r["certifications"]:
            story.append(Paragraph(f"• {c}", body))

    doc.build(story)


def _build_classic_pdf(buf, r):
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=20*mm, rightMargin=20*mm,
                            topMargin=15*mm, bottomMargin=15*mm)
    ac = ACCENT_CLASSIC
    story = []
    p = r.get("personal", {})

    name_style = ParagraphStyle("name", fontSize=22, leading=26,
                                fontName="Helvetica-Bold", alignment=TA_CENTER)
    ctr = ParagraphStyle("ctr", fontSize=9, leading=13,
                         textColor=colors.HexColor("#444"), alignment=TA_CENTER)
    sec = ParagraphStyle("sec", fontSize=10, fontName="Helvetica-Bold",
                         textColor=ac, spaceBefore=5*mm, spaceAfter=1*mm)
    body = ParagraphStyle("body", fontSize=9.5, leading=14)
    sub  = ParagraphStyle("sub", fontSize=9.5, fontName="Helvetica-Bold")

    story.append(Paragraph(p.get("name","Your Name"), name_style))
    story.append(Paragraph(p.get("title",""), ctr))
    contact = " | ".join(filter(None,[p.get("email"),p.get("phone"),p.get("location"),p.get("linkedin")]))
    story.append(Paragraph(contact, ctr))
    story.append(Spacer(1, 2*mm))
    story.append(HRFlowable(width="100%", thickness=1, color=ac))

    def section(title):
        story.append(Paragraph(title, sec))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        story.append(Spacer(1,1*mm))

    if r.get("summary"):
        section("PROFESSIONAL SUMMARY")
        story.append(Paragraph(r["summary"], body))

    if r.get("experience"):
        section("WORK EXPERIENCE")
        for exp in r["experience"]:
            t = Table([[Paragraph(f"{exp.get('title','')} | {exp.get('company','')}", sub),
                        Paragraph(f"{exp.get('start','')} – {exp.get('end','Present')}", ctr)]],
                      colWidths=["65%","35%"])
            t.setStyle(TableStyle([("ALIGN",(1,0),(1,0),"RIGHT"),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
            story.append(t)
            for b in (exp.get("bullets") or []):
                if b.strip():
                    story.append(Paragraph(f"• {b.strip().lstrip('•').strip()}", body))
            story.append(Spacer(1,2*mm))

    if r.get("education"):
        section("EDUCATION")
        for edu in r["education"]:
            story.append(Paragraph(f"{edu.get('degree','')} — {edu.get('school','')}", sub))
            story.append(Paragraph(f"{edu.get('year','')}  {('GPA: '+edu['gpa']) if edu.get('gpa') else ''}", body))
            story.append(Spacer(1,2*mm))

    if r.get("skills"):
        section("SKILLS")
        story.append(Paragraph(" • ".join(s for s in r["skills"] if s.strip()), body))

    if r.get("projects"):
        section("PROJECTS")
        for proj in r["projects"]:
            story.append(Paragraph(proj.get("name",""), sub))
            if proj.get("desc"):
                story.append(Paragraph(proj["desc"], body))
            story.append(Spacer(1,2*mm))

    if r.get("certifications"):
        section("CERTIFICATIONS")
        for c in r["certifications"]:
            story.append(Paragraph(f"• {c}", body))

    doc.build(story)


def _build_minimal_pdf(buf, r):
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            leftMargin=18*mm, rightMargin=18*mm,
                            topMargin=12*mm, bottomMargin=12*mm)
    story = []
    p = r.get("personal", {})

    name_style = ParagraphStyle("name", fontSize=24, fontName="Helvetica-Bold",
                                textColor=colors.HexColor("#111"), spaceAfter=1*mm)
    thin   = ParagraphStyle("thin", fontSize=9, textColor=colors.HexColor("#666"), spaceAfter=3*mm)
    sec    = ParagraphStyle("sec", fontSize=10, fontName="Helvetica-Bold",
                            textColor=colors.HexColor("#111"), spaceBefore=5*mm, spaceAfter=1*mm)
    body   = ParagraphStyle("body", fontSize=9.5, leading=14, textColor=colors.HexColor("#333"))
    sub    = ParagraphStyle("sub", fontSize=9.5, fontName="Helvetica-Bold")

    story.append(Paragraph(p.get("name","Your Name"), name_style))
    story.append(Paragraph(p.get("title",""), thin))
    contact = "  ·  ".join(filter(None,[p.get("email"),p.get("phone"),p.get("location"),p.get("linkedin")]))
    story.append(Paragraph(contact, thin))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#ddd")))

    def section(title):
        story.append(Paragraph(title, sec))

    if r.get("summary"):
        section("About")
        story.append(Paragraph(r["summary"], body))

    if r.get("experience"):
        section("Experience")
        for exp in r["experience"]:
            t = Table([[Paragraph(f"{exp.get('title','')}  ·  {exp.get('company','')}", sub),
                        Paragraph(f"{exp.get('start','')} – {exp.get('end','Present')}", thin)]],
                      colWidths=["65%","35%"])
            t.setStyle(TableStyle([("ALIGN",(1,0),(1,0),"RIGHT"),("VALIGN",(0,0),(-1,-1),"MIDDLE")]))
            story.append(t)
            for b in (exp.get("bullets") or []):
                if b.strip():
                    story.append(Paragraph(f"– {b.strip().lstrip('•–').strip()}", body))
            story.append(Spacer(1,2*mm))

    if r.get("education"):
        section("Education")
        for edu in r["education"]:
            story.append(Paragraph(f"{edu.get('degree','')}  ·  {edu.get('school','')}", sub))
            story.append(Paragraph(edu.get("year",""), thin))
            story.append(Spacer(1,1*mm))

    if r.get("skills"):
        section("Skills")
        story.append(Paragraph("  ·  ".join(s for s in r["skills"] if s.strip()), body))

    if r.get("projects"):
        section("Projects")
        for proj in r["projects"]:
            story.append(Paragraph(proj.get("name",""), sub))
            if proj.get("desc"):
                story.append(Paragraph(proj["desc"], body))
            story.append(Spacer(1,2*mm))

    if r.get("certifications"):
        section("Certifications")
        for c in r["certifications"]:
            story.append(Paragraph(f"· {c}", body))

    doc.build(story)


# ── Main ──────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")

if __name__ == "__main__":
    app.run(debug=True, port=5000)
