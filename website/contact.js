document.addEventListener('DOMContentLoaded', function () {
  var form = document.getElementById('contact-form');
  var feedback = document.getElementById('contact-feedback');
  if (!form || !feedback) return;

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    if (!form.reportValidity()) return;
    form.reset();
    feedback.textContent = 'Thanks for your message. This demo did not send or save it.';
  });
});
