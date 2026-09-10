/** @odoo-module */

import { PosStore } from "@point_of_sale/app/store/pos_store";
import { session } from "@web/session";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";

patch(PosStore.prototype, {
    async closePos() {
        var self = this;
        // console.log("_____self",self)
        var session_data = session.storeData.Store.settings.user_id.id

        var mainORM = this.env.services.orm
        this.env.services.orm.call(
            'res.users',
            'get_config_id',
            [1,session_data]
            ).then(function(output) {
                // console.log("____output",output)
                // console.log("____session",session)
                // console.log("____session_data",session_data)
                // console.log("self",self.session.id,self.session.state)
             if(output === true){

                self.syncAllOrders().then(async function(){
                    var url = "/web/session/logout";

                    if(self.session.state == "opening_control") {
                        await mainORM.call(
                            'pos.session', 
                            'action_pos_session_closing_control', 
                            [[self.session.id]]
                        );
                    }
                    window.location = session.debug ? $.param.querystring(url, {debug: session.debug}) : url;
                });
            }else{
                self.syncAllOrders().then(async function(){
                var url = "/web#action=point_of_sale.action_client_pos_menu";
                
                if(self.session.state == "opening_control") {
                    await mainORM.call(
                        'pos.session', 
                        'action_pos_session_closing_control', 
                        [[self.session.id]]
                    );
                }

                window.location = session.debug ? $.param.querystring(url, {debug: session.debug}) : url;
                });
            }
        });
    }
});

// /** @odoo-module */

// import { PosStore } from "@point_of_sale/app/store/pos_store";
// import { session } from "@web/session";
// import { _t } from "@web/core/l10n/translation";
// import { useService } from "@web/core/utils/hooks";
// import { patch } from "@web/core/utils/patch";

// patch(PosStore.prototype, {
//     async closePos() {
//         const self = this;
//         const orm = useService('orm');
//         const notification = useService('notification');
        
//         try {
//             // Get current session data
//             const userId = session.user_id;
//             const currentSession = this.pos_session;
            
//             // First sync all orders
//             await self.syncAllOrders();
            
//             // Close the POS session if open
            // if (currentSession && currentSession.state === 'opened') {
            //     await orm.call(
            //         'pos.session', 
            //         'action_pos_session_closing_control', 
            //         [[currentSession.id]]
            //     );
            // }
            
//             // Check if we should logout or just redirect
//             const shouldLogout = await orm.call(
//                 'res.users', 
//                 'get_config_id', 
//                 [userId]
//             );
            
//             // Perform the redirect
//             let url = shouldLogout ? "/web/session/logout" : "/web#action=point_of_sale.action_client_pos_menu";
//             if (session.debug) {
//                 url = $.param.querystring(url, {debug: session.debug});
//             }
//             window.location = url;
            
//         } catch (error) {
//             console.error("Error while closing POS:", error);
//             notification.add(
//                 _t("Failed to close POS session"), 
//                 { type: 'danger' }
//             );
//             throw error;
//         }
//     }
// });

