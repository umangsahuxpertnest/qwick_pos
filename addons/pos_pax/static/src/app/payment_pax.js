import { _t } from "@web/core/l10n/translation";
import { PaymentInterface } from "@point_of_sale/app/payment/payment_interface";
import { register_payment_method } from "@point_of_sale/app/store/pos_store";
import { loadJS } from "@web/core/assets";
var { ensureJQuery } = require("@web/core/ensure_jquery");
import { AlertDialog } from "@web/core/confirmation_dialog/confirmation_dialog";

ensureJQuery().then(() => {
    loadJS('/pos_pax/static/src/lib/jquery.base64.js')
})

export class PaxPayment extends PaymentInterface {
    setup() {
        super.setup(...arguments);
        const payment_method = this.payment_method_id
        console.log("PROTOCOL ",payment_method.module_pos_pax_protocol)
        this.mDestinationIP = `http://localhost:8080/pax`;
        if(payment_method.module_pos_pax_protocol == "https") {
            this.mDestinationIP = `https://${payment_method.module_pos_pax_ip}:${payment_method.module_pos_pax_port}`;
        }
        this.deviceEndPoint = `${payment_method.module_pos_pax_ip}:${payment_method.module_pos_pax_port}`;
        this.mStx = { hex: 0x02, code: "02" };
        this.mFS = { hex: 0x1c, code: "1c" };
        this.mEtx = { hex: 0x03, code: "03" };
        this.mUS = { hex: 0x1F, code: "1F" };
        this.customData = '';
        this.version = "1.28";
        this.timeout = {
            "Initialize": 60 * 1000,
            "GetSignature": 60 * 1000,
            "DoSignature": 60 * 1000,
            "DoCredit": 60 * 1000
        };





        const initialInfo = {
            command: "A00",
            version: this.version
        }

        // onWillStart(this.onWillStart)
        this.initialize(initialInfo)
    }
    // async onWillStart() {
    //     await ensureJQuery().then(() => {
    //         loadJS('/pos_pax/static/src/lib')
    //     })
    // }

    convertToMachineAmount(input) {
        if (typeof input === 'string') {
            input = input.trim();
        }

        const num = parseFloat(input);
        if (isNaN(num)) {
            throw new Error("Invalid input: not a number");
        }

        return Math.round(num * 100);
    }

     convert_positive(a) {
        // Check the number is negative
        if (a < 0) {
            // Multiply number with -1
            // to make it positive
            a = a * -1;
        }
        // Return the positive number
        return a;
    }

