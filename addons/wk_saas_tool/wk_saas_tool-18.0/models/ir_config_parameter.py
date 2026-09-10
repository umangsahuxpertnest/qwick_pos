# -*- coding: utf-8 -*-
#################################################################################
#
#   Copyright (c) 2016-Present Webkul Software Pvt. Ltd. (<https://webkul.com/>)
#   See LICENSE file for full copyright and licensing details.
#   License URL : <https://store.webkul.com/license.html/>
# 
#################################################################################

from odoo import api, fields, models
from datetime import datetime, timedelta
import logging
_logger = logging.getLogger(__name__)


class IrConfig(models.Model):
        _inherit = 'ir.config_parameter'

        @api.model
        def get_config_data(self):
            data = dict()
            self._cr.commit()
            data['trial.is_trial_enabled'] = self.env['ir.config_parameter'].sudo().get_param('trial.is_trial_enabled')
            trial_period = int(self.env['ir.config_parameter'].sudo().get_param('trial.trial_period'))
            data['trial.purchase_link'] = self.env['ir.config_parameter'].sudo().get_param('trial.purchase_link')
            create_date = self.env['ir.config_parameter'].sudo().get_param('database.create_date')
            create_date = datetime.strptime(create_date, '%Y-%m-%d %H:%M:%S')
            trial_date = create_date + timedelta(days=trial_period)
            data['contract.is_expired'] = self.env['ir.config_parameter'].sudo().get_param('contract.is_expired')
            _logger.info("##########################   %r         "%data)
            today_date = datetime.now()
            trial_period = (trial_date - today_date).days + 1
            if trial_period < 0 or data['contract.is_expired'] == 'True':
                data['trial.trial_period'] = str(0)
            else:
                data['trial.trial_period'] = str(trial_period)
            return data

     
        def install_modules(self):
            moduleList = self.env['ir.config_parameter'].sudo().get_param('missed_module_list').split(',')
            if moduleList !=["False"]:
                module_objs = self.env['ir.module.module'].search([('name','in',moduleList)])
                installed =[]
                not_installed=[]
                for rec in module_objs:
                    try:
                        rec.button_immediate_install()
                        installed.append(rec.name)
                    except Exception as e:
                        _logger.info(f"Error While Installing {rec.name} : {e}")
                        not_installed.append(rec.name)
                moduleList= "False"
                if len(not_installed):
                    moduleList = ",".join(not_installed)
                self.env['ir.config_parameter'].sudo().set_param('missed_module_list',moduleList)
            else:
                try:
                    self.env.ref('wk_saas_tool.install_module_cron').active = False
                except Exception as e:
                    _logger.error(f" Error while deactivating the Install Module cron  {e}")

        
        def activate_cron(self):
            try:
                self.env.ref('wk_saas_tool.install_module_cron').active = True
                return True
            except Exception as e:
                _logger.error(f" Error while Activating the Install Module Cron  {e}")
                return False
