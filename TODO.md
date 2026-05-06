# TODO - Resume Converter (Django) -> Profile PPT

- [x] Scaffold Django project + basic app
- [x] Add Django settings for media/static, file upload limits
- [x] Implement backend endpoint/page:
  - [x] Validate upload file type: .pdf or .docx only
  - [x] Save uploaded file to server temp directory
  - [x] Extract resume text (PDF -> text, DOCX -> text)
  - [x] Generate .pptx using `python-pptx`
  - [x] Return PPTX for download (browser will save to Downloads)
- [x] Implement PPT builder:
  - [x] Create simple slides layout (Cover, Summary, Skills, Experience, Education, Projects)
  - [x] Best-effort parsing from extracted text into sections
- [x] Create frontend UI (HTML/CSS/JS):
  - [x] File picker with client-side validation (.pdf/.docx only)
  - [x] Upload + progress/status display
- [x] Wire frontend to backend routes
- [ ] Add README + run instructions
- [ ] Smoke test flow using sample resumes (docx/pdf) if available
