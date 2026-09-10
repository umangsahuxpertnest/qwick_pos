/** @odoo-module **/

import { Component, xml } from "@odoo/owl";

export class ShortcutTablePopup extends Component {}

ShortcutTablePopup.template = xml/* xml */ `
    <div class="container">
        <table class="table table-sm table-bordered table-hover">
            <thead class="thead-dark">
                <tr>
                    <th>#</th>
                    <th>Type</th>
                    <th>Value</th>
                    <th>Key</th>
                </tr>
            </thead>
            <tbody>
                <t t-foreach="props.records" t-as="rec" t-key="rec.index">
                    <tr>
                        <td><t t-esc="rec.index" /></td>
                        <td><t t-esc="rec.type" /></td>
                        <td><t t-esc="rec.value" /></td>
                        <td><t t-esc="rec.key" /></td>
                    </tr>
                </t>
            </tbody>
        </table>
    </div>
`;
