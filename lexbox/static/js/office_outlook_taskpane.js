async function summarizeEmail(body) {
  const apiKey = window.localStorage.getItem('LEXBOX_API_KEY') || prompt('Enter Lexbox API key');
  const response = await fetch('/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-API-KEY': apiKey || '',
    },
    body: JSON.stringify({ query: `Summarise this email thread:\n${body}`, mode: 'outlook-summary' }),
  });
  if (!response.ok) {
    return { answer: 'Request failed.', sources: [] };
  }
  return response.json();
}

document.addEventListener('DOMContentLoaded', () => {
  const button = document.getElementById('summarize');
  const textarea = document.getElementById('email-body');
  const result = document.getElementById('result');
  button.addEventListener('click', async () => {
    result.textContent = 'Summarising...';
    const data = await summarizeEmail(textarea.value);
    result.textContent = `${data.answer}\nSources: ${JSON.stringify(data.sources)}`;
  });
});
