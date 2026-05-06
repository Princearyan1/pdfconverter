import io
import re
from dataclasses import dataclass
from typing import Dict, List, Tuple

import pdfplumber
import fitz  # PyMuPDF
from docx import Document
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt


@dataclass
class ResumeSections:
    name: str
    headline: str
    summary: str
    skills: str
    experience: str
    education: str
    projects: str


_ALLOWED_EXTENSIONS = {".pdf", ".docx"}


def _clean_text(s: str) -> str:
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """
    Best-effort PDF text extraction.
    Uses PyMuPDF for better extraction for many PDFs, with a fallback to pdfplumber.
    """
    text = ""
    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        parts: List[str] = []
        for page in doc:
            parts.append(page.get_text("text"))
        text = "\n".join(parts)
    except Exception:
        # Fallback
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            parts = [p.extract_text() or "" for p in pdf.pages]
            text = "\n".join(parts)

    return _clean_text(text)


def extract_text_from_docx(file_bytes: bytes) -> str:
    doc = Document(io.BytesIO(file_bytes))
    parts: List[str] = []
    for para in doc.paragraphs:
        t = para.text.strip()
        if t:
            parts.append(t)
    return _clean_text("\n".join(parts))


def extract_resume_sections(raw_text: str) -> ResumeSections:
    """
    Heuristic section extraction:
    - Identify headings like SUMMARY, PROFILE, SKILLS, EXPERIENCE, EDUCATION, PROJECTS.
    - Best-effort: if headings not found, create summary/skills from top lines.
    """
    text = raw_text

    # Normalize for heading detection
    upper = text.upper()

    def find_block(keyword_variants: List[str]) -> str:
        # Find first occurrence of any keyword, then capture until next known heading.
        heading_positions: List[Tuple[int, str]] = []
        for kw in keyword_variants:
            m = re.search(r"\b" + re.escape(kw) + r"\b", upper)
            if m:
                heading_positions.append((m.start(), kw))
        if not heading_positions:
            return ""

        start = min(heading_positions, key=lambda x: x[0])[0]

        known_next = [
            "EXPERIENCE",
            "WORK EXPERIENCE",
            "EDUCATION",
            "PROJECTS",
            "PROJECT",
            "SKILLS",
            "TECHNICAL SKILLS",
            "SUMMARY",
            "PROFILE",
            "QUALIFICATIONS",
            "OBJECTIVE",
            "CERTIFICATIONS",
        ]

        next_matches = []
        for kw in known_next:
            mm = re.search(r"\b" + re.escape(kw) + r"\b", upper[start + 1 :])
            if mm:
                next_matches.append(start + 1 + mm.start())

        end = min(next_matches) if next_matches else len(text)
        block = text[start:end]

        # Remove the heading itself
        block = re.sub(
            r"(?is)\b(" + "|".join([re.escape(k) for k in keyword_variants]) + r")\b[^\n]*",
            "",
            block,
            count=1,
        ).strip()

        return _clean_text(block)

    summary = find_block(["SUMMARY", "PROFILE", "OBJECTIVE", "QUALIFICATIONS"])
    skills = find_block(["SKILLS", "TECHNICAL SKILLS", "CORE SKILLS"])
    experience = find_block(["EXPERIENCE", "WORK EXPERIENCE", "PROFESSIONAL EXPERIENCE"])
    education = find_block(["EDUCATION"])
    projects = find_block(["PROJECTS", "PROJECT", "SELECTED PROJECTS"])

    # Name/headline best-effort from first non-empty lines
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    name = ""
    headline = ""
    if lines:
        name = lines[0]
    if len(lines) > 1:
        headline = lines[1]

    # If fields missing, best-effort fallback
    fallback_top = "\n".join(lines[:30])
    if not summary:
        summary = fallback_top

    if not skills:
        # look for comma-separated skill-like line
        candidate = ""
        for ln in lines[:60]:
            if "," in ln and len(ln) < 200:
                candidate = ln
                break
        if candidate:
            skills = candidate
        else:
            skills = ""

    if not experience:
        # take middle-ish part
        experience = "\n".join(lines[30:90]) if len(lines) > 90 else "\n".join(lines[30:]) if len(lines) > 30 else ""

    if not education:
        education = ""

    if not projects:
        projects = ""

    return ResumeSections(
        name=name.strip(),
        headline=headline.strip(),
        summary=summary.strip(),
        skills=skills.strip(),
        experience=experience.strip(),
        education=education.strip(),
        projects=projects.strip(),
    )


def _add_title(slide, title: str) -> None:
    title_box = slide.shapes.add_textbox(Inches(0.6), Inches(0.3), Inches(12.0), Inches(0.8))
    tf = title_box.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(34)
    p.font.bold = True
    p.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79)


def _add_body(slide, left: float, top: float, width: float, height: float, text: str, font_size: int = 18):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.clear()

    paragraphs = [p.strip() for p in re.split(r"\n{1,2}", text) if p.strip()]
    if not paragraphs:
        paragraphs = [""]

    for i, para in enumerate(paragraphs[:8]):
        if i == 0:
            p = tf.paragraphs[0]
        else:
            p = tf.add_paragraph()
        p.text = para
        p.font.size = Pt(font_size)
        p.font.color.rgb = RGBColor(0x22, 0x22, 0x22)


def build_pptx(sections: ResumeSections, output_path: str) -> None:
    prs = Presentation()
    # Wide default
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # Theme-ish colors
    accent = RGBColor(0x1F, 0x4E, 0x79)
    light_bg = RGBColor(0xF7, 0xFB, 0xFF)

    def set_background(slide):
        fill = slide.background.fill
        fill.solid()
        fill.fore_color.rgb = light_bg

    # Cover
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    set_background(slide)
    _add_title(slide, sections.name if sections.name else "Resume Profile")

    if sections.headline:
        box = slide.shapes.add_textbox(Inches(0.9), Inches(1.3), Inches(11.8), Inches(0.7))
        tf = box.text_frame
        tf.clear()
        p = tf.paragraphs[0]
        p.text = sections.headline
        p.font.size = Pt(22)
        p.font.bold = True
        p.font.color.rgb = accent

    _add_body(
        slide,
        left=0.9,
        top=2.0,
        width=11.7,
        height=4.8,
        text=sections.summary if sections.summary else " "
        ,
        font_size=16,
    )

    # Helper slide with a consistent title and two-column-ish content
    def add_section_slide(title: str, body: str):
        s = prs.slides.add_slide(prs.slide_layouts[6])
        set_background(s)
        _add_title(s, title)

        _add_body(
            s,
            left=0.8,
            top=1.5,
            width=12.0,
            height=5.7,
            text=body if body else "Not provided in the resume.",
            font_size=16,
        )
        return s

    if sections.skills:
        add_section_slide("Skills", sections.skills)
    else:
        add_section_slide("Skills", "Not provided in the resume.")

    if sections.experience:
        add_section_slide("Experience", sections.experience)
    else:
        add_section_slide("Experience", "Not provided in the resume.")

    if sections.education:
        add_section_slide("Education", sections.education)
    else:
        add_section_slide("Education", "Not provided in the resume.")

    if sections.projects:
        add_section_slide("Projects", sections.projects)
    else:
        add_section_slide("Projects", "Not provided in the resume.")

    prs.save(output_path)
