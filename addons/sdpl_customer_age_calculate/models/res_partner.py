from odoo import api, fields, models, _
from datetime import datetime, timedelta


class InheritPartner(models.Model):
    _inherit = "res.partner"

    dob = fields.Date('DOB')
    dr_lic_no = fields.Char('Driving Licence Number')
    dr_lic_ex = fields.Date('Driving Licence Ex perience Date')

    def create_customer(self, extractedSurname, extractedName, extractedDlExpired, extractedStreet, extractedStreet1,
                        extractedDob, extractedDl, extractedState, extractedContryMatch):
        res_partner = self.env['res.partner'].sudo()
        old_customer = res_partner.search(['|',('name','like',extractedName + extractedSurname),('name','like',extractedSurname)],limit=1)
        if not old_customer:
            print('extractedDlExpired', extractedDlExpired)
            expire_dl_date = datetime.strptime(extractedDlExpired.strip(), '%d%m%Y')
            date_od_birth = datetime.strptime(extractedDob.strip(), '%d%m%Y')
            vals = {
                'name': extractedName + extractedSurname,
                'street': extractedStreet,
                'street2': extractedStreet1 + extractedState + extractedContryMatch,
                'dob': date_od_birth,
                'dr_lic_no': extractedDl,
                'dr_lic_ex': expire_dl_date,
                'mobile': '8778998799',

            }
            partner_id = res_partner.create(vals)
            partner_name = partner_id.name
        else:
            partner_name = old_customer.name
        return partner_name