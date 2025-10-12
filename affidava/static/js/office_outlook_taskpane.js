async function summarizeEmail(body) {
  const apiKey = window.localStorage.getItem('AFFIDAVA_API_KEY') || prompt('Enter Affidava API key');
  if (!apiKey) {
    return { answer: 'API key required.', sources: [], disclosure: '' };
  }
  const response = await fetch('/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-KEY': apiKey,
    },
    body: JSON.stringify({ query: `Summarise this email thread:\n${body}`, mode: 'email-thread' }),
  });
  if (!response.ok) {
    return { answer: 'Request failed.', sources: [], disclosure: '' };
  }
  return response.json();
}

function renderSummary(resultEl, disclosureEl, data) {
  const points = data.answer
    .split(/\n+/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0);
  const footnotes = data.sources
    .map((source, index) => `<li>[${index + 1}] ${source.source_title} – ${source.pinpoint} (${source.url_or_doc_id})</li>`)
    .join('');
  resultEl.innerHTML = points.length
    ? `<ul>${points.map((item) => `<li>${item}</li>`).join('')}</ul>`
    : `<p>${data.answer}</p>`;
  if (footnotes) {
    resultEl.innerHTML += `<h4>Sources</h4><ol>${footnotes}</ol>`;
  }
  disclosureEl.textContent = data.disclosure || '';
  return points;
}

document.addEventListener('DOMContentLoaded', () => {
  const bodyInput = document.getElementById('email-body');
  const summarizeButton = document.getElementById('summarize');
  const insertButton = document.getElementById('insert-reply');
  const resultEl = document.getElementById('summary-result');
  const disclosureEl = document.getElementById('summary-disclosure');
  let latestSummaryLines = [];
  let latestDisclosure = '';

  summarizeButton.addEventListener('click', async () => {
    const body = bodyInput.value.trim();
    if (!body) {
      resultEl.textContent = 'Please provide some email text.';
      return;
    }
    resultEl.textContent = 'Summarising...';
    insertButton.disabled = true;
    const data = await summarizeEmail(body);
    latestSummaryLines = renderSummary(resultEl, disclosureEl, data);
    latestDisclosure = data.disclosure || '';
    insertButton.disabled = latestSummaryLines.length === 0;
  });

  insertButton.addEventListener('click', async () => {
    if (!latestSummaryLines.length) {
      return;
    }
    const textBlock = `${latestSummaryLines.map((line) => `• ${line}`).join('\n')}${latestDisclosure ? `\n\n${latestDisclosure}` : ''}`;
    try {
      await navigator.clipboard.writeText(textBlock);
      insertButton.textContent = 'Copied!';
      setTimeout(() => {
        insertButton.textContent = 'Insert into reply';
      }, 1500);
    } catch (err) {
      console.error('Clipboard error', err);
      insertButton.textContent = 'Copy failed';
      setTimeout(() => {
        insertButton.textContent = 'Insert into reply';
      }, 1500);
    }
  });
});
