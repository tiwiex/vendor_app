frappe.ui.form.on("ToDo", {
  onload: function (frm) {
    frm.set_query("reference_type", function (txt) {
      return {
        filters: {
          issingle: 0,
        },
      };
    });
  },
  refresh: function (frm) {
    if (frm.doc.reference_type && frm.doc.reference_name) {
      frm.add_custom_button(__(frm.doc.reference_name), function () {
        frappe.set_route(
          "Form",
          frm.doc.reference_type,
          frm.doc.reference_name
        );
      });
    }

    if (!frm.doc.__islocal) {
      //Navari for Usual ToDos
      if (frm.doc.reference_type !== "Request for Quotation") {
        if (frm.doc.status !== "Closed") {
          frm.add_custom_button(
            __("Close"),
            function () {
              frm.set_value("status", "Closed");
              frm.save(null, function () {
                // back to list
                frappe.set_route("List", "ToDo");
              });
            },
            "fa fa-check",
            "btn-success"
          );
        } else {
          frm.add_custom_button(
            __("Reopen"),
            function () {
              frm.set_value("status", "Open");
              frm.save();
            },
            null,
            "btn-default"
          );
        }
        frm.add_custom_button(
          __("New"),
          function () {
            frappe.new_doc("ToDo");
          },
          null,
          "btn-default"
        );
        //Navari for RFQs
      } else {
        if (frm.doc.status !== "Closed") {
          frappe.call({
            method:
              "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.get_opening_stage",
            args: {
              rfq_name: frm.doc.reference_name,
            },
            callback: function (stageResponse) {
              const openingStage = stageResponse.message || {};
              if (openingStage.stage === "complete") {
                return;
              }
              frm.add_custom_button(
                __(openingStage.label || "Open Bids"),
                function () {
                  frappe.call({
                    method:
                      "vendor_app.vendor_app.doctype.request_for_quotation.request_for_quotation.open_supplier_quotations",
                    freeze: true,
                    args: {
                      rfq_name: frm.doc.reference_name,
                      stage: openingStage.stage,
                      todo_name: frm.doc.name,
                    },
                    callback: function (r) {
                      if (r.exc) {
                        return;
                      }
                      frappe.set_route("List", "ToDo");
                    },
                  });
                },
                "fa fa-check",
                "btn-success"
              );
            },
          });
        }
      }
    }
  },
});
