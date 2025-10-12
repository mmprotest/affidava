async function callChatApi(query, mode, context) {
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
    body: JSON.stringify({ query: context ? `${query}\n${context}` : query, mode }),
  });
  if (!response.ok) {
    return { answer: 'Request failed.', sources: [], disclosure: '' };
  }
  return response.json();
}

function formatFootnotes(sources) {
  if (!sources || !sources.length) {
    return '';
  }
  return sources
    .map((source, index) => `[${index + 1}] ${source.source_title} – ${source.pinpoint} (${source.url_or_doc_id})`)
    .join('\n');
}

function renderResult(resultEl, data) {
  const footnotes = formatFootnotes(data.sources);
  const disclosure = data.disclosure ? `\n\n${data.disclosure}` : '';
  const sourcesBlock = footnotes ? `\n\nSources:\n${footnotes}` : '\n\nSources: None';
  resultEl.textContent = `${data.answer}${disclosure}${sourcesBlock}`;
}

function insertDraftIntoDocument(answer, disclosure, footnotes, includeFootnotes) {
  if (window.Office && Office.context && Office.context.document && Office.context.document.setSelectedDataAsync) {
    Office.context.document.setSelectedDataAsync(
      `${answer}\n\n${disclosure}`,
      { coercionType: Office.CoercionType.Text },
      () => {
        if (includeFootnotes && footnotes) {
          Office.context.document.body.insertText(`\n${footnotes}`, 'End');
        }
      },
    );
  }
}

document.addEventListener('DOMContentLoaded', () => {
  const result = document.getElementById('result');
  const textarea = document.getElementById('input-text');
  const footnoteToggle = document.getElementById('footnote-toggle');

  document.querySelectorAll('button[data-mode]').forEach((button) => {
    button.addEventListener('click', async () => {
      const mode = button.dataset.mode;
      const context = textarea.value.trim();
      const prompts = {
        precedent: 'Find precedent cases relevant to this matter.',
        draft: 'Draft legal advice based on the following context.',
        summary: 'Summarise the provided email text.',
      };
      result.textContent = 'Working...';
      const data = await callChatApi(prompts[mode], mode, context);
      renderResult(result, data);
      if (mode === 'draft') {
        const footnotes = formatFootnotes(data.sources);
        insertDraftIntoDocument(data.answer, data.disclosure || '', footnotes, footnoteToggle.checked);
      }
    });
  });
});