    async send_payment_request(uuid) {
        await super.send_payment_request(...arguments);
        // Implement the logic for sending a payment request to the PAX terminal
        const payment_line = this.pos.get_order().get_paymentline_by_uuid(uuid);
        const order = this.pos.get_order();
        const amount = payment_line.get_amount();
        const transaction_id = order.uid || "00000001"; // Fallback to "00000001" if not available
        // console.log("send_payment_request:payment_line TYPE: ",amount > 0 ? "credit" : "refund", payment_line, order, amount, transaction_id);


        //  if (!Number.isInteger(amount) || amount <= 0) {
        //    this._show_error(_t('The payment amount must be a positive integer.'), 'Invalid Amount');
        //   payment_line.set_payment_status('retry');
        //  return Promise.resolve();
        // }


        let type = "01";

        let finalAmount = this.convertToMachineAmount(amount)
        if (amount < 0) {  
            type = "02";  // Refund
            finalAmount = this.convertToMachineAmount(this.convert_positive(amount))
        }

        // "TransactionAmount": +amount.toString().replace('.', ''),

        let creditInfo = {
            command: "T00",
            version: this.version,
            transactionType: type, // "01" for Sale, "02" for Refund
            "amountInformation": {
                "TransactionAmount": finalAmount,
                "TipAmount": "",
                "CashBackAmount": "",
                "MerchantFee": "",
                "TaxAmount": "",
                "FuelAmount": ""
            },
            "accountInformation": {
                "Account": "",
                "EXPD": "",
                "CVVCode": "",
                "EBTtype": "",
                "VoucherNumber": "",
                "Force": "",
                "FirstName": "",
                "LastName": "",
                "CountryCode": "",
                "State_ProvinceCode": "",
                "CityName": "",
                "EmailAddress": ""
            },
            "traceInformation": {
                "ReferenceNumber": transaction_id,
                "InvoiceNumber": "",
                "AuthCode": "",
                "TransactionNumber": "",
                "TimeStamp": "",
                "ECRTransID": ""
            },
            "avsInformation": {
                "ZipCode": "",
                "Address": "",
                "Address2": ""
            },
            "cashierInformation": {
                "ClerkID": "",
                "ShiftID": ""
            },
            "commercialInformation": {
                "PONumber": "",
                "CustomerCode": "",
                "TaxExempt": "",
                "TaxExemptID": "",
                "MerchantTaxID": "",
                "DestinationZipCode": "",
                "ProductDescription": ""
            },
            "motoEcommerce": {
                "MOTO_E_CommerceMode": "",
                "TransactionType": "",
                "SecureType": "",
                "OrderNumber": "",
                "Installments": "",
                "CurrentInstallment": ""
            },
            "additionalInformation": {
                "TABLE": "",
                "GUEST": "",
                "SIGN": "",
                "TICKET": "",
                "HREF": "",
                "TIPREQ": "",
                "SIGNUPLOAD": "",
                "REPORTSTATUS": "",
                "TOKENREQUEST": "",
                "TOKEN": "",
                "CARDTYPE": "",
                "CARDTYPEBITMAP": "",
                "PASSTHRUDATA": "",
                "RETURNREASON": "",
                "ORIGTRANSDATE": "",
                "ORIGPAN": "",
                "ORIGEXPIRYDATE": "",
                "ORIGTRANSTIME": "",
                "DISPROGPROMPTS": "",
                "GATEWAYID": "",
                "GETSIGN": "",
                "ENTRYMODEBITMAP": "",
                "RECEIPTPRINT": "",
                "CPMODE": "",
                "ODOMETER": "",
                "VEHICLENO": "",
                "JOBNO": "",
                "DRIVERID": "",
                "EMPLOYEENO": "",
                "LICENSENO": "",
                "JOBID": "",
                "DEPARTMENTNO": "",
                "CUSTOMERDATA": "",
                "USERID": "",
                "VEHICLEID": ""
            }
        };


        const isEbt = order?.isEBTPayment || false
        console.log("IS EBT ",isEbt)

        if(isEbt) {
            creditInfo.edcType = "EBT"
        }

        console.log("send_payment_request: ", amount, creditInfo);

        return this.doCredit(creditInfo).then(response => {
            console.log("Do Credit: ", creditInfo, response);
            // convert response to json object
            if (typeof (response) == 'string') {
                this._show_error(_t(`${response.toString()}`), 'Error');
                payment_line.set_payment_status('retry');
                return Promise.resolve();
            }
            var i = 0, j = -1;
            creditInfo.Status = response[++i];
            creditInfo.Command = response[++i];
            creditInfo.Version = response[++i];
            creditInfo.ResponseCode = response[++i];
            creditInfo.ResponseMessage = response[++i];

            creditInfo.HostInformation = (response[++i] != undefined) ? response[i] : '';
            if (creditInfo.HostInformation == '') {
                creditInfo.HostInformation = {};
                creditInfo.HostInformation.HostResponseCode = '';
                creditInfo.HostInformation.HostResponseMessage = '';
                creditInfo.HostInformation.AuthCode = '';
                creditInfo.HostInformation.HostReferenceNumber = '';
                creditInfo.HostInformation.TraceNumber = '';
                creditInfo.HostInformation.BatchNumber = '';
            } else {
                creditInfo.HostInformation.HostResponseCode = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.HostInformation.HostResponseMessage = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.HostInformation.AuthCode = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.HostInformation.HostReferenceNumber = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.HostInformation.TraceNumber = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.HostInformation.BatchNumber = (response[i][++j] != undefined) ? response[i][j] : '';
            }

            creditInfo.TransactionType = (response[++i] != undefined) ? response[i] : '';

            creditInfo.AmountInformation = (response[++i] != undefined) ? response[i] : '';
            if (creditInfo.AmountInformation == '') {
                creditInfo.AmountInformation = {};
                creditInfo.AmountInformation.ApproveAmount = '';
                creditInfo.AmountInformation.AmountDue = '';
                creditInfo.AmountInformation.TipAmount = '';
                creditInfo.AmountInformation.CashBackAmount = '';
                creditInfo.AmountInformation.MerchantFee_SurchargeFee = '';
                creditInfo.AmountInformation.TaxAmount = '';
                creditInfo.AmountInformation.Balance1 = '';
                creditInfo.AmountInformation.Balance2 = '';

            } else {
                j = -1;
                creditInfo.AmountInformation.ApproveAmount = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AmountInformation.AmountDue = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AmountInformation.TipAmount = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AmountInformation.CashBackAmount = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AmountInformation.MerchantFee_SurchargeFee = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AmountInformation.TaxAmount = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AmountInformation.Balance1 = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AmountInformation.Balance2 = (response[i][++j] != undefined) ? response[i][j] : '';
            }

            creditInfo.AccountInformation = (response[++i] != undefined) ? response[i] : '';
            if (creditInfo.AccountInformation == '') {
                creditInfo.AccountInformation = {};
                creditInfo.AccountInformation.Account = '';
                creditInfo.AccountInformation.EntryMode = '';
                creditInfo.AccountInformation.ExpireDate = '';
                creditInfo.AccountInformation.EBTtype = '';
                creditInfo.AccountInformation.VoucherNumber = '';
                creditInfo.AccountInformation.NewAccountNo = '';
                creditInfo.AccountInformation.CardType = '';
                creditInfo.AccountInformation.CardHolder = '';
                creditInfo.AccountInformation.CVDApprovalCode = '';
                creditInfo.AccountInformation.CVDMessage = '';
                creditInfo.AccountInformation.CardPresentIndicator = '';

            } else {
                j = -1;
                creditInfo.AccountInformation.Account = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AccountInformation.EntryMode = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AccountInformation.ExpireDate = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AccountInformation.EBTtype = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AccountInformation.VoucherNumber = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AccountInformation.NewAccountNo = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AccountInformation.CardType = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AccountInformation.CardHolder = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AccountInformation.CVDApprovalCode = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AccountInformation.CVDMessage = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AccountInformation.CardPresentIndicator = (response[i][++j] != undefined) ? response[i][j] : '';
            }

            creditInfo.TraceInformation = (response[++i] != undefined) ? response[i] : '';
            if (creditInfo.TraceInformation == '') {
                creditInfo.TraceInformation = {};
                creditInfo.TraceInformation.TransactionNumber = '';
                creditInfo.TraceInformation.ReferenceNumber = '';
                creditInfo.TraceInformation.TimeStamp = '';
            } else {
                j = -1;
                creditInfo.TraceInformation.TransactionNumber = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.TraceInformation.ReferenceNumber = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.TraceInformation.TimeStamp = (response[i][++j] != undefined) ? response[i][j] : '';
            }

            creditInfo.AVSinformation = (response[++i] != undefined) ? response[i] : '';
            if (creditInfo.AVSinformation == '') {
                creditInfo.AVSinformation = {};
                creditInfo.AVSinformation.AVSApprovalCode = '';
                creditInfo.AVSinformation.AVSMessage = '';
            } else {
                j = -1;
                creditInfo.AVSinformation.AVSApprovalCode = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.AVSinformation.AVSMessage = (response[i][++j] != undefined) ? response[i][j] : '';
            }

            creditInfo.CommercialInformation = (response[++i] != undefined) ? response[i] : '';
            if (creditInfo.CommercialInformation == '') {
                creditInfo.CommercialInformation = {};
                creditInfo.CommercialInformation.PONumber = '';
                creditInfo.CommercialInformation.CustomerCode = '';
                creditInfo.CommercialInformation.TaxExempt = '';
                creditInfo.CommercialInformation.TaxExemptID = '';
                creditInfo.CommercialInformation.MerchantTaxID = '';
                creditInfo.CommercialInformation.DestinationZipCode = '';
                creditInfo.CommercialInformation.ProductDescription = '';
            } else {
                j = -1;
                creditInfo.CommercialInformation.PONumber = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.CommercialInformation.CustomerCode = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.CommercialInformation.TaxExempt = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.CommercialInformation.TaxExemptID = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.CommercialInformation.MerchantTaxID = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.CommercialInformation.DestinationZipCode = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.CommercialInformation.ProductDescription = (response[i][++j] != undefined) ? response[i][j] : '';
            }
            console.log(creditInfo.CommercialInformation);

            creditInfo.motoEcommerce = (response[++i] != undefined) ? response[i] : '';
            if (creditInfo.motoEcommerce == '') {
                creditInfo.motoEcommerce = {};
                creditInfo.motoEcommerce.MOTO_ECommerceMode = '';
                creditInfo.motoEcommerce.TransactionType = '';
                creditInfo.motoEcommerce.SecureType = '';
                creditInfo.motoEcommerce.OrderNumber = '';
                creditInfo.motoEcommerce.Installments = '';
                creditInfo.motoEcommerce.CurrentInstallment = '';
            } else {
                j = -1;
                creditInfo.motoEcommerce.MOTO_ECommerceMode = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.motoEcommerce.TransactionType = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.motoEcommerce.SecureType = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.motoEcommerce.OrderNumber = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.motoEcommerce.Installments = (response[i][++j] != undefined) ? response[i][j] : '';
                creditInfo.motoEcommerce.CurrentInstallment = (response[i][++j] != undefined) ? response[i][j] : '';
            }

            creditInfo.AdditionalInformation = (response[++i] != undefined) ? response[i] : '';
            if (creditInfo.AdditionalInformation == '')
                creditInfo.AdditionalInformation = {};
            var additionalInfoArr = creditInfo.AdditionalInformation, keyValue = [];
            for (i = 0; i < additionalInfoArr.length; i++) {
                keyValue = additionalInfoArr[i].split("=");
                creditInfo.AdditionalInformation[keyValue[0]] = keyValue[1];
                keyValue = [];
            }
            console.log("dc: 314 ", creditInfo);

            // till here
            var status = creditInfo['ResponseMessage'];
            if (status == 'ABORTED') {
                this._show_error(_t('Transaction Aborted.'));
                payment_line.set_payment_status('retry');
                return Promise.resolve();
                // return { fail: 'Transaction Aborted' };
            } else if (status == 'DECLINE') {
                this._show_error(_t('Transaction Declined or not Allowed'));
                payment_line.set_payment_status('retry');
                return Promise.resolve();
                // return { fail: 'Transaction Declined or not Allowed' };
            } else if (status == 'COMM ERROR') {
                this._show_error(_t('Communication Error (e.g. could be your CC processor or internet)'));
                payment_line.set_payment_status('retry');
                return Promise.resolve();
                // return { fail: 'Communication Error (e.g. could be your CC processor or internet)' }
            } else if (status == 'DEBIT ONLY, TRY ANOTHER TENDER') {
                this._show_error(_t('Card does not support Debit. Use Credit or switch cards.'));
                payment_line.set_payment_status('retry');
                return Promise.resolve();
                // return { fail: 'Card does not support Debit. Use Credit or switch cards.' }
            } else if (status == 'RECEIVE ERROR') {
                this._show_error(_t('Error receiving response. Try again?'));
                payment_line.set_payment_status('retry');
                return Promise.resolve();
                // return { fail: 'Error receiving response. Try again?' }
            } else if (status == 'OK') {
                // this.name = creditInfo.accountInformation.Account;
                // payment_line.name = creditInfo.accountInformation.Account;
                // console.log("=> ", this, payment_line)
                payment_line.set_card_type = creditInfo.additionalInformation.EDCTYPE | "CREDIT";
                payment_line.set_transaction_id = creditInfo.TraceInformation.TransactionNumber | "001";
                payment_line.set_receipt_info(JSON.stringify(creditInfo));

                return Promise.resolve(true);
            } else {
                this._show_error(_t('Payment Failed.'));
                payment_line.set_payment_status('retry');
                return Promise.resolve();
            }

            // if (creditInfo && creditInfo['ResponseCode'] === '000000') {
            //     console.log("here")
            //     // payment_line.set_payment_status('success');
            //     payment_line.set_card_type = 'credit';
            //     payment_line.set_transaction_id = creditInfo.additionalInformation.CARDTYPE;
            //     payment_line.set_receipt_info = response[1];
            //     return Promise.resolve(true);
            // } else {
            //     this._show_error(_t('Payment Failed.'));
            //     payment_line.set_payment_status('retry');
            //     return Promise.resolve();
            // }
        }).catch(error => {
            this._show_error(_t(`${error.toString()}`), 'Error');
            payment_line.set_payment_status('retry');
            return Promise.resolve();
        });
    }

