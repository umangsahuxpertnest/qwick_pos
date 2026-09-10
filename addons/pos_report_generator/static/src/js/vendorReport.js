/** @odoo-module **/

import { Component, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { registry } from "@web/core/registry";
import { loadJS, loadCSS } from '@web/core/assets'
class VendorReport extends Component {
  setup() {
    this.orm = useService("orm");
    this.state = {
      records: [],
      selectedVendors: [],
      vendors:[]
    };
    onWillStart(async () => {
        // await loadJS("https://cdn.jsdelivr.net/npm/vanilla-datatables@latest/dist/vanilla-dataTables.min.js")
        // await loadCSS("https://cdn.jsdelivr.net/npm/vanilla-datatables@latest/dist/vanilla-dataTables.min.css")
            await loadCSS("https://cdn.datatables.net/2.2.1/css/dataTables.dataTables.css")
            await loadCSS("https://cdn.datatables.net/buttons/3.2.0/css/buttons.dataTables.css")
            await loadJS("https://code.jquery.com/jquery-3.7.1.js")
            await loadJS("https://cdn.datatables.net/2.2.1/js/dataTables.js")
            await loadJS("https://cdn.datatables.net/buttons/3.2.0/js/dataTables.buttons.js")
            await loadJS("https://cdn.datatables.net/buttons/3.2.0/js/buttons.dataTables.js")
            await loadJS("https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js")
            await loadJS("https://cdnjs.cloudflare.com/ajax/libs/pdfmake/0.2.7/pdfmake.min.js")
            await loadJS("https://cdnjs.cloudflare.com/ajax/libs/pdfmake/0.2.7/vfs_fonts.js")
            await loadJS("https://cdn.datatables.net/buttons/3.2.0/js/buttons.html5.min.js")
            await loadJS("https://cdn.datatables.net/buttons/3.2.0/js/buttons.print.min.js")
    })
    this.loadFilters();
  }

  async willStart() {
    await this.loadVendorPurchaseHistory();
  }

  async loadFilters() {
    try {

        // Load vendors
        this.state.vendors = await this.orm.searchRead(
            "res.partner",
            [],
            ["id", "complete_name"]
        );
        this.render()
    } catch (error) {
        console.error("Error loading filters:", error);
    }
}

  async loadVendorPurchaseHistory() {
    const dateFromValue = document.getElementById("date_from").value;
    const dateToValue = document.getElementById("date_to").value;

    const filterdata = { date_from: dateFromValue, date_to: dateToValue, vendor: this.state.selectedVendors };
    console.log(filterdata);

    // Fetch vendor purchase history
    this.state.records = await this.orm.call(
      "purchase.order",
      "get_vendor_purchase_history",
      [filterdata]
    ); // Replace `1` with dynamic vendor_id
    console.log(this.state.records);

    var myTable = document.querySelector("#dt-report");
    setTimeout(() => {
        var datatable = new DataTable(document.getElementById('dt-report'),{
          pageLength: 25, // Set default page length
          layout: {
              topEnd: {
                  buttons: ['copy', 'csv', 'excel', 'pdf', 'print'],
                  search: {
                      placeholder: 'Search here'
                  }
              }
          },
          footerCallback: function ( row, data, start, end, display ) {
              var api = this.api();
              // console.log("COLUM ",api.column(1, { page: 'all'} ).data())

              const formatCurrency = (value) => {
                  return value.toLocaleString("en-US", {
                      style: "currency",
                      currency: "USD",
                  });
              }
              const parseCurrency = (formattedValue) => {
                  // Remove non-numeric characters except for the decimal point
                  // console.log("STRING ",formattedValue)
                  if (typeof formattedValue !== "string") {
                      formattedValue = formattedValue.toString();
                  }
              
                  // Remove non-numeric characters except for the decimal point
                  const numericValue = formattedValue.replace(/[^0-9.-]+/g, "");
                  return parseFloat(numericValue) || 0;
              }
              // let nb_cols = api.columns().nodes().length;
              let nb_cols = api.columns().nodes().length - 1;
              var j = 5;
              while(j < nb_cols){
                  var pageTotal = api
              .column( j, { page: 'all'} )
              .data()
              .reduce( function (a, b) {
                  // console.log("AB ",a,b)
                  if(j == 5) {
                    return Number(a) + Number(b);
                  } else {
                    return formatCurrency(Number(parseCurrency(a)) + Number(parseCurrency(b)));
                  }
              }, 0 );
              // Update footer
              $( api.column( j ).footer() ).html(`<strong>${pageTotal}</strong>`);
                          j++;
              }
          } 
      });

      let columnList = document.getElementById("columnlist");
      columnList.innerHTML = "Show/Hide Columns: ";

      // Loop through DataTable columns and create toggle links
      datatable.columns().every(function (index) {
          let columnTitle = this.header().textContent; // Get column name from table header
          let link = document.createElement("a");

          link.href = "#";
          link.className = "toggle-vis";
          link.setAttribute("data-column", index);
          link.textContent = columnTitle;

          // Add click event to toggle visibility
          link.addEventListener("click", function (e) {
              e.preventDefault();

              let column = datatable.column(index);
              let isVisible = column.visible();
              column.visible(!isVisible);

              // Toggle 'hidden' class based on visibility state
              this.classList.toggle("hidden", isVisible);
          });

          columnList.appendChild(link);
      });

       myTable.style.display = "inline-table";
    },500)

    this.render();
  }

  async apply_filter() {
    await this.loadVendorPurchaseHistory();
  }

  updateVendors(event) {
    const selectedOptions = Array.from(event.target.selectedOptions);
    this.state.selectedVendors = selectedOptions.map((option) =>
        parseInt(option.value)
    );
    console.log("Selected vendors:", this.state.selectedVendors);
  }

  print_pdf() {
    const content = document.getElementById('maintable').innerHTML;
    const printWindow = window.open('', '_blank');
    printWindow.document.open();
    printWindow.document.write(`
        <html>
            <head>
                <title>Vendor Purchase History Report</title>
                <style>
                    /* Add any custom styles here for better print formatting */
                    table {
                        width: 100%;
                        border-collapse: collapse;
                    }
                    th, td {
                        border: 1px solid black;
                        padding: 8px;
                        text-align: left;
                    }
                    th {
                        background-color: #f2f2f2;
                    }
                </style>
            </head>
            <body>
                <h1>Vendor Purchase History Report</h1>
                ${content}
            </body>
        </html>
    `);
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
    printWindow.close();
}

}

VendorReport.template = "VendorReport";
registry.category("actions").add("pos_vendor_r", VendorReport);

export default VendorReport;
