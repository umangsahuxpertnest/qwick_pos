/** @odoo-module */
import { registry } from "@web/core/registry";
import { Component, onWillStart, useRef, onMounted } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { loadJS, loadCSS } from '@web/core/assets'
const actionRegistry = registry.category("actions");

export class HourlyReport extends Component {
  setup() {
    super.setup(...arguments);
    this.orm = useService("orm");
    this.root = useRef("root-HourlyReport");
    this.table = useRef("table-view");
    this.report = useRef("report-type");
    this.wizard_id = this.props.action.context.wizard | null;
    onMounted(() => {
      this.start_function();
    });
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
  }
  start_function() {
    var self = this;
    self.initial_render = false;
    this.orm.call("pos.report", "create", [{}]).then((res) => {
      self.wizard_id = res;
    //   self.load_data(self.initial_render);
    //   self.apply_filter();
    });
  }



  load_data(initial_render = true) {
    let dates = [];
    var self = this;
    // Fetch weeks and other data from ORM
    const dateFromValue = this.root.el.querySelector(".date_from")?.value;
    const dateToValue = this.root.el.querySelector(".date_to")?.value;
    const dateStart = new Date(dateFromValue);
    const dateEnd = new Date(dateToValue);
    while (dateStart <= dateEnd) {
      // Add formatted date to array
      dates.push(dateStart.toISOString().split("T")[0]); // Extract only the date part (YYYY-MM-DD)

      // Increment dateStart by one day
      dateStart.setDate(dateStart.getDate() + 1);
    }
    dates = dates.slice(0, 12);
    const tableheadContainerSales = document.getElementById("priceth");
    const tableheadContainerQty = document.getElementById("qntyth");


    // Clear previous dynamic table headers (th with class 'mon_fld_dynamic')
    const dynamicHeaders =
      tableheadContainerSales.querySelectorAll(".mon_fld_dynamic");
    dynamicHeaders.forEach((header) => {
      header.remove(); // Remove the header element
    });

    const dynamicHeadersqty =
      tableheadContainerQty.querySelectorAll(".mon_fld_dynamic");
    // tableContainerqty.innerHTML = "";
    dynamicHeadersqty.forEach((header) => {
      header.remove(); // Remove the header element
    });

    const datafordisplay = dates;
    datafordisplay.forEach((date) => {
      const thSales = document.createElement("th");
      thSales.classList.add("mon_fld_dynamic");
      thSales.innerText = date;
      thSales.setAttribute("id", date);
      tableheadContainerSales.appendChild(thSales);

      const thQty = document.createElement("th");
      thQty.classList.add("mon_fld_dynamic");
      thQty.innerText = date;
      thQty.setAttribute("id", date);
      tableheadContainerQty.appendChild(thQty);
    });
    // const total_th_sales = document.createElement('th');
    // total_th_sales.classList.add('mon_fld_dynamic');
    // total_th_sales.innerText = 'Total';
    // tableheadContainerSales.appendChild(total_th_sales);

    // const total_th_qty = document.createElement('th');
    // total_th_qty.classList.add('mon_fld_dynamic');
    // total_th_qty.innerText = 'Total';
    // tableheadContainerQty.appendChild(total_th_qty);

    if (dateFromValue && dateToValue) {
      // console.log("\n\n>>>>>>>dateFromValue", dateFromValue);
      // console.log("\n\n>>>>>>>dateToValue", dateToValue);
    }
    this.orm
      .call("pos.order", "get_all_data", [])
      .then((response) => {
        if (response && response.cleaned_data) {
          this.populateTables(response.cleaned_data, dates);
        }
        console.log("Cleaned_data", response.cleaned_data);
      })
      .catch((error) => {
        console.error("Error loading data:", error);
      });
  }

