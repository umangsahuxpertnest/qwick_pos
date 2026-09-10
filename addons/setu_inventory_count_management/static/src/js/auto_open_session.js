odoo.define('setu_inventory_count_management.auto_open_session', function (require) {
    "use strict";
    
    var FormController = require('web.FormController');
    var FormView = require('web.FormView');

    FormController.include({
        /**
         * Override to automatically trigger session creation
         */
        _update: function () {
            var self = this;
            return this._super.apply(this, arguments).then(function () {
                var record = self.model.get(self.handle);
                if (record && record.data.should_open_session) {
                    // Reset the flag first to prevent infinite loops
                    self.model.set(self.handle, {should_open_session: false});
                    
                    // Small delay to ensure form is fully rendered
                    setTimeout(function() {
                        self.do_action({
                            type: 'ir.actions.act_window',
                            res_model: 'setu.inventory.session.creator',
                            views: [[false, 'form']],
                            target: 'new',
                            context: {
                                'default_inventory_count_id': record.data.id,
                                'default_is_multi_session': record.data.type === 'Multi Session',
                            },
                        });
                    }, 300);
                }
            });
        }
    });
});