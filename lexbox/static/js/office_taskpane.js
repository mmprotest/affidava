async function callChatApi(query, mode, context) {
  const apiKey = window.localStorage.getItem('LEXBOX_API_KEY') || prompt('Enter Lexbox API key');
  if (!apiKey) {
    return { answer: 'API key required.', sources: [] };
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
    return { answer: 'Request failed.', sources: [] };
  }
  return response.json();
}

document.addEventListener('DOMContentLoaded', () => {
  const result = document.getElementById('result');
  const textarea = document.getElementById('input-text');
  document.querySelectorAll('button[data-mode]').forEach((button) => {
    button.addEventListener('click', async () => {
      const mode = button.dataset.mode;
      const context = textarea.value;
      const prompts = {
        precedent: 'Find precedent cases relevant to this matter.',
        draft: 'Draft legal advice based on the following context.',
        summary: 'Summarise the provided email text.',
      };
      result.textContent = 'Working...';
      const data = await callChatApi(prompts[mode], mode, context);
      result.textContent = `${data.answer}\nSources: ${JSON.stringify(data.sources)}`;
    });
  });
});
