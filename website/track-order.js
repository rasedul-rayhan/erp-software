document.addEventListener('DOMContentLoaded', function () {
  var form = document.getElementById('track-form');
  var referenceInput = document.getElementById('order-reference-input');
  var feedback = document.getElementById('tracking-feedback');
  var result = document.getElementById('tracking-result');
  var title = document.getElementById('tracking-title');
  var referenceNode = document.getElementById('tracking-reference');
  var statusNode = document.getElementById('tracking-status');
  var dateNode = document.getElementById('tracking-date');
  var requestedReference = new URLSearchParams(window.location.search).get('reference');
  if (requestedReference) referenceInput.value = requestedReference;

  form.addEventListener('submit', function (event) {
    event.preventDefault();
    if (!form.reportValidity()) return;

    var reference = referenceInput.value.trim().toUpperCase();
    result.hidden = true;
    feedback.textContent = 'Looking up your order…';
    fetch('/api/orders/' + encodeURIComponent(reference))
      .then(function (response) {
        return response.json().then(function (data) {
          if (!response.ok) throw new Error(response.status === 404
            ? 'No order was found for that reference.'
            : (data.message || 'The order could not be looked up.'));
          return data;
        });
      })
      .then(function (order) {
        feedback.textContent = '';
        result.hidden = false;
        title.textContent = 'Order found';
        referenceNode.textContent = order.reference;
        statusNode.textContent = order.status.replace(/_/g, ' ');
        dateNode.textContent = new Date(order.createdAt).toLocaleString();
      })
      .catch(function (error) {
        feedback.textContent = error.message || 'Could not connect to the store. Please try again.';
      });
  });
});
