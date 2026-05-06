(function () {
  const form = document.getElementById("uploadForm");
  const resumeInput = document.getElementById("resumeInput");
  const pickBtn = document.getElementById("pickBtn");
  const fileMeta = document.getElementById("fileMeta");
  const dropZone = document.getElementById("dropZone");

  const statusText = document.querySelector("#status .status-text");
  const errorBox = document.getElementById("error");

  const downloadBtn = document.getElementById("downloadBtn");
  const tryAgainBtn = document.getElementById("tryAgainBtn");

  let selectedFile = null;

  const progressWrapper = document.createElement("div");
  progressWrapper.className = "progress";
  progressWrapper.innerHTML = '<div id="progressBar"></div>';
  let progressBarEl = null;

  function setStatus(text) {
    if (statusText) statusText.textContent = text;
  }

  function showError(msg) {
    if (!errorBox) return;
    errorBox.style.display = "block";
    errorBox.textContent = msg;
    setStatus("Please upload a valid PDF resume.");
  }

  function clearError() {
    if (!errorBox) return;
    errorBox.style.display = "none";
    errorBox.textContent = "";
  }

  function resetUIForNewFile() {
    selectedFile = null;
    clearError();

    if (fileMeta) fileMeta.textContent = "No file selected";
    if (downloadBtn) {
      downloadBtn.disabled = true;
      downloadBtn.textContent = "Download PPT";
    }

    setProgress(0);
    setStatus("Upload a file to start.");
  }

  function isAllowedFile(file) {
    if (!file) return false;
    return file.name.toLowerCase().endsWith(".pdf");
  }

  function escapeHtml(s) {
    const str = (s ?? "").toString();
    return str
      .replaceAll("&", "&amp;")
      .replaceAll("<", "<")
      .replaceAll(">", ">")
      .replaceAll('"', '"')
      .replaceAll("'", "&#039;");
  }

  function formatBlock(text) {
    if (!text) return `<span class="muted">Not provided</span>`;
    const safe = escapeHtml(text.toString().trim());
    return safe.replaceAll("\n", "<br/>");
  }

  function setProgress(pct) {
    if (!progressBarEl) return;
    const clamped = Math.max(0, Math.min(100, pct));
    progressBarEl.style.width = clamped + "%";
  }

  function handleFile(file) {
    clearError();

    if (!file) {
      selectedFile = null;
      if (fileMeta) fileMeta.textContent = "No file selected";
      if (downloadBtn) downloadBtn.disabled = true;
      setStatus("Upload a file to start.");
      return;
    }

    if (!isAllowedFile(file)) {
      selectedFile = null;
      if (fileMeta) fileMeta.textContent = "Invalid file type. Only PDF is allowed.";
      showError("Only .pdf files are allowed.");
      if (resumeInput) resumeInput.value = "";
      if (downloadBtn) downloadBtn.disabled = true;
      return;
    }

    selectedFile = file;

    if (fileMeta) fileMeta.textContent = `Selected: ${file.name}`;
    if (downloadBtn) downloadBtn.disabled = false;
    if (tryAgainBtn) tryAgainBtn.disabled = true; // becomes enabled after successful conversion
    setStatus("PDF selected. Click Download PPT.");
  }

  pickBtn?.addEventListener("click", () => resumeInput?.click());

  resumeInput?.addEventListener("change", () => {
    const file = resumeInput.files && resumeInput.files[0];
    handleFile(file);
  });

  // Drag & drop
  function preventDefaults(e) {
    e.preventDefault();
    e.stopPropagation();
  }

  if (dropZone) {
    ["dragenter", "dragover", "dragleave", "drop"].forEach((eventName) => {
      dropZone.addEventListener(eventName, (e) => preventDefaults(e));
    });

    dropZone.addEventListener("dragenter", () => dropZone.classList.add("drop-active"));
    dropZone.addEventListener("dragover", () => dropZone.classList.add("drop-active"));
    dropZone.addEventListener("dragleave", () => dropZone.classList.remove("drop-active"));
    dropZone.addEventListener("drop", (e) => {
      dropZone.classList.remove("drop-active");
      const dt = e.dataTransfer;
      const file = dt && dt.files && dt.files[0];
      handleFile(file);
    });

    dropZone.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") resumeInput?.click();
    });
  }

  tryAgainBtn?.addEventListener("click", () => {
    if (resumeInput) resumeInput.value = "";
    resetUIForNewFile();
  });

  downloadBtn?.addEventListener("click", async () => {
    const file = selectedFile || (resumeInput?.files && resumeInput.files[0]);
    if (!file) {
      showError("No file selected.");
      return;
    }
    if (!isAllowedFile(file)) {
      showError("Only .pdf files are allowed.");
      return;
    }

    clearError();
    downloadBtn.disabled = true;

    // init progress bar
    if (document.getElementById("progressBar")) {
      document.getElementById("progressBar").style.width = "0%";
    } else {
      progressWrapper.innerHTML = '<div id="progressBar"></div>';
      if (statusText?.parentElement) statusText.parentElement.appendChild(progressWrapper);
    }
    progressBarEl = document.getElementById("progressBar");
    setProgress(0);

    downloadBtn.textContent = "Generating PPT...";
    setStatus("Generating PPTX...");

    const formData = new FormData();
    formData.append("resume", file);

    const xhr = new XMLHttpRequest();
    xhr.open("POST", "/api/convert", true);
    xhr.responseType = "blob";

    xhr.upload.addEventListener("progress", (evt) => {
      if (!evt.lengthComputable || !progressBarEl) return;
      const percent = Math.round((evt.loaded / evt.total) * 70);
      setProgress(percent);
    });

    xhr.addEventListener("load", () => {
      if (xhr.status !== 200) {
        let msg = "Conversion failed.";
        try {
          const data = JSON.parse(xhr.responseText);
          if (data && data.error) msg = data.error;
        } catch (_) {}
        showError(msg);
        downloadBtn.disabled = false;
        downloadBtn.textContent = "Download PPT";
        setProgress(0);
        return;
      }

      setProgress(100);
      setStatus("Download starting...");

      const blob = xhr.response;
      const contentDisposition = xhr.getResponseHeader("Content-Disposition") || "";
      let filename = "profile.pptx";
      const match = contentDisposition.match(/filename="?([^"]+)"?/i);
      if (match && match[1]) filename = match[1];

      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);

      downloadBtn.disabled = false;
      downloadBtn.textContent = "Download PPT";
      setStatus("Done. Check your Downloads folder.");
      if (tryAgainBtn) tryAgainBtn.disabled = false;
    });

    xhr.addEventListener("error", () => {
      showError("Network error while generating PPT.");
      downloadBtn.disabled = false;
      downloadBtn.textContent = "Download PPT";
      setProgress(0);
    });

    xhr.send(formData);
  });

  form?.addEventListener("submit", (e) => e.preventDefault());
})();
