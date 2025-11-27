from odoo import models, fields, api


class CrmLead(models.Model):
    _inherit = "crm.lead"

    # Existing field - False = Buy (default), True = Rent
    lead_type = fields.Selection([
        ('buy', 'Buy Lead'),
        ('rent', 'Rent Lead')
    ], string='Lead Type', default='buy', required=True, tracking=True)

    is_rent = fields.Boolean(string='Is Rent', compute='_compute_is_rent', store=True, readonly=False)
    is_buy = fields.Boolean(string='Is Buy', compute='_compute_is_buy', store=True, readonly=False)
    # Project Type - Only for Buy Leads
    # project_type_id = fields.Many2one(
    #     'real.estate.property.type',
    #     string='Project Type',
    #     tracking=True
    # )
    project_type_ids = fields.Many2many(
        'real.estate.property.type',
        'crm_lead_property_type_rel',  # Relation table name
        'lead_id',  # Current model column
        string='Project Types',
        tracking=True)
    # Preferred Developers - Only for Buy Leads
    # In your models/crm_lead.py

    preferred_developer_id = fields.Many2one(
        'res.partner',
        string='Preferred Developer',  # Changed to singular
        domain=[('is_builder', '=', True)]
    )

    preferred_developer_ids = fields.Many2many(
        'res.partner',
        'crm_lead_developer_rel',
        'lead_id',
        'partner_id',
        string='Preferred Developers',
        domain=[('is_company', '=', True), ('is_builder', '=', True)]
    )

    # DON'T keep both fields - remove one of them!

    # Preferred Rooms - From and To
    preferred_rooms_from = fields.Selection(
        [('studio', 'Studio'),('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'),
         ('5', '5'), ('6', '6'), ('7', '7+')],
        string='Preferred Rooms From'
    )
    preferred_rooms_to = fields.Selection(
        [('studio', 'Studio'), ('1', '1'), ('2', '2'), ('3', '3'), ('4', '4'),
         ('5', '5'), ('6', '6'), ('7', '7+')],
        string='Preferred Rooms To'
    )
    preferred_property_type = fields.Many2one('property.type',

        string='Preferred Property Type'
    )

    # Budget - From and To
    budget_from = fields.Monetary(
        string='Budget From',
        currency_field='company_currency'
    )
    budget_to = fields.Monetary(
        string='Budget To',
        currency_field='company_currency'
    )

    # Payment Method
    payment_method = fields.Selection([
        ('cash', 'Cash'),
        ('cheque', 'Cheque'),
        ('mortgage', 'Mortgage'),
        ('bank_transfer', 'Bank Transfer')
    ], string='Payment Method')

    # Furnishing
    furnishing = fields.Selection([
        ('all', 'All'),
        ('furnished', 'Furnished'),
        ('semi_furnished', 'Semi Furnished'),
        ('unfurnished', 'Unfurnished')
    ], string='Furnishing')

    # Preferred Size (Square Feet) - From and To
    preferred_size_from = fields.Selection([
        ('800', '800'), ('900', '900'), ('1000', '1000'),
        ('1500', '1500'), ('2000', '2000'), ('2500', '2500'),
        ('3000', '3000'), ('3500', '3500'), ('4000', '4000'),
        ('4500', '4500'), ('5000', '5000'), ('6000', '6000'),
        ('7000', '7000'), ('8000', '8000'), ('9000', '9000'),
        ('10000', '10000')
    ], string='Preferred Size From (Sq Ft)')

    preferred_size_to = fields.Selection([
        ('800', '800'), ('900', '900'), ('1000', '1000'),
        ('1500', '1500'), ('2000', '2000'), ('2500', '2500'),
        ('3000', '3000'), ('3500', '3500'), ('4000', '4000'),
        ('4500', '4500'), ('5000', '5000'), ('6000', '6000'),
        ('7000', '7000'), ('8000', '8000'), ('9000', '9000'),
        ('10000', '10000')
    ], string='Preferred Size To (Sq Ft)')

    hide_property_fields = fields.Boolean(
        string="Hide Property Fields",
        compute="_compute_hide_property_fields",
        store=False
    )

    @api.depends('lead_type')
    def _compute_is_rent(self):
        for record in self:
            record.is_rent = (record.lead_type == 'rent')

    @api.depends('lead_type')
    def _compute_is_buy(self):
        for record in self:
            record.is_buy = (record.lead_type == 'buy')

    @api.depends('company_id.is_mc_company')
    def _compute_hide_property_fields(self):
        for line in self:
            line.hide_property_fields = bool(line.company_id.is_mc_company)

class PropType(models.Model):
    _name = 'property.type'
    _description = 'Property Type'

    name = fields.Char(string='Type Name', required=True)
