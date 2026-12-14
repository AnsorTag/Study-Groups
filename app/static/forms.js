document.addEventListener('submit', event => {
  const button = event.submitter;
  const form = event.target;
  if (!button) return;
  if (form.hasAttribute('aria-busy')) {
    event.preventDefault();
    return;
  }
  const generating = button.matches('[formaction$="/agenda"]');
  if (generating) {
    const {topic, duration, agenda} = form.elements;
    if (!topic.reportValidity() || !duration.reportValidity() ||
        (agenda.value.trim() && !window.confirm('Replace the current agenda with a new draft?'))) {
      event.preventDefault();
      return;
    }
    form.querySelector('.progress').textContent = 'Generating an AI agenda… Your session has not been saved.';
  }
  button.dataset.label = button.textContent;
  button.textContent = generating ? 'Generating…' : 'Please wait…';
  form.setAttribute('aria-busy', 'true');
});

window.addEventListener('pageshow', () => {
  for (const button of document.querySelectorAll('button[data-label]')) {
    button.textContent = button.dataset.label;
    button.form.removeAttribute('aria-busy');
    const progress = button.form.querySelector('.progress');
    if (progress) progress.textContent = '';
  }
});
