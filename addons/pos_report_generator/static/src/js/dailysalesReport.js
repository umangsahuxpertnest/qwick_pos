/** @odoo-module */
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { loadJS, loadCSS } from '@web/core/assets'
import { Component, onWillStart, useRef, onMounted } from "@odoo/owl";
const actionRegistry = registry.category("actions");

export class DailySales extends owl.Component {
    setup() {
        this.orm = useService("orm");
        this.state = owl.useState({
            report_lines: [],
            categories: [],
            subcategories: [],
            subsubcategories: [],
            vendors: [],
            date1: "",
            date2: "",
            selectedCategories: [],
            selectedSubCategories: [],
            selectedSubSubCategories: [], // Added this state property
            selectedVendors: [],
            groupBy: "terminal",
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
        this.loadFilters();
    }

    async loadFilters() {
        try {
            console.log("Loading filters...");
            // Load categories (parent categories)
            this.state.categories = await this.orm.searchRead(
                "pos.category",
                [["parent_id", "=", false]],
                ["id", "name"]
            );

            // Load subcategories (with parent categories)
            this.state.subcategories = await this.orm.searchRead(
                "pos.category",
                [["parent_id", "!=", false]],
                ["id", "name", "parent_id"]
            );

            // Load subsubcategories initially empty
            this.state.subsubcategories = [];

            // Load vendors
            this.state.vendors = await this.orm.searchRead(
                "res.partner",
                [],
                ["id", "complete_name"]
            );
        } catch (error) {
            console.error("Error loading filters:", error);
        }
    }

    // Event handler for category selection
    async updateCategories(event) {
        const selectedOptions = Array.from(event.target.selectedOptions);
        this.state.selectedCategories = selectedOptions.map((option) =>
            parseInt(option.value)
        );
        
        // Update subcategories based on selected categories
        if (this.state.selectedCategories.length > 0) {
            this.state.subcategories = await this.orm.searchRead(
                "pos.category",
                [["parent_id", "in", this.state.selectedCategories]],
                ["id", "name", "parent_id"]
            );
        } else {
            this.state.subcategories = [];
        }
        
        // Clear selected subcategories and subsubcategories when parent category changes
        this.state.selectedSubCategories = [];
        this.state.selectedSubSubCategories = [];
        this.state.subsubcategories = [];
    }

    async updateSubCategories(event) {
        const selectedOptions = Array.from(event.target.selectedOptions);
        this.state.selectedSubCategories = selectedOptions.map((option) =>
            parseInt(option.value)
        );
        
        // Update subsubcategories based on selected subcategories
        if (this.state.selectedSubCategories.length > 0) {
            this.state.subsubcategories = await this.orm.searchRead(
                "pos.category",
                [["parent_id", "in", this.state.selectedSubCategories]],
                ["id", "name", "parent_id"]
            );
        } else {
            this.state.subsubcategories = [];
        }
        
        // Clear selected subsubcategories when subcategory changes
        this.state.selectedSubSubCategories = [];
    }

    // Add handler for subsubcategory selection
    updateSubSubCategories(event) {
        const selectedOptions = Array.from(event.target.selectedOptions);
        this.state.selectedSubSubCategories = selectedOptions.map((option) =>
            parseInt(option.value)
        );
    }

    print_pdf() {
        const content = document.getElementById('maintable').innerHTML;
        const printWindow = window.open('', '_blank');
        printWindow.document.open();
        printWindow.document.write(`
            <html>
                <head>
                    <title>Daily Sales Report</title>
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
                    <h1>Daily Sales Report</h1>
                    ${content}
                </body>
            </html>
        `);
        printWindow.document.close();
        printWindow.focus();
        printWindow.print();
        printWindow.close();
    }


    updateVendors(event) {
        const selectedOptions = Array.from(event.target.selectedOptions);
        this.state.selectedVendors = selectedOptions.map((option) =>
            parseInt(option.value)
        );
        console.log("Selected vendors:", this.state.selectedVendors);
    }

    updateGroupBy(event) {
        this.state.groupBy = event.target.value;
        console.log("Group By", this.state.groupBy)
    }

    updateDate(event) {
        const { name, value } = event.target;
        if (name === "datefrom") {
            this.state.date1 = value;
        } else if (name === "dateto") {
            this.state.date2 = value;
        }
    }

    async filterData() {
        try {
            // Combine all selected category IDs
            const allSelectedCategories = [
                ...this.state.selectedCategories,
                ...this.state.selectedSubCategories,
                ...(this.state.selectedSubSubCategories || []) // Use empty array if undefined
            ];

            const result = await this.orm.call("pos.daily.sales.report", "compute_daily_sales", [
                {
                    date_1: this.state.date1,
                    date_2: this.state.date2,
                    product_category_ids: allSelectedCategories,
                    vendor_ids: this.state.selectedVendors,
                    group_by: this.state.groupBy, 
                    selectedSubCategories: this.state.selectedSubCategories
                },
            ]);

            console.log("Query result:", result);
           // [({'en_US': 'Apple Pie'}, 55.2, 7.2, 48.0, 0.0, 37.6, 0.0, 0.0)]

            this.state.report_lines = result.map((row, index) => ({
                id:index+1,
                product_id: row[8],
                grouping_field: row[0],
                amount_total: this.formatCurrency(row[1] || 0),
                amount_tax: this.formatCurrency(row[2] || 0),
                amount_before_tax: this.formatCurrency(row[3] || 0),
                amount_refund: this.formatCurrency(row[4] || 0),
                Cash: this.formatCurrency(row[5] || 0),
                Credit: this.formatCurrency(row[6] || 0),
                Card: this.formatCurrency(row[7] || 0),
            }));

            console.log("Query result parse:", this.state.report_lines);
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
                            let nb_cols = api.columns().nodes().length;
                            var j = 1;
                            while(j < nb_cols){
                                var pageTotal = api
                            .column( j, { page: 'all'} )
                            .data()
                            .reduce( function (a, b) {
                                // console.log("AB ",a,b)
                                return formatCurrency(Number(parseCurrency(a)) + Number(parseCurrency(b)));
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

                        // Append link to the placeholder div
                        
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

DailySales.template = "DailySales";
actionRegistry.add("pos_daily_r", DailySales);