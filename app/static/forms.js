document.addEventListener('submit', event => {
  const button = event.submitter;
  if (!button) return;
  button.dataset.label = button.textContent;
  button.textContent = button.formAction.endsWith('/agenda') ? 'Generating agenda…' : 'Please wait…';
  event.target.setAttribute('aria-busy', 'true');
});

window.addEventListener('pageshow', () => {
  for (const button of document.querySelectorAll('button[data-label]')) {
    button.textContent = button.dataset.label;
    button.form.removeAttribute('aria-busy');
  }
});
