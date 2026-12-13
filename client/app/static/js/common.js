/**
 * Shared helpers used by every page.
 *
 * Security notes:
 *  - All dynamic text is inserted with .text(), never .html(), so untrusted
 *    strings can never run as markup.
 *  - The CSRF token is sent in a header on every state-changing request.
 *  - The API access token never reaches the browser; only a session cookie does.
 */
(function ($, window) {
  "use strict";

  const csrfToken = $('meta[name="csrf-token"]').attr("content");

  const App = {};

  /** Show a dismissible Bootstrap alert. `lines` may be a string or an array. */
  App.showAlert = function (type, lines) {
    const $alert = $("<div>", {
      class: "alert alert-" + type + " alert-dismissible fade show",
      role: "alert",
    });
    [].concat(lines).forEach(function (line) {
      $("<div>").text(line).appendTo($alert);
    });
    $("<button>", {
      type: "button",
      class: "btn-close",
      "data-bs-dismiss": "alert",
    }).appendTo($alert);
    $("#alert-area").empty().append($alert);
  };

  /** Turn an API error response into a list of readable messages. */
  App.errorMessages = function (jqXHR) {
    const body = jqXHR.responseJSON || {};
    const messages = [body.error || "Something went wrong. Please try again."];
    if (body.details && typeof body.details === "object") {
      Object.keys(body.details).forEach(function (field) {
        messages.push(field + ": " + body.details[field]);
      });
    }
    return messages;
  };

  /** Handle a failed AJAX call; sends the user to login when the session ended. */
  App.handleError = function (jqXHR) {
    const body = jqXHR.responseJSON || {};
    if (jqXHR.status === 401 && body.redirect) {
      App.showAlert("warning", body.error || "Please sign in again.");
      window.setTimeout(function () {
        window.location.href = body.redirect;
      }, 1500);
      return;
    }
    App.showAlert("danger", App.errorMessages(jqXHR));
  };

  /** Disable a submit button and show its spinner while a request runs. */
  App.setBusy = function ($button, busy) {
    $button.prop("disabled", busy);
    $button.find(".spinner-border").toggleClass("d-none", !busy);
  };

  /** Send an AJAX request to the client's own routes (JSON in / JSON out). */
  App.ajax = function (method, url, body) {
    const options = {
      url: url,
      method: method,
      dataType: "json",
      headers: { "X-CSRFToken": csrfToken },
    };
    if (body !== undefined && method === "GET") {
      options.data = body;
    } else if (body !== undefined) {
      options.contentType = "application/json";
      options.data = JSON.stringify(body);
    }
    return $.ajax(options);
  };

  /** Build a coloured status badge. */
  App.statusBadge = function (status) {
    return $("<span>", { class: "badge badge-status-" + status }).text(status);
  };

  /** Build a plain table cell with safe text. */
  App.cell = function (text, className) {
    return $("<td>", { class: className || "" }).text(text === null ? "" : text);
  };

  // Logout button (present on every authenticated page).
  $(document).on("click", "#logout-btn", function () {
    App.ajax("POST", "/logout", {})
      .done(function (data) {
        window.location.href = data.redirect;
      })
      .fail(App.handleError);
  });

  window.App = App;
})(jQuery, window);
