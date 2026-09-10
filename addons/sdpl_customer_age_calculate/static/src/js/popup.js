/** @odoo-module */

import { Component } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";


export class AgeConfirmPopup extends Dialog {
    static template = "sdpl_customer_age_calculate.AgeTempPopup";
    static components = { Dialog };

    static props = {
        inputString: { type: String, optional: true },
        errorMessage: { type: String, optional: true },
        title: { type: String, optional: true },
        onConfirm: { type: Function, optional: true },
        close: Function,

    };

    setup() {
        super.setup();
        this.inputString = this.props.inputString || "";  // Default to an empty string if no prop is passed
        this.errorMessage = this.props.errorMessage || "";  // Default to an empty string if no prop is passed
        this.title = this.props.title || _t('Check Age');  // Default title if not passed
        this.orm = useService("orm");

    }

    // Close dialog when cancel button is clicked
    clickCancel() {
        if (this.props.close) {
            this.props.close(); // Call the close function passed from the Dialog service
        }
    }
    // Handle the check age logic
    checkAge() {
        var inputString = document.querySelector("#InputTextID").value;
        //    console.log("nrwe",124224,this)
        //const validAge= false;
        if (inputString == '') {
            alert("Please enter Driving Licence.");

//            document.querySelector("#error1").text("Please enter Driving Licence.");
//            document.querySelector('#error1').show();
//            setTimeout(function () { $('#error1').hide() }, 2000);
            return;
        }

        var surnameRegex = /DCS(.*?)DDEN/;
        var nameRegex = /DAC(.*?)DDFN/;
        var dobRegex = /DBB(.*?)DBA/;
        var dl_expire_Regex = /DBA(.*?)DBC/;
        var street_Regex = /DAG(.*?)DAI/;
        var street1_Regex = /DAI(.*?)DAJ/;
        var state_Regex = /DAJ(.*?)DAK/;
        var country_Regex = /DCG(.*?)DCK/;

        var surnameMatch = inputString.match(surnameRegex);
        var nameMatch = inputString.match(nameRegex);
        var dobMatch = inputString.match(dobRegex);
        var dl_expire_Match = inputString.match(dl_expire_Regex);
        var streetMatch = inputString.match(street_Regex);
        var street1Match = inputString.match(street1_Regex);
        var stateMatch = inputString.match(state_Regex);
        var countryMatch = inputString.match(country_Regex);

        var extractedSurname = surnameMatch[1];
        var extractedName = nameMatch[1];
        var extractedDob = dobMatch[1];
        var extractedDlExpired = dl_expire_Match[1];
        var extractedStreet = streetMatch[1];
        var extractedStreet1 = street1Match[1];
        var extractedState = stateMatch[1];
        var extractedContryMatch = countryMatch[1];

        var today = new Date();
//        console.log("extractedDob", extractedDob)

        // Extract month, date, and year
        var month = extractedDob.substr(0, 2);
        var date = extractedDob.substr(2, 2);
        var year = extractedDob.substr(4, 4);

        // Create a Date object
        var parsedDate = new Date(year, month - 1, date); // Month is zero-based in JavaScript
        var today = new Date();

        // Calculate the age in years
        var ageInMilliseconds = today - parsedDate;
        var ageInSeconds = ageInMilliseconds / 1000;
        var ageInMinutes = ageInSeconds / 60;
        var ageInHours = ageInMinutes / 60;
        var ageInDays = ageInHours / 24;

        // Calculate years, months, and remaining days
        var years = Math.floor(ageInDays / 365);
        var months = Math.floor((ageInDays % 365) / 30); // Assuming 30 days in a month
        var remainingDays = Math.floor(ageInDays % 30);
//        console.log(extractedDob, years, ageInDays, parsedDate)

        var statementErrorElement = document.querySelector('#statement_error');
        var messageElement = document.querySelector('.message');

        if (statementErrorElement && messageElement) {
            if (years >= 18) {
                statementErrorElement.style.display = "block";
                messageElement.textContent = "The Customer is valid.";
                messageElement.style.display = "block";
                setTimeout(function () { messageElement.style.display = "none"; }, 2000);
                this.props.onConfirm(true);
                //            this.close();
                //            return years
            } else {
                statementErrorElement.style.display = "block";
                messageElement.textContent = "The Customer Age Is Not Valid.";
                messageElement.style.display = "block";
                setTimeout(function () { messageElement.style.display = "none"; }, 2000);
                this.props.onConfirm(false);
                //        this.close();
            }

        } else {
            console.error('Error: Missing elements for message display');
        }

    }

