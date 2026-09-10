/** @odoo-module */
import { registry } from "@web/core/registry";
import { BlockUI } from "@web/core/ui/block_ui";
import { download } from "@web/core/network/download";
import { Component, onWillStart, useRef, onMounted } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { renderToFragment } from "@web/core/utils/render";
import { loadJS, loadCSS } from '@web/core/assets'
const actionRegistry = registry.category("actions");

/* Define a new component named 'PosReport' */
export class PosReport extends Component {
    setup() {
        this.orm = useService("orm");
        this.state = owl.useState({
            records: [],
            date1: "",
            date2: "",
            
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

    

    print_pdf() {
        const content = document.getElementById('maintable').innerHTML;
        const printWindow = window.open('', '_blank');
        printWindow.document.open();
        printWindow.document.write(`
            <html>
                <head>
                    <title>Journal Report</title>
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
                    <h1>Journal Report</h1>
                    ${content}
                </body>
            </html>
        `);
        printWindow.document.close();
        printWindow.focus();
        printWindow.print();
        printWindow.close();
    }


    async apply_filter() {
        const dateFromValue = document.getElementById("date_from").value;
        const dateToValue = document.getElementById("date_to").value;
        try {
            const result = await this.orm.call("pos.report", "compute_daily_sales", [
                {
                    date_1: dateFromValue,
                    date_2: dateToValue,
                },
            ]);

            console.log("Query result:", result);
           // [({'en_US': 'Apple Pie'}, 55.2, 7.2, 48.0, 0.0, 37.6, 0.0, 0.0)]

           this.state.records = result.map((row, index) => ({
                id: index + 1, // Add an incremental id starting from 1
                pos: row[0],
                cashier: row[1],
                session: row[2],
                order: row[3],
                date: row[4],
                product_name: row[5],
                size: row[6],
                amount_before_tax: parseFloat(row[8] ?? 0).toFixed(2),
                amount_tax:  parseFloat(row[9] ?? 0).toFixed(2),
                amount_total: parseFloat(row[10] ?? 0).toFixed(2),
                qty: row[11],
                cash: row[12],
                credit: row[13],
                card: row[14]
            }));
            var myTable = document.querySelector("#dt-report");
            setTimeout(() => {
                if(!this.isDataTableInitialized(myTable)) {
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
                            let nb_cols = 10;
                            var j = 9;
                            while(j < nb_cols){
                                var pageTotal = api
                            .column( j, { page: 'all'} )
                            .data()
                            .reduce( function (a, b) {
                                if(j == 10) {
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
                }
                myTable.style.display = "inline-table";
            },500)
        } catch (error) {
            console.error("Error fetching report data:", error);
        }
    }

    isDataTableInitialized(selector) {
        return $.fn.dataTable.isDataTable(selector);
    }

    formatCurrency(value) {
        return value.toLocaleString("en-US", {
            style: "currency",
            currency: "USD",
        });
    }

    calculatePercentageChange(value1, value2) {
        if (!value1 || value1 === 0) return "0%";
        const change = ((value2 - value1) / value1) * 100;
        return `${change.toFixed(2)}%`;
    }
}

PosReport.template = "PosReport";
actionRegistry.add('pos_r', PosReport);
