from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_builder = fields.Boolean(string="Is a Builder", default=False)
    iban = fields.Char(string="IBAN")
    bank_branch = fields.Char(string="Bank Branch")

class ResCompany(models.Model):
    _inherit = 'res.company'

    is_real_estate_company = fields.Boolean(
        string="Is Real Estate Company",
        help="Enable this if the company is a real estate business."
    )

    is_mc_company = fields.Boolean(
        string="Is Managing Company (MC)",
        help="Enable this if the company manages other properties or entities."
    )
    payment_reminder_emails = fields.Char(
        string='Reminder Emails',
        help='Comma-separated email addresses for payment reminders'
    )
class ResUsers(models.Model):
    _inherit = 'res.users'

    def get_restricted_menus(self):
        restricted_menu = ['quicksol_estate.menu_agent_commission_vendor_bills',
                           ]
        menu_ids = []
        for menu in restricted_menu:
            try:
                menu_ids.append(self.env.ref(menu).id)
            except:
                continue
        return menu_ids

