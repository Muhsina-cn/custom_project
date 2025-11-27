from odoo import models, fields

class SaleOrder(models.Model):

    _inherit = 'sale.order'

    # Use Monetary for amounts; tie to the order currency
    property_id = fields.Many2one('real.estate.property', string='Property')
    property_selling_price = fields.Monetary(string='Property Selling Price', currency_field='currency_id')
    property_commission_percent = fields.Float(string='Commission %')
    property_commission_amount = fields.Monetary(string='Commission Amount', currency_field='currency_id')