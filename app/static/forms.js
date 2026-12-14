document.addEventListener('submit', event => {
  const button = event.submitter;
  if (!button) return;
  const generating = button.formAction.endsWith('/agenda');
  if (generating) {
    const {topic, duration} = button.form.elements;
    if (!topic.reportValidity() || !duration.reportValidity()) {
      event.preventDefault();
      return;
    }
  }
  button.dataset.label = button.textContent;
  button.textContent = generating ? 'Generating agenda…' : 'Please wait…';
  event.target.setAttribute('aria-busy', 'true');
});

window.addEventListener('pageshow', () => {
  for (const button of document.querySelectorAll('button[data-label]')) {
    button.textContent = button.dataset.label;
    button.form.removeAttribute('aria-busy');
  }
});
