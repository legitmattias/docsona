// DOM elements
const repoUrlInput = document.getElementById('repo-url');
const accessTokenInput = document.getElementById('access-token');
const generateBtn = document.getElementById('generate-btn');
const errorMessage = document.getElementById('error-message');
const criteriaCheckboxes = document.querySelectorAll('input[name="criteria"]');
const outputPlaceholder = document.getElementById('output-placeholder');
const outputContent = document.getElementById('output-content');
const loadingState = document.getElementById('loading-state');
const docContent = document.getElementById('doc-content');
const repoNameEl = document.getElementById('repo-name');
const copyBtn = document.getElementById('copy-btn');
const downloadBtn = document.getElementById('download-btn');

let lastDocumentationText = '';

repoUrlInput.addEventListener('input', () => {
  updateGenerateButtonState();
  clearErrorMessage();
});

// Remember the access token across visits (kept only in this browser).
accessTokenInput.addEventListener('input', () => {
  localStorage.setItem('accessToken', accessTokenInput.value.trim());
  updateGenerateButtonState();
  clearErrorMessage();
});

generateBtn.addEventListener('click', generateDocumentation);
copyBtn.addEventListener('click', copyToClipboard);
downloadBtn.addEventListener('click', downloadMarkdown);

criteriaCheckboxes.forEach(checkbox => {
  checkbox.addEventListener('change', updateGenerateButtonState);
});

function updateGenerateButtonState() {
  const hasUrl = repoUrlInput.value.trim().length > 0;
  const hasToken = accessTokenInput.value.trim().length > 0;
  const hasSelectedCriteria = Array.from(criteriaCheckboxes).some(cb => cb.checked);
  generateBtn.disabled = !(hasUrl && hasToken && hasSelectedCriteria);
}

function showError(message) {
  errorMessage.textContent = message;
  errorMessage.classList.add('show');
}

function clearErrorMessage() {
  errorMessage.textContent = '';
  errorMessage.classList.remove('show');
}

function isValidGithubUrl(url) {
  try {
    const parsed = new URL(url);
    return parsed.hostname === 'github.com' || parsed.hostname === 'www.github.com';
  } catch {
    return false;
  }
}

function getSelectedCriteria() {
  return Array.from(criteriaCheckboxes)
    .filter(cb => cb.checked)
    .map(cb => cb.value);
}

async function generateDocumentation() {
  const repoUrl = repoUrlInput.value.trim();
  const criteria = getSelectedCriteria();

  if (!repoUrl) {
    showError('Please enter a repository URL');
    return;
  }

  if (!isValidGithubUrl(repoUrl)) {
    showError('Please enter a valid GitHub URL (e.g., https://github.com/owner/repo)');
    return;
  }

  if (criteria.length === 0) {
    showError('Please select at least one criteria');
    return;
  }

  clearErrorMessage();
  showLoading();

  try {
    // Relative path so it resolves regardless of the base path the app is mounted under.
    const response = await fetch('api/generate', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Access-Token': accessTokenInput.value.trim(),
      },
      body: JSON.stringify({
        repo_url: repoUrl,
        criteria: criteria,
      }),
    });

    if (!response.ok) {
      const errorData = await response.json().catch(() => ({}));
      throw new Error(errorData.detail || `Error: ${response.statusText}`);
    }

    const data = await response.json();
    displayDocumentation(data);
  } catch (error) {
    showError(`Failed to generate documentation: ${error.message}`);
    hideLoading();
  }
}

function displayDocumentation(data) {
  hideLoading();

  const repoName = data.repository_name || 'Generated Documentation';
  lastDocumentationText = data.documentation_markdown || '';

  // HTML is rendered server-side.
  repoNameEl.textContent = repoName;
  docContent.innerHTML = data.documentation_html || '';

  outputPlaceholder.style.display = 'none';
  outputContent.style.display = 'flex';
}

function showLoading() {
  outputPlaceholder.style.display = 'none';
  outputContent.style.display = 'none';
  loadingState.style.display = 'flex';
}

function hideLoading() {
  loadingState.style.display = 'none';
}

async function copyToClipboard() {
  try {
    await navigator.clipboard.writeText(lastDocumentationText);

    const originalText = copyBtn.textContent;
    copyBtn.textContent = '✓ Copied!';
    setTimeout(() => {
      copyBtn.textContent = originalText;
    }, 2000);
  } catch (error) {
    showError('Failed to copy to clipboard: ' + error.message);
  }
}

function downloadMarkdown() {
  const repoName = repoNameEl.textContent || 'documentation';
  const filename = `${repoName.replace(/\s+/g, '_')}.md`;

  const blob = new Blob([lastDocumentationText], { type: 'text/markdown' });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;

  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

document.addEventListener('DOMContentLoaded', () => {
  accessTokenInput.value = localStorage.getItem('accessToken') || '';
  updateGenerateButtonState();
});
