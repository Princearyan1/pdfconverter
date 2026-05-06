import os
import uuid

from django.conf import settings
from django.http import FileResponse, HttpResponseBadRequest, JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from .ppt_builder import (
    build_pptx,
    extract_text_from_docx,
    extract_text_from_pdf,
    extract_resume_sections,
)


def index(request):
    return render(request, "converter/index.html")


@csrf_exempt
def preview_resume(request):
    """
    Returns extracted best-effort sections as JSON for UI preview.
    """
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")

    upload = request.FILES.get("resume")
    if not upload:
        return HttpResponseBadRequest("resume file is required")

    ext = os.path.splitext(upload.name)[1].lower()
    if ext != ".pdf":
        return HttpResponseBadRequest("Only .pdf is allowed")

    # Read bytes for extraction (no need to persist uploads for preview)
    file_bytes = upload.read()

    try:
        raw_text = extract_text_from_pdf(file_bytes)
        sections = extract_resume_sections(raw_text)
    except Exception as e:
        return JsonResponse({"error": f"Preview failed: {str(e)}"}, status=400)

    return JsonResponse(
        {
            "name": sections.name,
            "headline": sections.headline,
            "summary": sections.summary,
            "skills": sections.skills,
            "experience": sections.experience,
            "education": sections.education,
            "projects": sections.projects,
        }
    )


@csrf_exempt
def convert_resume(request):
    if request.method != "POST":
        return HttpResponseBadRequest("POST required")

    upload = request.FILES.get("resume")
    if not upload:
        return HttpResponseBadRequest("resume file is required")

    ext = os.path.splitext(upload.name)[1].lower()
    if ext != ".pdf":
        return HttpResponseBadRequest("Only .pdf is allowed")

    in_dir = os.path.join(settings.MEDIA_ROOT, "uploads")
    out_dir = os.path.join(settings.MEDIA_ROOT, "outputs")
    os.makedirs(in_dir, exist_ok=True)
    os.makedirs(out_dir, exist_ok=True)

    job_id = uuid.uuid4().hex
    input_path = os.path.join(in_dir, f"{job_id}{ext}")
    output_path = os.path.join(out_dir, f"profile_{job_id}.pptx")

    # Save upload to temp
    with open(input_path, "wb") as f:
        for chunk in upload.chunks():
            f.write(chunk)

    # Read bytes for extraction
    with open(input_path, "rb") as f:
        file_bytes = f.read()

    try:
        raw_text = extract_text_from_pdf(file_bytes)
        sections = extract_resume_sections(raw_text)
        build_pptx(sections, output_path)
    except Exception as e:
        return JsonResponse({"error": f"Conversion failed: {str(e)}"}, status=400)

    # Return as download (browser usually saves to user's Downloads folder)
    response_file = open(output_path, "rb")
    return FileResponse(
        response_file,
        as_attachment=True,
        filename=os.path.basename(output_path),
    )
