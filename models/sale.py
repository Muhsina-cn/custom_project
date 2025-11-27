# -*- coding: utf-8 -*-
from odoo import models, fields, api

class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    # Only these two fields on the line
    property_selling_price = fields.Monetary(
        string='Property Selling Price',
        currency_field='currency_id'
    )
    property_commission_percent = fields.Float(
        string='Commission %'
    )

    # Auto-fill from product -> property (if present)
    @api.onchange('product_id')
    def _onchange_product_fill_property_fields(self):
        for line in self:
            price = 0.0
            percent = 0.0

            product = line.product_id
            if product:
                # If your product has a direct link to real estate property:
                # e.g. product_id.property_id with fields price, commission_percent
                prop = getattr(product, 'property_id', False)
                if prop:
                    price = getattr(prop, 'price', 0.0) or 0.0
                    percent = getattr(prop, 'commission_percent', 0.0) or 0.0
                else:
                    # fallback: use product template fields if you store them there
                    # e.g. product.x_commission_percent, product.list_price
                    percent = getattr(product, 'x_commission_percent', 0.0) or 0.0
                    price = product.list_price or 0.0

            line.property_selling_price = price
            line.property_commission_percent = percent

    def _prepare_invoice_line(self, **optional_values):
        vals = super()._prepare_invoice_line(**optional_values)
        vals.update({
            'property_selling_price': self.property_selling_price,
            'property_commission_percent': self.property_commission_percent,
        })
        return vals


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    property_id = fields.Many2one('real.estate.property', string='Property')
    hide_property_fields = fields.Boolean(
        string="Hide Property Fields",
        compute="_compute_hide_property_fields",
        store=False
    )
    property_created = fields.Boolean(string='Property Created', default=False)
    is_resell_order = fields.Boolean(string="Resell Order", default=False, copy=False)



    @api.depends('company_id.is_mc_company')
    def _compute_hide_property_fields(self):
        for line in self:
            line.hide_property_fields = bool(line.company_id.is_mc_company)

    def action_confirm(self):
        res = super().action_confirm()
        for order in self:
            # All properties from order lines
            props = order.order_line.mapped('product_id.property_id').filtered(lambda p: p)

            for prop in props:
                vals = {}

                # ✅ Always mark as sold
                vals['status'] = 'sold'

                # ✅ Only for off-plan properties: MOU logic
                if getattr(prop.property_type_id, 'is_off_plan', False):
                    if not prop.mou_signed:
                        vals['mou_signed'] = True
                    if not prop.mou_signed_date:
                        vals['mou_signed_date'] = fields.Date.context_today(prop)

                if vals:
                    print(vals, '.........')  # optional for debugging
                    prop.write(vals)

        return res

    def _prepare_invoice(self):
        vals = super()._prepare_invoice()

        # Prefer property set on SO header; else pick first from lines' products
        prop = self.property_id or self.order_line.mapped('product_id.property_id')[:1]
        vals.update({
            'property_id': prop.id if prop else False,
            'is_resell_order': True,
        })

        return vals


    def action_create_property(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': 'Create Property',
            'res_model': 'real.estate.property',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'from_sale_order': True,        # identify the flow
                'sale_order_id': self.id,       # where to add the line
                'sale_line_qty': 1.0,           # optional default
                'add_line_if_product_created': True,  # only add when created via this modal
            },
        }

