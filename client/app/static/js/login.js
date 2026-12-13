/** Login page: submit credentials through AJAX and follow the redirect. */
(function ($, App) {
  "use strict";

  $("#login-form").on("submit", function (event) {
    event.preventDefault();

    const $button = $(this).find("button[type=submit]");
    if ($button.prop("disabled")) {
      return; // Prevent duplicate submissions.
    }

    const email = $("#email").val().trim();
    const password = $("#password").val();
    if (!email || !password) {
      App.showAlert("warning", "Please enter your email and password.");
      return;
    }

    App.setBusy($button, true);
    App.ajax("POST", "/login", { email: email, password: password })
      .done(function (data) {
        window.location.href = data.redirect;
      })
      .fail(function (jqXHR) {
        $("#password").val("");
        App.handleError(jqXHR);
      })
      .always(function () {
        App.setBusy($button, false);
      });
  });
})(jQuery, window.App);
