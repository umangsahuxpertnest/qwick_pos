/** @odoo-module */
import { registry } from "@web/core/registry";
import { Component, onWillStart, useRef, onMounted } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { loadJS, loadCSS } from '@web/core/assets'
const actionRegistry = registry.category("actions");
import { renderToFragment } from "@web/core/utils/render";




export class MonthlyReport extends Component {
    setup() {
        super.setup(...arguments);
        this.orm = useService("orm");
        this.root = useRef('root-MonthlyReport')
        this.table = useRef('table-view')
        this.report = useRef('report-type')
        this.wizard_id = this.props.action.context.wizard | null;
        // onMounted(() => {
        //     this.start_function()
        // })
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
    // Start Function
    start_function() {
        var self = this;
        self.initial_render = true;
        this.orm.call('pos.report', 'create', [{}]).then((res) => {
            self.wizard_id = res;
            self.load_data(self.initial_render);
            self.apply_filter();
        })
    }
    load_data(initial_render = true) {
        var self = this;
        const tableContainer = this.root.el.querySelector('.table_view_pr');
        const tableheadContainer = this.root.el.querySelector('.table_pos_head');

        // Clear previous dynamic table headers (th with class 'mon_fld_dynamic')
        const dynamicHeaders = tableheadContainer.querySelectorAll('.mon_fld_dynamic');
        tableContainer.innerHTML = ''
        dynamicHeaders.forEach(header => {
            header.remove();  // Remove the header element
        });

        // Fetch weeks and other data from ORM
        const dateFromValue = this.root.el.querySelector('.date_from')?.value;
        const dateToValue = this.root.el.querySelector('.date_to')?.value;
        const selectedViewType = this.root.el.querySelector('#view-type').value;
        let weeks = [];
        let months = [];
        if (dateFromValue && dateToValue) {
            const dateFrom = new Date(dateFromValue);
            const dateTo = new Date(dateToValue);
            console.log("selected from: ", selectedViewType)
            if (selectedViewType === 'week') {

                console.log("in the weeks")

                let weekStart = new Date(dateFrom);
                const dayOfWeek = weekStart.getDay();

                const diffToSunday = -dayOfWeek;

                // Adjust the input date to find the Sunday
                const sundayDate = new Date(weekStart);
                sundayDate.setDate(weekStart.getDate() + diffToSunday + 7);
                weekStart = sundayDate;
                console.log("week start: ", weekStart)
                console.log("date to: ", dateTo)
                while (weekStart <= dateTo) {
                    weeks.push(`${weekStart.getDate().toString().padStart(2, '0')}/${(weekStart.getMonth() + 1).toString().padStart(2, '0')}/${weekStart.getFullYear()}`);
                    weekStart.setDate(weekStart.getDate() + 7); // Increment by 7 days
                }
                console.log("weeks: ", weeks)
                weeks = weeks.slice(0, 12);
            }
            else if (selectedViewType === 'month') {
                const monthStart = new Date(dateFrom.getFullYear(), dateFrom.getMonth(), 1);
                while (monthStart <= dateTo) {
                    months.push(`${monthStart.getMonth() + 1}/${monthStart.getFullYear()}`);
                    monthStart.setMonth(monthStart.getMonth() + 1); // Increment by 1 month
                }
            }
            months = months.slice(0, 12);

            const tableheadContainer = this.root.el.querySelector('.table_pos_head');
            const dataForDisplay = selectedViewType === 'week' ? weeks : months;
            console.log('\n\n>>>>>dataForDisplay', dataForDisplay)
            dataForDisplay.forEach((period) => {
                const th = document.createElement('th');
                th.classList.add('mon_fld_dynamic');
                th.innerText = period;
                th.setAttribute('id', period);
                tableheadContainer.appendChild(th);
            });

            const total_th = document.createElement('th')
            total_th.classList.add('mon_fld_dynamic');
            total_th.innerText = 'Total';
            tableheadContainer.appendChild(total_th);
        }
        else {
            console.error("Both date_from and date_to must be selected.");
        }

        // Fetch products and populate the table
        this.orm.call('product.template', 'get_all_data', []).then((data) => {
            if (data) {
                data.forEach(product => {
                    const row = document.createElement('tr');
                    row.classList.add('product_row');
                    row.innerHTML = `
                        <td>${product.vendor || ''}</td>
                        <td><a href="/odoo/products/${product.product_id}"  target="_blank"> ${product.item || ''}</td>
                        <td>${product.on_hand || ''}</td>
                        <td>$${product.sales || 0}</td>
                        <td>$${product.price || 0.0}</td>
                    `;
                    const packagingQty = product.packaging_details.length > 0 ? product.packaging_details[0].packaging_qty : 0;
                    const dataForDisplay = selectedViewType === 'week' ? weeks : months;
                    // Add empty cells for the weeks
                    let totalQuotient = 0;
                    let totalRemainder = 0;
                    dataForDisplay.forEach((period) => {
                        const periodCell = document.createElement('td');
                        const orderQty = selectedViewType === 'week' ? product.weekly_orders[period] || 0 : product.monthly_orders[period] || 0;
                        console.log("order Quantity:--- ", orderQty);
                        
                        if (packagingQty > 0) {
                            const quotient = Math.floor(orderQty / packagingQty);
                            const remainder = orderQty % packagingQty;
                            periodCell.innerText = `${quotient}+${remainder}`;
                            totalQuotient += quotient;
                            totalRemainder += remainder;
                        } else {
                            periodCell.innerText = `0+${orderQty}`; // No packaging quantity, just show the order quantity
                            totalRemainder += orderQty;
                        }
                        row.appendChild(periodCell);
                    });

                    // Add the "Total" cell
                    const totalCell = document.createElement('td');
                    totalCell.innerText = `${totalQuotient}+${totalRemainder}`;
                    row.appendChild(totalCell);

                    tableContainer.appendChild(row);

                    var myTable = document.querySelector("#dt-report");
                    setTimeout(() => {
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

                                    var j = 3;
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

                });
            }
        }).catch((error) => {
            console.error("Error loading product data:", error);
        });

    }
    print_pdf() {
        const content = this.root.el.querySelector('.table_main_view').innerHTML;
        const printWindow = window.open('', '_blank');
        printWindow.document.open();
        printWindow.document.write(`
            <html>
                <head>
                    <title>Monthly and Weekly Report</title>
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
                    <h1>Monthly and Weekly Report</h1>
                    ${content}
                </body>
            </html>
        `);
        printWindow.document.close();
        printWindow.focus();
        printWindow.print();
        printWindow.close();
    }

    
    isDataTableInitialized(selector) {
        return $.fn.dataTable.isDataTable(selector);
    }

    apply_filter() {
        var self = this;
        const filter_data_selected = {};
        const selectedViewType = this.root.el.querySelector('#view-type').value;
        // Get the value of the date_from input element
        const dateFromValue = this.root.el.querySelector('.date_from').value;
        const dateToValue = this.root.el.querySelector('.date_to').value;

        if (selectedViewType === "week"){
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
    
        if (dayDifference > 84) {
            alert('Error: The difference between the start and end dates must be below or equal to 12 weeks.');
            return;
        }

    }
        if (dateFromValue && dateToValue) {
            const dateFrom = new Date(dateFromValue);
            const dateTo = new Date(dateToValue);
            const filterData = {
                viewType: selectedViewType, // Send the selected view type (week/month)
                dateFrom: dateFromValue,
                dateTo: dateToValue,
            };


            // Optionally send these filters to the backend if needed
            this.orm.call('product.template', 'apply_filter', [filterData]).then((res) => {
                console.log('Filter applied:', res);
                this.load_data(); // Reload data with the applied filters
            });
        } else {
            console.error("Both date_from and date_to must be selected.");
        }
    }
}
MonthlyReport.template = "MonthlyReport";
actionRegistry.add('pos_month_r', MonthlyReport);