    send_payment_cancel(order, uuid) {
        super.send_payment_cancel(order, uuid);
        // Implement the logic for sending a payment cancel request to the PAX terminal
        const payment_line = order.get_paymentline_by_uuid(uuid);
        const transaction_id = payment_line.transaction_id;

        const cancelInfo = {
            command: "A20",
            version: this.version,
            transactionId: transaction_id,
            additionalInformation: {}
        };
        console.log("send_payment_cancel: ", payment_line, cancelInfo);

        return this.doSignature(cancelInfo).then(response => {
            if (response && response[0] === '00') {
                return true;
            } else {
                this._show_error(_t('Payment cancel failed.'));
                return Promise.resolve();
            }
        }).catch(error => {
            this._show_error(_t(`${error.toString()}`));
            return Promise.resolve();
        });
    }
    send_payment_reversal(uuid) {
        super.send_payment_reversal(...arguments);
        // Implement the logic for sending a payment reversal request to the PAX terminal
        const payment_line = this.pos.get_order().get_paymentline_by_uuid(uuid);
        const transaction_id = payment_line.transaction_id;

        const reversalInfo = {
            command: "T02",
            version: this.version,
            transactionId: transaction_id,
            transactionType: (line.get_amount() > 0) ? '17' : '18',  // V/SALE, V/RETURN
            amountInformation: {
                TransactionAmount: (purchase_amount * 100) | 0,  // cast to integer
            },
            cashierInformation: {
                ClerkID: this.env.pos.user.name,
            },
            traceInformation: {
                ReferenceNumber: self.env.pos.get_order().uid,
            },
        };

        console.log("send_payment_reversal: ", payment_line, reversalInfo);
        return this.doSignature(reversalInfo).then(response => {
            if (response && response[0] === '00') {
                payment_line.set_payment_status('reversed');
                return true;
            } else {
                throw new Error('Payment reversal failed');
            }
        }).catch(error => {
            throw error;
        });
    }
    close() {
        // Implement the logic for handling the closure of the payment screen
        console.log('Payment screen closed');
    }
    async send_request(url, commandType) {
        return new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();

            xhr.open("GET", url, true);

            // CORS headers (note: these must be set by the server, not the client)
            xhr.setRequestHeader("Access-Control-Allow-Origin", "*");
            xhr.setRequestHeader("Access-Control-Allow-Methods", "GET, POST, OPTIONS");
            xhr.setRequestHeader("Access-Control-Allow-Headers", "Content-Type");

            // Handle any network error or CORS-related issues
            xhr.onerror = function () {
                console.error("Network Error or CORS Issue");
                reject("Network Error or CORS Issue");  // Reject with the error
            };

            xhr.onreadystatechange = function () {
                if (xhr.readyState === 4) {  // Request is complete
                    if (xhr.status === 200) {  // Successful response
                        const response = xhr.responseText;
                        console.log("Raw response: " + response);

                        try {
                            const checkParams = this.StringToHex(response).split(" ").pop();
                            const RedundancyCheck = this.StringToHex(response).split(" ").pop().substring(1);
                            const check = this.getLRC(checkParams);

                            if (check === RedundancyCheck) {
                                const packetInfo = [];
                                const len = this.StringToHex(response).indexOf("03");
                                const hex = this.StringToHex(response).slice(0, len).split(/02|1c/);

                                console.log(hex);
                                if (commandType === "DoCredit") {
                                    let subHex = [], subPacketInfo = [];
                                    for (let i = 0; i < hex.length; i++) {
                                        if (hex[i] !== "") {
                                            if (hex[i].indexOf("1f") > 0) {
                                                subHex = hex[i].split("1f");
                                                console.log(subHex);
                                                subPacketInfo = [];
                                                for (let j = 0; j < subHex.length; j++) {
                                                    if (subHex[j] !== '') {
                                                        subPacketInfo.push(this.HexToString(subHex[j]));
                                                    }
                                                }
                                                console.log(subPacketInfo);
                                                packetInfo.push(subPacketInfo);
                                            } else {
                                                packetInfo[i] = this.HexToString(hex[i]);
                                            }
                                        }
                                    }
                                } else {
                                    for (let i = 0; i < hex.length; i++) {
                                        if (hex[i] !== "") {
                                            packetInfo[i] = this.HexToString(hex[i]);
                                        }
                                    }
                                }

                                console.log("Separate package info: ");
                                console.log(packetInfo);
                                resolve(packetInfo);  // Resolve with the processed data
                            } else {
                                console.error("Redundancy check failed.");
                                reject("Redundancy check failed.");  // Reject with the error
                            }
                        } catch (e) {
                            console.error("Error parsing response or processing data: " + e.message);
                            reject("Error parsing response or processing data: " + e.message);  // Reject with the error
                        }
                    } else {
                        console.error("Request failed with status: " + xhr.status);  // Log failure status
                        reject("Request failed with status: " + xhr.status);  // Reject with the status
                    }
                }
            }.bind(this);

            // Send the request
            xhr.send(null);
        });
    }


    hexToBase64(str) {
        return $.base64.btoa(String.fromCharCode.apply(null,
            str.replace(/\r|\n/g, "").replace(/([\da-fA-F]{2}) ?/g, "0x$1 ").replace(/ +$/, "").split(" "))
        );
    }
    base64ToHex(str) {
        let hex = [];
        for (let i = 0, bin = $.base64.atob(str); i < bin.length; ++i) {
            let tmp = bin.charCodeAt(i).toString(16);
            if (tmp.length === 1) tmp = "0" + tmp;
            hex[hex.length] = tmp;
        }
        return hex.join(" ");
    }
    StringToHex(response) {
        let responseHex = "";
        for (let i = 0; i < response.length; i++) {
            if (responseHex === "")
                responseHex = response.charCodeAt(i).toString(16).length < 2 ? '0' + response.charCodeAt(i).toString(16) : response.charCodeAt(i).toString(16);
            else
                responseHex += response.charCodeAt(i).toString(16).length < 2 ? " " + '0' + response.charCodeAt(i).toString(16) : " " + response.charCodeAt(i).toString(16);
        }
        return responseHex;
    }
    HexToString(response) {
        let responseHex = "";
        const arr = response.split(" ");
        for (let i = 0; i < arr.length; i++) {
            if (arr[i] === "")
                continue;
            responseHex += String.fromCharCode(parseInt(arr[i], 16));
        }
        return responseHex;
    }

    getLRC(params) {
        let lrc = 0;
        for (let i = 1; i < params.length; i++) {
            const type_of = typeof (params[i]);
            if (type_of === "string") {
                const element = params[i].split("");
                for (let ii = 0; ii < element.length; ii++) {
                    lrc ^= element[ii].charCodeAt(0);
                }
            } else {
                lrc ^= params[i];
            }
        }
        return (lrc > 0) ? String.fromCharCode(lrc) : 0;
    }

    PushParams(params, type, objectInfo) {
        let empty = 0;
        let arr = [];
        arr = arr.concat(params);
        for (const name in objectInfo) {
            if (objectInfo[name] === '' && type !== "additionalInformation") {
                arr.push(this.mUS.hex);
                continue;
            }

            if (type === "additionalInformation") {
                if (objectInfo[name] === '') {
                    continue;
                }
                empty++;
                arr.push(name + "=" + objectInfo[name].toString());
            } else {
                empty++;
                arr.push(objectInfo[name].toString());
            }
            arr.push(this.mUS.hex);
        }
        arr.pop();
        if (empty === 0 && type !== "additionalInformation") {
            arr = params;
        }
        if (empty === 0 && type === "additionalInformation") {
            arr.push(this.mFS.hex);
        }
        return arr;
    }

    AddBase64(elements, type, objectInfo) {
        let empty = 0;
        let arr = [];
        arr = arr.concat(elements);
        for (const name in objectInfo) {
            if (objectInfo[name] === '' && type !== "additionalInformation") {
                arr.push(this.mUS.code);
                continue;
            }
            if (type === "additionalInformation") {
                if (objectInfo[name] === '')
                    continue;
                empty++;
                arr.push(this.base64ToHex($.base64.btoa(name + "=" + objectInfo[name].toString())));
            } else {
                empty++;
                arr.push(this.base64ToHex($.base64.btoa(objectInfo[name].toString())));
            }
            arr.push(this.mUS.code);
        }
        arr.pop();
        if (empty === 0 && type !== "additionalInformation") {
            arr = elements;
        }
        if (empty === 0 && type === "additionalInformation") {
            arr.push(this.mFS.code);
        }
        return arr;
    }
    initialize(initialInfo){
        const params = [this.mStx.hex, initialInfo.command, this.mFS.hex, initialInfo.version, this.mEtx.hex ];
        const lrc = this.getLRC(params);
        const command_hex = this.base64ToHex($.base64.btoa(initialInfo.command));
        const version_hex = this.base64ToHex($.base64.btoa(initialInfo.version));
        const edcType_hex = this.base64ToHex($.base64.btoa(initialInfo.edcType));
        // const elements = [this.mStx.code, command_hex, this.mFS.code, version_hex, this.mFS.code, edcType_hex, this.mEtx.code, this.base64ToHex($.base64.btoa(lrc))];
        const elements = [this.mStx.code, command_hex, this.mFS.code, version_hex, this.mEtx.code, this.base64ToHex($.base64.btoa(lrc))];

        const final_string = elements.join(" ");
        const final_b64 = this.hexToBase64(final_string);
        console.log("LRC: " + lrc);
        console.log("Base64: " + final_b64);

        let baseURL = `?${this.deviceEndPoint}?${final_b64}`
        let url = this.mDestinationIP + baseURL;

        if(this.payment_method_id.module_pos_pax_protocol == "https") {
            url = this.mDestinationIP + '?' + final_b64;
        }
        // const url = this.mDestinationIP + '?' + final_b64;


        console.log("URL: " + url);
        // handle ERR_CONNECTION_REFUSED error
        this.send_request(url, 'Initialize').catch(error => {
            console.log("Error: ", error);
            this.env.services.notification.add("PAX Terminal not connected", { type: 'danger' });

        });
    }
    getSignature (getSignatureInfo) {
        const params = [this.mStx.hex, getSignatureInfo.command, this.mFS.hex, getSignatureInfo.version, this.mFS.hex, getSignatureInfo.offset, this.mFS.hex, getSignatureInfo.requestlength, this.mEtx.hex];
        const lrc = this.getLRC(params);
        const command_hex = this.base64ToHex($.base64.btoa(getSignatureInfo.command));
        const version_hex = this.base64ToHex($.base64.btoa(getSignatureInfo.version));
        const offset_hex = this.base64ToHex($.base64.btoa(getSignatureInfo.offset));
        const requestlength_hex = this.base64ToHex($.base64.btoa(getSignatureInfo.requestlength));
        const elements = [this.mStx.code, command_hex, this.mFS.code, version_hex, this.mFS.code, offset_hex, this.mFS.code, requestlength_hex, this.mEtx.code, this.base64ToHex($.base64.btoa(lrc))];

        const final_string = elements.join(" ");
        const final_b64 = this.hexToBase64(final_string);
        console.log("LRC: " + lrc);
        console.log("Base64: " + final_b64);
        // // const url = this.mDestinationIP + '?' + final_b64;

        // const baseURL = `?${this.deviceEndPoint}?${final_b64}`
        // const url = this.mDestinationIP + baseURL;

        let baseURL = `?${this.deviceEndPoint}?${final_b64}`
        let url = this.mDestinationIP + baseURL;

        if(this.payment_method_id.module_pos_pax_protocol == "https") {
            url = this.mDestinationIP + '?' + final_b64;
        }
        console.log("URL: " + url);

        return this.send_request(url, 'GetSignature');
    }

    doSignature (doSignatureInfo) {
        let params = [this.mStx.hex, doSignatureInfo.command, this.mFS.hex, doSignatureInfo.version, this.mFS.hex];
        let elements = [this.mStx.code, this.base64ToHex($.base64.btoa(doSignatureInfo.command)), this.mFS.code, this.base64ToHex($.base64.btoa(doSignatureInfo.version)), this.mFS.code];

        const doSignatureHex = this.AddBase64(elements, "additionalInformation", doSignatureInfo.additionalInformation);
        const doSignatureParams = this.PushParams(params, "additionalInformation", doSignatureInfo.additionalInformation);

        const lrc = this.getLRC(doSignatureParams);
        doSignatureHex.push(this.mEtx.code);
        doSignatureHex.push(this.base64ToHex($.base64.btoa(lrc)));

        const final_string = doSignatureHex.join(" ");
        const final_b64 = this.hexToBase64(final_string);
        console.log("LRC Do Signature: " + lrc);
        console.log("Base64: " + final_b64);
        // // const url = this.mDestinationIP + '?' + final_b64;

        // const baseURL = `?${this.deviceEndPoint}?${final_b64}`
        // const url = this.mDestinationIP + baseURL;

        let baseURL = `?${this.deviceEndPoint}?${final_b64}`
        let url = this.mDestinationIP + baseURL;

        if(this.payment_method_id.module_pos_pax_protocol == "https") {
            url = this.mDestinationIP + '?' + final_b64;
        }

        console.log("URL: " + url);

        return this.send_request(url, 'DoSignature');
    }

    doCredit (creditInfo) {
        // let params = [
        //     this.mStx.hex,
        //     creditInfo.command,
        //     this.mFS.hex,
        //     creditInfo.version,
        //     this.mFS.hex,
        //     creditInfo.transactionType,
        // ];
        let params = [
            this.mStx.hex,
            creditInfo.command,
            this.mFS.hex,
            creditInfo.version,
            this.mFS.hex,
        ];

        if(creditInfo?.edcType == "EBT") {
            params.push(creditInfo.edcType)
            params.push(this.mFS.hex)
        }

        params.push(creditInfo.transactionType)


        params.push(this.mFS.hex);
        params = this.PushParams(params, "amountInformation", creditInfo.amountInformation);

        params.push(this.mFS.hex);
        params = this.PushParams(params, "accountInformation", creditInfo.accountInformation);

        params.push(this.mFS.hex);
        params = this.PushParams(params, "traceInformation", creditInfo.traceInformation);

        params.push(this.mFS.hex);
        params = this.PushParams(params, "avsInformation", creditInfo.avsInformation);

        params.push(this.mFS.hex);
        params = this.PushParams(params, "cashierInformation", creditInfo.cashierInformation);

        params.push(this.mFS.hex);
        params = this.PushParams(params, "commercialInformation", creditInfo.commercialInformation);

        params.push(this.mFS.hex);
        params = this.PushParams(params, "motoEcommerce", creditInfo.motoEcommerce);

        params.push(this.mFS.hex);
        params = this.PushParams(params, "additionalInformation", creditInfo.additionalInformation);

        params.push(this.mEtx.hex);

        let lrc = this.getLRC(params);
        console.log(params);

        let elements = [
            this.mStx.code,
            this.base64ToHex($.base64.btoa(creditInfo.command)),
            this.mFS.code,
            this.base64ToHex($.base64.btoa(creditInfo.version)),
            this.mFS.code,
            this.base64ToHex($.base64.btoa(creditInfo.transactionType))
        ];

        elements.push(this.mFS.code);
        elements = this.AddBase64(elements, "amountInformation", creditInfo.amountInformation);
        elements.push(this.mFS.code);
        elements = this.AddBase64(elements, "accountInformation", creditInfo.accountInformation);
        elements.push(this.mFS.code);
        elements = this.AddBase64(elements, "traceInformation", creditInfo.traceInformation);
        elements.push(this.mFS.code);
        elements = this.AddBase64(elements, "avsInformation", creditInfo.avsInformation);
        elements.push(this.mFS.code);
        elements = this.AddBase64(elements, "cashierInformation", creditInfo.cashierInformation);
        elements.push(this.mFS.code);
        elements = this.AddBase64(elements, "commercialInformation", creditInfo.commercialInformation);
        elements.push(this.mFS.code);
        elements = this.AddBase64(elements, "motoEcommerce", creditInfo.motoEcommerce);
        elements.push(this.mFS.code);
        elements = this.AddBase64(elements, "additionalInformation", creditInfo.additionalInformation);

        elements.push(this.mEtx.code);
        elements.push(this.base64ToHex($.base64.btoa(lrc)));

        console.log("elements");
        console.log(elements);

        // const doCreditHex = this.AddBase64(elements, "additionalInformation", creditInfo.additionalInformation);
        // const doCreditParams = this.PushParams(params, "additionalInformation", creditInfo.additionalInformation);

        // doCreditHex.push(this.mEtx.code);
        // doCreditHex.push(this.base64ToHex($.base64.btoa(lrc)));

        const final_string = elements.join(" ");
        const final_b64 = this.hexToBase64(final_string);
        console.log("LRC: " + lrc);
        console.log("Base64: " + final_b64);


        // // const url = this.mDestinationIP + '?' + final_b64;

        // const baseURL = `?${this.deviceEndPoint}?${final_b64}`
        // const url = this.mDestinationIP + baseURL;

        let baseURL = `?${this.deviceEndPoint}?${final_b64}`
        let url = this.mDestinationIP + baseURL;

        if(this.payment_method_id.module_pos_pax_protocol == "https") {
            url = this.mDestinationIP + '?' + final_b64;
        }

        console.log("URL: " + url);

        return this.send_request(url, 'DoCredit');
    }

    _show_error(msg, title) {
        if (!title) {
            title = _t('PAX Error');
        }

        this.env.services.dialog.add(AlertDialog, {
            title: title,
            body: msg,
        });
    }
}

register_payment_method("pax", PaxPayment);