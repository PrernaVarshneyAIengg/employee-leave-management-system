/** Admin dashboard: list/filter all requests and approve or reject them. */
(function ($, App) {
  "use strict";

  const $tbody = $("#leave-table-body");
  const decisionModal = new bootstrap.Modal(document.getElementById("decision-modal"));
  const historyModal = new bootstrap.Modal(document.getElementById("history-modal"));

  /** Collect the non-empty filter values for the query string. */
  function currentFilters() {
    const filters = {
      status: $("#f-status").val(),
      employee_id: $("#f-employee").val(),
      from_date: $("#f-from").val(),
      to_date: $("#f-to").val(),
    };
    Object.keys(filters).forEach(function (key) {
      if (!filters[key]) {
        delete filters[key];
      }
    });
    return filters;
  }

  function renderRows(leaves) {
    $tbody.empty();
    $("#result-count").text(leaves.length + (leaves.length === 1 ? " record" : " records"));

    if (leaves.length === 0) {
      $("<tr>")
        .append($("<td>", { colspan: 9, class: "text-center text-muted" })
          .text("No requests match the filters."))
        .appendTo($tbody);
      return;
    }

    leaves.forEach(function (leave) {
      const $actions = $("<td>", { class: "text-end" });
      if (leave.status === "Pending") {
        $("<button>", { class: "btn btn-sm btn-outline-primary me-1 decide-btn", type: "button" })
          .text("Review").appendTo($actions);
      }
      $("<button>", { class: "btn btn-sm btn-outline-secondary history-btn", type: "button" })
        .text("History").appendTo($actions);

      $("<tr>")
        .data("leave", leave)
        .append(
          App.cell(leave.employee_name),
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

  function loadLeaves() {
    $("#table-loading").removeClass("d-none");
    // Fetch the complete admin list for headline metrics, then apply the UI filters.
    return App.ajax("GET", "/ajax/leaves")
      .done(function (allData) {
        const all = allData.leaves || [];
        $("#stat-total").text(all.length);
        $("#stat-pending").text(all.filter(x => x.status === "Pending").length);
        $("#stat-approved").text(all.filter(x => x.status === "Approved").length);
        const filters = currentFilters();
        App.ajax("GET", "/ajax/leaves", filters).done(function (data) {
          renderRows(data.leaves || []);
        }).fail(App.handleError);
      })
      .fail(App.handleError)
      .always(function () { $("#table-loading").addClass("d-none"); });
  }

  function showEmployeeHistory(employeeId, employeeName) {
    $("#history-title").text("Leave history — " + employeeName);
    $("#history-table-body").empty();
    $("#history-loading").removeClass("d-none");
    historyModal.show();
    App.ajax("GET", "/ajax/leaves", { employee_id: employeeId })
      .done(function (data) {
        const rows = data.leaves || [];
        if (!rows.length) {
          $("#history-table-body").append($("<tr>").append($('<td>', { colspan: 6, class: "text-center muted" }).text("No leave requests found for this employee.")));
          return;
        }
        rows.forEach(function (leave) {
          const submitted = leave.created_at ? new Date(leave.created_at).toLocaleDateString() : "—";
          const dates = leave.start_date + " to " + leave.end_date;
          $("#history-table-body").append($('<tr>')
            .append(App.cell(submitted), App.cell(leave.leave_type), App.cell(dates), App.cell(leave.days), $('<td>').append(App.statusBadge(leave.status)), App.cell(leave.admin_comment || "—")));
        });
      }).fail(App.handleError)
      .always(function () { $("#history-loading").addClass("d-none"); });
  }

  /** Fill the employee dropdown used for filtering / history. */
  function loadEmployees() {
    App.ajax("GET", "/ajax/employees")
      .done(function (data) {
        data.employees.forEach(function (employee) {
          $("<option>", { value: employee.id }).text(employee.full_name).appendTo("#f-employee");
        });
      })
      .fail(App.handleError);
  }

  // ---- Filters -----------------------------------------------------------
  $("#filter-form").on("submit", function (event) {
    event.preventDefault();
    loadLeaves();
  });

  $("#reset-btn").on("click", function () {
    $("#filter-form")[0].reset();
    loadLeaves();
  });

  // Open a dedicated, complete history view for the selected employee.
  $tbody.on("click", ".history-btn", function () {
    const leave = $(this).closest("tr").data("leave");
    showEmployeeHistory(leave.employee_id, leave.employee_name);
  });

  // ---- Decisions ---------------------------------------------------------
  $tbody.on("click", ".decide-btn", function () {
    const leave = $(this).closest("tr").data("leave");
    $("#decision-id").val(leave.id);
    $("#decision-comment").val("");
    $("#decision-errors").addClass("d-none").empty();
    $("#decision-title").text("Request from " + leave.employee_name);
    decisionModal.show();
  });

  function submitDecision(status) {
    const $buttons = $("#decision-approve, #decision-reject");
    if ($buttons.prop("disabled")) {
      return; // A decision is already in progress.
    }

    $buttons.prop("disabled", true);
    App.ajax("PATCH", "/ajax/leaves/" + $("#decision-id").val() + "/decision", {
      status: status,
      admin_comment: $("#decision-comment").val().trim(),
    })
      .done(function () {
        decisionModal.hide();
        App.showAlert("success", "Request " + status.toLowerCase() + ".");
        loadLeaves();
      })
      .fail(function (jqXHR) {
        const $box = $("#decision-errors").removeClass("d-none").empty();
        App.errorMessages(jqXHR).forEach(function (message) {
          $("<div>").text(message).appendTo($box);
        });
      })
      .always(function () {
        $buttons.prop("disabled", false);
      });
  }

  $("#decision-approve").on("click", function () { submitDecision("Approved"); });
  $("#decision-reject").on("click", function () { submitDecision("Rejected"); });

  loadEmployees();
  loadLeaves();
})(jQuery, window.App);
