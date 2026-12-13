/** Employee dashboard: summary, create, edit, cancel and list via AJAX. */
(function ($, App) {
  "use strict";

  const $tbody = $("#leave-table-body");
  const editModal = new bootstrap.Modal(document.getElementById("edit-modal"));

  /** Update the four summary cards from the loaded requests. */
  function renderSummary(leaves) {
    const counts = { Pending: 0, Approved: 0, Rejected: 0 };
    leaves.forEach(function (leave) {
      counts[leave.status] += 1;
    });
    $("#count-total").text(leaves.length);
    $("#count-pending").text(counts.Pending);
    $("#count-approved").text(counts.Approved);
    $("#count-rejected").text(counts.Rejected);
  }

  /** Render the request table without ever using .html() on data. */
  function renderRows(leaves) {
    $tbody.empty();
    if (leaves.length === 0) {
      $("<tr>")
        .append($("<td>", { colspan: 8, class: "text-center text-muted" })
          .text("No leave requests yet."))
        .appendTo($tbody);
      return;
    }

    leaves.forEach(function (leave) {
      const $actions = $("<td>", { class: "text-end" });
      if (leave.status === "Pending") {
        $("<button>", { class: "btn btn-sm btn-outline-primary me-1 edit-btn", type: "button" })
          .text("Edit").appendTo($actions);
        $("<button>", { class: "btn btn-sm btn-outline-danger cancel-btn", type: "button" })
          .text("Cancel").appendTo($actions);
      }

      $("<tr>")
        .data("leave", leave)
        .append(
          App.cell(leave.leave_type),
          App.cell(leave.start_date),
          App.cell(leave.end_date),
          App.cell(leave.days),
          App.cell(leave.reason, "reason-cell"),
          $("<td>").append(App.statusBadge(leave.status)),
          App.cell(leave.admin_comment),
          $actions
        )
        .appendTo($tbody);
    });
  }

  /** Fetch the employee's own requests and refresh the page sections. */
  function loadLeaves() {
    $("#table-loading").removeClass("d-none");
    return App.ajax("GET", "/ajax/leaves")
      .done(function (data) {
        renderSummary(data.leaves);
        renderRows(data.leaves);
      })
      .fail(App.handleError)
      .always(function () {
        $("#table-loading").addClass("d-none");
      });
  }

  // ---- Create ------------------------------------------------------------
  $("#leave-form").on("submit", function (event) {
    event.preventDefault();
    const $form = $(this);
    const $button = $form.find("button[type=submit]");
    if ($button.prop("disabled")) {
      return;
    }

    const payload = {
      leave_type: $("#leave_type").val(),
      start_date: $("#start_date").val(),
      end_date: $("#end_date").val(),
      reason: $("#reason").val().trim(),
    };

    // Friendly pre-check only; the API repeats every validation.
    if (payload.start_date && payload.end_date && payload.start_date > payload.end_date) {
      App.showAlert("warning", "End date must not be before start date.");
      return;
    }

    App.setBusy($button, true);
    App.ajax("POST", "/ajax/leaves", payload)
      .done(function () {
        $form[0].reset();
        App.showAlert("success", "Leave request submitted.");
        loadLeaves();
      })
      .fail(App.handleError)
      .always(function () {
        App.setBusy($button, false);
      });
  });

  // ---- Edit --------------------------------------------------------------
  $tbody.on("click", ".edit-btn", function () {
    const leave = $(this).closest("tr").data("leave");
    $("#edit-id").val(leave.id);
    $("#edit-leave_type").val(leave.leave_type);
    $("#edit-start_date").val(leave.start_date);
    $("#edit-end_date").val(leave.end_date);
    $("#edit-reason").val(leave.reason);
    $("#edit-errors").addClass("d-none").empty();
    editModal.show();
  });

  $("#edit-form").on("submit", function (event) {
    event.preventDefault();
    const $button = $(this).find("button[type=submit]");
    if ($button.prop("disabled")) {
      return;
    }

    const payload = {
      leave_type: $("#edit-leave_type").val(),
      start_date: $("#edit-start_date").val(),
      end_date: $("#edit-end_date").val(),
      reason: $("#edit-reason").val().trim(),
    };

    App.setBusy($button, true);
    App.ajax("PATCH", "/ajax/leaves/" + $("#edit-id").val(), payload)
      .done(function () {
        editModal.hide();
        App.showAlert("success", "Leave request updated.");
        loadLeaves();
      })
      .fail(function (jqXHR) {
        const $box = $("#edit-errors").removeClass("d-none").empty();
        App.errorMessages(jqXHR).forEach(function (message) {
          $("<div>").text(message).appendTo($box);
        });
      })
      .always(function () {
        App.setBusy($button, false);
      });
  });

  // ---- Cancel ------------------------------------------------------------
  $tbody.on("click", ".cancel-btn", function () {
    const $button = $(this);
    const leave = $button.closest("tr").data("leave");
    if (!window.confirm("Cancel this leave request?")) {
      return;
    }

    $button.prop("disabled", true);
    App.ajax("DELETE", "/ajax/leaves/" + leave.id)
      .done(function () {
        App.showAlert("success", "Leave request cancelled.");
        loadLeaves();
      })
      .fail(function (jqXHR) {
        $button.prop("disabled", false);
        App.handleError(jqXHR);
      });
  });

  $("#refresh-btn").on("click", loadLeaves);
  loadLeaves();
})(jQuery, window.App);