    // Function to create a customer
    async createCustomer(data) {
        var inputString = document.querySelector("#InputTextID").value;

//        console.log("this", data, inputString)
        if (inputString == '') {
//        console.log('234r23')
            alert("Please enter Driving Licence.");
//            document.querySelector('#error1').show();
//            setTimeout(function () { $('#error1').hide() }, 2000);
            return;
        }

        var surnameRegex = /DCS(.*?)DDEN/;
        var nameRegex = /DAC(.*?)DDFN/;
        var dobRegex = /DBB(.*?)DBA/;
        var dl_expire_Regex = /DBA(.*?)DBC/;
        var street_Regex = /DAG(.*?)DAI/;
        var street1_Regex = /DAI(.*?)DAJ/;
        var state_Regex = /DAJ(.*?)DAK/;
        var country_Regex = /DCG(.*?)DCK/;

        var surnameMatch = inputString.match(surnameRegex);
        var nameMatch = inputString.match(nameRegex);
        var dobMatch = inputString.match(dobRegex);
        var dl_expire_Match = inputString.match(dl_expire_Regex);
        var streetMatch = inputString.match(street_Regex);
        var street1Match = inputString.match(street1_Regex);
        var stateMatch = inputString.match(state_Regex);
        var countryMatch = inputString.match(country_Regex);

        var extractedSurname = surnameMatch[1];
        var extractedName = nameMatch[1];
        var extractedDob = dobMatch[1];
        var extractedDlExpired = dl_expire_Match[1];
        var extractedStreet = streetMatch[1];
        var extractedStreet1 = street1Match[1];
        var extractedState = stateMatch[1];
        var extractedContryMatch = countryMatch[1];

        var today = new Date();
//        console.log("extractedDob", extractedDob)

        // Extract month, date, and year
        var month = extractedDob.substr(0, 2);
        var date = extractedDob.substr(2, 2);
        var year = extractedDob.substr(4, 4);

        // Create a Date object
        var parsedDate = new Date(year, month - 1, date); // Month is zero-based in JavaScript
        var today = new Date();

        // Calculate the age in years
        var ageInMilliseconds = today - parsedDate;
        var ageInSeconds = ageInMilliseconds / 1000;
        var ageInMinutes = ageInSeconds / 60;
        var ageInHours = ageInMinutes / 60;
        var ageInDays = ageInHours / 24;

        // Calculate years, months, and remaining days
        var years = Math.floor(ageInDays / 365);
        var months = Math.floor((ageInDays % 365) / 30); // Assuming 30 days in a month
        var remainingDays = Math.floor(ageInDays % 30);
//        console.log(extractedDob, years, ageInDays, parsedDate)

        var statementErrorElement = document.querySelector('#statement_error');
        var messageElement = document.querySelector('.message');

        if (statementErrorElement && messageElement) {
            if (years >= 18) {
//                console.log("extractedSurname", extractedSurname)
                var output_name = await this.orm.call("res.partner", "create_customer", [
                    0,
                    extractedSurname,
                    extractedName,
                    extractedDlExpired,
                    extractedStreet,
                    extractedStreet1,
                    extractedDob,
                    data.dl,
                    extractedState,
                    extractedContryMatch
                ])
                messageElement.textContent = "The Customer Name Is" + output_name;
                messageElement.style.display = "block";
                setTimeout(function () { messageElement.style.display = "none"; }, 2000);
                this.props.onConfirm(true);

            } else {
                statementErrorElement.style.display = "block";
                messageElement.textContent = "The Customer Age Is Not Valid.";
                messageElement.style.display = "block";
                setTimeout(function () { messageElement.style.display = "none"; }, 2000);
                this.props.onConfirm(false);

            }
        } else {
            console.error('Error: Missing elements for message display');
        }
    }
}