  populateTables(cleanedData, dates) {
    // console.log("in the populate tables function");
    const salesTableBody = document.querySelector(".table_view_pr");
    const qtyTableBody = document.querySelector(".table_view_pr_count");
    // console.log("\n\n>>>>>Before", salesTableBody);

    // Clear existing rows except the first one (which contains hours)
    while (salesTableBody.children.length > 24) {
      salesTableBody.removeChild(salesTableBody.lastChild);
    }
    while (qtyTableBody.children.length > 24) {
      qtyTableBody.removeChild(qtyTableBody.lastChild);
    }

    // Populate data for each hour (0-23)
    for (let hour = 0; hour < 24; hour++) {
      const salesRow = salesTableBody.children[hour];
      const qtyRow = qtyTableBody.children[hour];
      // console.log("\n\n>>>>>Sale row child", salesRow);

      // Clear existing data cells
      while (salesRow.children.length > 1) {
        salesRow.removeChild(salesRow.lastChild);
      }
      while (qtyRow.children.length > 1) {
        qtyRow.removeChild(qtyRow.lastChild);
      }
      // console.log("\n\n>>>Date", dates);

      // Add data for each date
      dates.forEach((date) => {
        // Add sales (tax_inc) cell
        // console.log("data-hour", cleanedData[date]);
        const salesCell = document.createElement("td");
        salesCell.innerText =
           cleanedData[date]?.hours[hour]?.total_tax || "$0";
        salesRow.appendChild(salesCell);

        // Add quantity cell
        const qtyCell = document.createElement("td");
        qtyCell.innerText =
          cleanedData[date]?.hours[hour]?.total_quantity || "0";
        qtyRow.appendChild(qtyCell);
      });

      var myTable = document.querySelector("#dt-report");
      var myTable2 = document.querySelector("#dt-report-2");
      setTimeout(() => {
          if(!this.isDataTableInitialized(myTable)) {
            const table = $('#dt-report');
            const bodyColumns = table.find('tbody tr:first td').length; // Count body columns
            const footerColumns = table.find('tfoot tr:first td').length; // Count footer columns
  
            if (bodyColumns > footerColumns) {
                const footerRow = table.find('tfoot tr');
                for (let i = footerColumns; i < bodyColumns; i++) {
                    footerRow.append('<td></td>'); // Dynamically add footer columns
                }
                // console.log("Added columns to footer to match body columns");
            } else {
                // console.log("Footer already matches or exceeds body columns");
            }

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

                            var api = this.api();

                            let nb_cols = api.columns().nodes().length;

                            var j = 1;
                            while(j < nb_cols){
                                var pageTotal = api.column( j, { page: 'all'} ).data().reduce( function (a, b) {
                                // console.log("AB ",j,a,b)
                                return formatCurrency(Number(parseCurrency(a)) + Number(parseCurrency(b)));
                            }, 0 );
                            // console.log("J ",j,api.columns(j).footer())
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
                  if(index == 0) {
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
                    
                  }
                });

          }
          myTable.style.display = "inline-table";

          if(!this.isDataTableInitialized(myTable2)) {
            const table2 = $('#dt-report-2');
            const bodyColumns2 = table2.find('tbody tr:first td').length; // Count body columns
            const footerColumns2 = table2.find('tfoot tr:first td').length; // Count footer columns

            if (bodyColumns2 > footerColumns2) {
                const footerRow = table2.find('tfoot tr');
                for (let i = footerColumns2; i < bodyColumns2; i++) {
                    footerRow.append('<td></td>'); // Dynamically add footer columns
                }
                // console.log("Added columns to footer to match body columns");
            } else {
                // console.log("Footer already matches or exceeds body columns");
            }
            // console.log("INITIALIZING TABLE")
            var datatable2 = new DataTable(document.getElementById('dt-report-2'),{
                      pageLength: 25, // Set default page length
                      layout: {
                          topEnd: {
                              buttons: ['copy', 'csv', 'excel', 'pdf', 'print'],
                              search: {
                                  placeholder: 'Search here'
                              }
                          },
                      },
                      footerCallback: function ( row, data, start, end, display ) {
                                      

                        var api = this.api();

                        let nb_cols = api.columns().nodes().length;

                        var j = 1;
                        while(j < nb_cols){
                            var pageTotal = api.column( j, { page: 'all'} ).data().reduce( function (a, b) {
                            console.log("AB ",j,a,b)
                            return Number(a) + Number(b)
                        }, 0 );
                        // console.log("J ",j,pageTotal)
                        // Update footer
                        $( api.column( j ).footer() ).html(`<strong>${pageTotal}</strong>`);
                        j++;
                        }
                    }  
                  });

                  let columnList = document.getElementById("columnlist2");
                  columnList.innerHTML = "Show/Hide Columns: ";

                  // Loop through DataTable columns and create toggle links
                  datatable.columns().every(function (index) {
                    if(index == 0) {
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

                        // Append link to the placeholder div
                        columnList.appendChild(document.createTextNode(" ")); // Add space before link
                        columnList.appendChild(link);
                        columnList.appendChild(document.createTextNode(" - ")); // Separator
                    }
                  });

                  // Remove the last separator (" - ")
                  if (columnList.lastChild.nodeType === Node.TEXT_NODE) {
                      columnList.removeChild(columnList.lastChild);
                  }
          }
          myTable2.style.display = "inline-table";
      },500)

    }
  }
  
  isDataTableInitialized(selector) {
      return $.fn.dataTable.isDataTable(selector);
  }

  apply_filter() {
    var self = this;
    // Get the value of the date_from input element
    const dateFromValue = this.root.el.querySelector(".date_from")?.value;
    const dateToValue = this.root.el.querySelector(".date_to")?.value;

    if (!dateFromValue && !dateToValue) {
        alert('Error: Please assign both start date and end date.');
        return;
    }

    if (!dateFromValue) {
        alert('Error: Start date is required.');
        return;
    }

    if (!dateToValue) {
        alert('Error: End date is required.');
        return;
    }
    const dateStart = new Date(dateFromValue);
    const dateEnd = new Date(dateToValue);

    const timeDifference = Math.abs(dateEnd - dateStart);
    const dayDifference = timeDifference / (1000 * 60 * 60 * 24); // Convert milliseconds to days

    if (dayDifference > 12) {
        alert('Error: The difference between the start and end dates must be below or equal to 12 days.');
        return;
    } 

    console.log(dateFromValue, dateToValue);

    
    const dateFrom = new Date(dateFromValue);
    const dateTo = new Date(dateToValue);
    const filterData = {
    dateFrom: dateFromValue,
    dateTo: dateToValue,
    };

    this.orm.call("pos.order", "apply_filter", [filterData]).then((data) => {
    console.log("Filter applied:", data);
    this.load_data();
    });
   
  }
  print_pdf() {
    const contentsale = document.getElementById('saletable').innerHTML;
    const contentqty = document.getElementById('qtytable').innerHTML;
    const printWindow = window.open('', '_blank');
    printWindow.document.open();
    printWindow.document.write(`
        <html>
            <head>
                <title>Hourly Movement Report</title>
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
                <div>
                    <h1>Hours/Sales</h1>
                    ${contentsale}
                </div>
                <div>
                    <h1>Hours/Qty</h1>
                    ${contentqty}
                </div>
            </body>
        </html>
    `);
    console.log("print window",printWindow.document)
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
    printWindow.close();
  }
}
HourlyReport.template = "HourlyReport";
actionRegistry.add("pos_hour_r", HourlyReport);
