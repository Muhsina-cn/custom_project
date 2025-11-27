from odoo import models, fields,api,_
from odoo.exceptions import ValidationError
from odoo.exceptions import UserError, AccessError
import logging
from datetime import timedelta
from odoo.tools import float_compare, float_round




_logger = logging.getLogger(__name__)


class Property(models.Model):
    _name = 'real.estate.property'
    _inherit = ['mail.thread', 'mail.activity.mixin']


    _description = 'Property'

    name = fields.Char(string='Project Name', required=True)

    unit_number = fields.Char(string='Unit Number')
    property_type_id = fields.Many2one('real.estate.property.type', string='Property Type', required=True)
    address = fields.Text(string='Address')
    owner_name = fields.Char(string='Owner Name')
    owner_id =fields.Many2one('res.partner', string='Owner Name')
    agent_id = fields.Many2many('res.partner', string='Agent Name')
    agents_id = fields.Many2one('res.partner', string='Agent Name')
    city = fields.Char(string='City')
    state = fields.Char('State')
    zip_code = fields.Char('Zip Code')
    latitude = fields.Float('Latitude')
    longitude = fields.Float('Longitude')
    country_id = fields.Many2one('res.country', string='Country')
    price = fields.Float(string='Property Value')
    status = fields.Selection([('available', 'Available'), ('sold', 'Sold'), ('rented', 'Rented')], string='Status', default='available')
    area = fields.Float('Area (sqft)')
    num_rooms = fields.Integer('Number of Rooms')
    num_bathrooms = fields.Integer('Number of Bathrooms')
    num_floors = fields.Integer('Number of Floors')
    amenities = fields.Many2many('real.estate.amenity', string='Amenities')
    # Relationships
    # agent_id = fields.Many2one('real.estate.agent', string='Agent')
    # developer_id = fields.Many2one('res.users', string='Developer')
    developer_id = fields.Many2one('res.partner', string='Developer')
    tenant_id = fields.Many2one('real.estate.tenant', string='Tenant')
    sale_id = fields.Many2one('real.estate.sale', string='Sale')
    lease_id = fields.Many2one('real.estate.lease', string='Lease')
    commission_percent = fields.Float(string='Commission %', tracking=True)
    payment_plan_ids = fields.One2many('payment.plan.lines',  'property_id',
                                    string='Payment Plan',
                                    help='Items of checklist')
    agent_commission_ids = fields.One2many('agent.commission.ids', 'property_id',
                                       string='Agent Commission Details'
                                      )
    # commission_amount = fields.Float(
    #     string='Commission Amount',
    #
    #     compute='_compute_commission_amount',
    #     store=True,
    #     tracking=True,
    # )
    # property_status=fields.Selection([('draft', 'Draft'),('sale_order', 'Sale Confirmed'), ('invoice_order', 'Invoiced')], string='Status', default='draft')
    commission_amount = fields.Float(
        string='Commission Amount',

        compute='_compute_commission_amount',
        store=True,
        tracking=True,
    )
    product_id = fields.Many2one('product.product', string="Related Product")
    # Images
    image = fields.Binary('Property Image')
    image_gallery = fields.One2many('real.estate.property.image', 'property_id', string='Image Gallery')

    # Customizable Features
    condition = fields.Selection([
        ('new', 'New'),
        ('good', 'Good'),
        ('needs_renovation', 'Needs Renovation')
    ], string='Condition')
    is_secondary = fields.Boolean(
        string='Is Secondary',
        default = False,
        compute='_compute_is_off_plan'

    )
    mou_signed_date = fields.Date(string='MOU Signed On', tracking=True)
    handover_date = fields.Date(string='Hand-Over Date', tracking=True)

    # Optional convenience boolean (derived)
    mou_signed = fields.Boolean(string='MOU Signed',default=False)

    # @api.depends('mou_signed_date')
    # def _compute_mou_signed(self):
    #     for rec in self:
    #         rec.mou_signed = bool(rec.mou_signed_date)
    sale_order_count = fields.Integer(string='Sale Orders', compute='_compute_counts')
    invoice_count = fields.Integer(string='Invoices', compute='_compute_counts')
    expiry_date = fields.Date(string='Contract F Expiry Date')
    contract_a_date = fields.Date(string='Contract AS')
    exp_30_sent = fields.Boolean(default=False, copy=False)
    exp_15_sent = fields.Boolean(default=False, copy=False)
    exp_plus1_sent = fields.Boolean(default=False, copy=False)
    agent_commission_bill_count = fields.Integer(
        string='Commission Bills',
        compute='_compute_agent_commission_bill_count'
    )
    document_count = fields.Integer(
        'Documents', compute='_compute_document_count')
    description_text=fields.Html(string="Description")
    resell_detail = fields.Text(string="Resell Detail")  # optional, you used it in XML
    property_resell_value = fields.Float(string="Resell Value", tracking=True)
    resell_commission_percent = fields.Float(string="Resell Commission %", tracking=True)
    resell_commission_amount = fields.Float(
        string="Resell Commission Amount",
        compute="_compute_resell_commission_amount",
        store=True,
        tracking=True,
    )
    resell_sale_order_id = fields.Many2one(
        'sale.order', string="Resell Sale Order", readonly=True, copy=False
    )

    history_count = fields.Integer(
        string='Resell History Count',
        compute='_compute_history_count'
    )
    a_contract_date = fields.Date(string='Contract A Date')
    cheque_detail_lines = fields.One2many(
        'real.estate.cheque.line',
        'estate_id',
        string='Cheque Details'
    )
    property_management = fields.Boolean(
        string="Property Management"
    )
    company_id = fields.Many2one(
        'res.company',
        string="Company",
        default=lambda self: self._default_real_estate_company(),
        required=True
    )

    @api.model
    def _default_real_estate_company(self):
        company = self.env['res.company'].search([('is_real_estate_company', '=', True)], limit=1)
        return company.id if company else self.env.company.id


    def _compute_history_count(self):
        Resell = self.env['real.estate.property.resell']
        for prop in self:
            prop.history_count = Resell.search_count([('property_id', '=', prop.id)])

    def action_open_resell_form(self):
        """
        Called from 'Resell Property' button.
        Opens the resell model as a popup (like wizard but persistent).
        """
        self.ensure_one()
        return {
            'name': _('Resell Property'),
            'type': 'ir.actions.act_window',
            'res_model': 'real.estate.property.resell',
            'view_mode': 'form',
            'target': 'new',  # popup
            'context': {
                'default_property_id': self.id,
            },
        }
    def action_view_resell_history(self):
        """
        Smart button → list all resell records (history) for this property.
        """
        self.ensure_one()
        action = self.env.ref('quicksol_estate.action_real_estate_property_resell').read()[0]
        action['domain'] = [('property_id', '=', self.id)]
        action['context'] = {
            'default_property_id': self.id,
        }
        return action

    @api.constrains('resell_commission_percent')
    def _check_resell_commission_percent(self):
        for rec in self:
            pct = rec.resell_commission_percent or 0.0
            if pct < 0.0 or pct > 100.0:
                raise ValidationError(_("Resell Commission %% must be between 0 and 100."))

    @api.depends('property_resell_value', 'resell_commission_percent')
    def _compute_resell_commission_amount(self):
        for rec in self:
            base = rec.property_resell_value or 0.0
            pct = rec.resell_commission_percent or 0.0
            rec.resell_commission_amount = (base * pct) / 100.0

    @api.onchange('property_resell_value', 'resell_commission_percent')
    def _onchange_resell_values(self):
        # ensure live UI update as well
        for rec in self:
            base = rec.property_resell_value or 0.0
            pct = rec.resell_commission_percent or 0.0
            rec.resell_commission_amount = (base * pct) / 100.0

    # --- BUTTON: Create Resell Order ---
    # def action_create_resell_order(self):
    #     """Create a Sale Order for the resell commission when property is Sold."""
    #     self.ensure_one()
    #
    #     if self.status != 'sold':
    #         raise UserError(_("You can create the resell order only when the property status is 'Sold'."))
    #
    #     if not self.owner_id:
    #         raise UserError(_("Set an Owner on the property to use as the customer."))
    #
    #     product = self._get_property_product()
    #     if not product:
    #         raise UserError(
    #             _("No related product found for this property. Please save the property as a product first."))
    #
    #     # Basic validations on amounts
    #     if (self.property_resell_value or 0.0) <= 0.0:
    #         raise UserError(_("Please enter a positive Resell Value."))
    #     if (self.resell_commission_amount or 0.0) < 0.0:
    #         raise UserError(_("Resell Commission Amount cannot be negative."))
    #
    #     partner = self.owner_id
    #
    #     # Create SO
    #     SaleOrder = self.env['sale.order']
    #     order_vals = {
    #         'partner_id': partner.id,
    #         'origin': self.name,
    #         'property_id': self.id,  # keep if you have this custom field
    #         'is_resell_order': True,  # <--- mark it
    #     }
    #     order = self.env['sale.order'].create(order_vals)
    #     order = SaleOrder.create(order_vals)
    #
    #     # Prepare SOL values
    #     line_vals = {
    #         'order_id': order.id,
    #         'product_id': product.id,
    #         'name': self.name or product.display_name,
    #         'product_uom_qty': 1.0,
    #         # Price of the line is the commission amount
    #         'price_unit': self.resell_commission_amount or 0.0,
    #         # Custom mapping as requested:
    #         'property_selling_price': self.property_resell_value or 0.0,  # your custom SOL field
    #         'property_commission_percent': self.resell_commission_percent or 0.0,  # your custom SOL field
    #     }
    #
    #     # If those custom fields don't exist in your SOL, remove them.
    #     self.env['sale.order.line'].create(line_vals)
    #
    #     # Link back for traceability
    #     self.resell_sale_order_id = order.id
    #
    #     # Return action to open the created SO
    #     return {
    #         'type': 'ir.actions.act_window',
    #         'name': _('Resell Sale Order'),
    #         'res_model': 'sale.order',
    #         'view_mode': 'form',
    #         'res_id': order.id,
    #         'target': 'current',
    #     }


    def action_open_xls_wizard(self):
        self.ensure_one()
        return {
            'name': _('Real Estate XLS Report'),
            'type': 'ir.actions.act_window',
            'res_model': 'real.estate.property.report.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_property_ids': [(6, 0, self.ids)],
            },
        }

    def _compute_document_count(self):
        if self:
            for rec in self:
                rec.document_count = 0
                doc = self.env['ir.attachment'].search(
                    [('res_id', '=', rec.id), ('res_model', '=', self._name)])
                rec.document_count = len(doc.ids)

    def open_document(self):
        if self:
            document = self.env['ir.attachment'].search(
                [('res_id', '=', self.id), ('res_model', '=', self._name)])
            action = self.env.ref(
                'base.action_attachment').sudo().read()[0]
            action['context'] = {'domain': [('id', 'in', document.ids)], 'search_default_res_id': self.id,
                                 'default_res_id': self.id, 'default_res_model': self._name, }
            action['domain'] = [('id', 'in', document.ids)]
            return action

    @api.depends()
    def _compute_agent_commission_bill_count(self):
        Move = self.env['account.move']
        for prop in self:
            prop.agent_commission_bill_count = Move.search_count([
                ('move_type', '=', 'in_invoice'),
                ('is_agent_commission_bill', '=', True),
                ('invoice_line_ids.property_id', '=', prop.id),
            ])

    def action_view_agent_commission_bills(self):
        """Open only the vendor bills that contain lines for this property and are marked as commission bills."""
        self.ensure_one()
        action = self.env.ref('quicksol_estate.action_agent_commission_vendor_bills').read()[0]
        action['domain'] = [
            ('move_type', '=', 'in_invoice'),
            ('is_agent_commission_bill', '=', True),
            ('invoice_line_ids.property_id', '=', self.id),
        ]
        action['context'] = {
            'default_move_type': 'in_invoice',
            'search_default_is_agent_commission': 1,
        }
        return action

    def _sale_orders_domain(self):
        """Sale Orders linked to this property, either via SO.header property_id
        or via any line's product.property_id."""
        self.ensure_one()
        return ['|',
                ('property_id', '=', self.id),
                ('order_line.product_id.property_id', '=', self.id)]

    def _invoices_domain(self):
        """Customer invoices/credit notes linked to this property (needs property_id on account.move)."""
        self.ensure_one()
        return [
            ('move_type', 'in', ('out_invoice', 'out_refund')),
            ('property_id', '=', self.id),
        ]

    def _compute_counts(self):
        for rec in self:
            SaleOrder = self.env['sale.order']
            AccountMove = self.env['account.move']
            rec.sale_order_count = SaleOrder.search_count(rec._sale_orders_domain())
            rec.invoice_count = AccountMove.search_count(rec._invoices_domain())

    # --- smart button actions ---

    def action_view_sale_orders(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Sale Orders'),
            'res_model': 'sale.order',
            'view_mode': 'tree,form',
            'domain': self._sale_orders_domain(),
            'context': {
                'search_default_customer': 1,
            },
            'target': 'current',
        }

    def action_view_invoices(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Invoices'),
            'res_model': 'account.move',
            'view_mode': 'tree,form',
            'domain': self._invoices_domain(),
            'context': {
                'default_move_type': 'out_invoice',
                'search_default_posted': 1,
                'search_default_customer': 1,
            },
            'target': 'current',
        }

    def _compute_mou_signed(self):
        for record in self:
            mou_signed = False
            if record.property_type_id.is_off_plan :
                mou_signed = True
            self.mou_signed = mou_signed

    @api.depends('property_type_id', 'property_type_id.is_off_plan')
    def _compute_is_off_plan(self):
        for record in self:
            is_secondary = False
            if not record.property_type_id.is_off_plan:
                is_secondary = True
            self.is_secondary = is_secondary

    # @api.constrains('commission_percent')
    # def _check_commission_percent(self):
    #     for rec in self:
    #         if rec.commission_percent and not (0.0 <= rec.commission_percent <= 100.0):
    #             raise ValidationError(_("Commission % must be between 0 and 100."))

    @api.depends('commission_percent', 'price')
    def _compute_commission_amount(self):
        """
        commission_amount = (sale_price or property price) * (commission_percent / 100)
        """
        for rec in self:
            base = rec.price if rec.price else rec.price or 0.0
            pct = rec.commission_percent or 0.0
            rec.commission_amount = base * pct / 100.0


    @api.model
    def create(self, vals):
        prop = super().create(vals)

        Company = self.env['res.company']
        company = Company.search([('is_real_estate_company', '=', True)], limit=1)
        if not company:
            raise UserError(_(
                "No company with 'Is Real Estate Company' enabled was found.\n"
                "Please enable it on a company (Settings → Companies) or set the property to such a company."
            ))

        # --- Create Product Template (as you had it) ---
        tmpl_vals = {
            'name': prop.name,
            'type': 'consu',
            'list_price': prop.commission_amount or 0.0,  # check mapping fits your pricing model
            'x_developer_id': prop.developer_id.id or False,
            'x_commission_percent': prop.commission_percent or 0.0,
            'x_commission_amount': prop.price or 0.0,
            'company_id': company.id,
            'property_id': prop.id,

        }
        template = self.env['product.template'].with_company(company).create(tmpl_vals)
        prop.product_id = template.product_variant_id.id

        # --- Add SO line ONLY when created via the modal (wizard-like) ---
        ctx = self.env.context
        if ctx.get('from_sale_order') and ctx.get('add_line_if_product_created') and ctx.get('sale_order_id'):
            order = self.env['sale.order'].browse(ctx['sale_order_id']).exists()
            if order:
                product = prop.product_id
                qty = ctx.get('sale_line_qty', 1.0) or 1.0

                # 🔹 Set SO partner as property developer
                if prop.developer_id:
                    order.partner_id = prop.developer_id.id

                # Compute price via pricelist if possible; fallback to property price or product list_price
                price_unit = prop.price or product.list_price or 0.0
                try:
                    price_unit = order._get_display_price(product, qty=qty)
                except Exception:
                    if order.pricelist_id:
                        try:
                            price_unit = order.pricelist_id.get_product_price(product, qty, order.partner_id)
                        except Exception:
                            price_unit = prop.price or product.list_price or 0.0

                self.env['sale.order.line'].create({
                    'order_id': order.id,
                    'product_id': product.id,
                    'name': prop.name or product.display_name,
                    'product_uom_qty': qty,
                    'price_unit': product.list_price,

                    # your custom fields on SOL (make sure they exist on sale.order.line)
                    'property_selling_price': prop.price,
                    'property_commission_percent': prop.commission_percent,
                })

                order.property_created = True

        return prop

    def write(self, vals):
        res = super().write(vals)
        for rec in self.filtered('product_id'):
            tmpl = rec.product_id.product_tmpl_id
            tmpl_upd = {}
            if 'name' in vals:
                tmpl_upd['name'] = rec.name
            if 'price' in vals:
                tmpl_upd['list_price'] = rec.price or 0.0
            if 'commission_percent' in vals:
                tmpl_upd['x_commission_percent'] = rec.commission_percent or 0.0
            if any(f in vals for f in ('commission_percent', 'sale_id', 'price')):
                tmpl_upd['x_commission_amount'] = rec.commission_amount or 0.0
            if 'developer_id' in vals:
                tmpl_upd['x_developer_id'] = rec.developer_id.id or False
            if 'property_id' in vals:
                tmpl_upd['property_id'] = rec.property_id.id or False

            if tmpl_upd:
                tmpl.write(tmpl_upd)

            # keep template-level options aligned if you rely on them
            if hasattr(tmpl, 'service_tracking'):
                tmpl.write({'service_tracking': 'project_only'})
        return res


    def _get_property_product(self):
        self.ensure_one()
        Product = self.env['product.product']
        product = getattr(self, 'product_id', False)
        if not product:
            product = Product.search([('property_id', '=', self.id)], limit=1)
        return product

class ProductProduct(models.Model):
    _inherit = 'product.product'

    # x_developer_id = fields.Many2one(
    #     'res.users',
    #     related='product_tmpl_id.x_developer_id',
    #     store=True, readonly=False
    # )
    x_developer_id = fields.Many2one(
        'res.partner',
        related='product_tmpl_id.x_developer_id',
        store=True, readonly=True
    )
    x_commission_percent = fields.Float(
        related='product_tmpl_id.x_commission_percent',
        store=True, readonly=True
    )
    x_commission_amount = fields.Float(
        related='product_tmpl_id.x_commission_amount',string="Property Value",
        store=True, readonly=True
    )
    is_commission_product  = fields.Boolean(string='Commission Product', related='product_tmpl_id.is_commission_product',
        store=True, readonly=True)
    property_id = fields.Many2one('real.estate.property',
                                  related='product_tmpl_id.property_id',
                                  store=True, readonly=True)



class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # x_developer_id = fields.Many2one('res.users', string='Developer')
    x_developer_id = fields.Many2one('res.partner', string='Developer',readonly=True)
    x_commission_percent = fields.Float(string='Commission %',readonly=True)
    x_commission_amount  = fields.Float(string='Property Value',readonly=True)
    is_commission_product  = fields.Boolean(string='Commission Product')
    property_id = fields.Many2one('real.estate.property', string="Property", ondelete='set null',readonly=True)

class PropertyType(models.Model):
    _name = 'real.estate.property.type'
    _description = 'Property Type'

    name = fields.Char(string='Type Name', required=True)
    is_off_plan = fields.Boolean(string='Is Off-plan' , default=True)

class PropertyImage(models.Model):
    _name = 'real.estate.property.image'
    _description = 'Property Image'

    image = fields.Binary('Floor Plan', required=True)
    description = fields.Char('Size')
    property_id = fields.Many2one('real.estate.property', string='Property', ondelete='cascade')





class PaymentPlanLine(models.Model):
    _name = 'payment.plan.lines'
    _description = 'Payment Plan Line'

    property_id = fields.Many2one('real.estate.property', string='Property', required=True)
    description = fields.Text(string='Description')

    commission_percent = fields.Float(string='Percentage', default=0.0, tracking=True)
    commission_amount = fields.Float(string='Amount', default=0.0)
    due_date = fields.Date(string='Due Date')
    reminder_day = fields.Integer(string="Reminder (In Days)")
    reminder_sent = fields.Boolean(string='Reminder Sent', default=False, copy=False)

    state = fields.Selection(
        selection=[('payment_initialised', 'Payment Initialised'),
                   ('payment_confirmed', 'Payment Confirmed')],
        string='Status',
        default='payment_initialised',
        readonly=True
    )
    due_30_sent = fields.Boolean(default=False, copy=False)
    due_15_sent = fields.Boolean(default=False, copy=False)
    due_plus1_sent = fields.Boolean(default=False, copy=False)

    # ---------- Defaults ----------
    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        # If a default_property_id is passed in context, Odoo will set property_id automatically.
        # Add any extra defaults you want based on that parent here.
        prop_id = self.env.context.get('default_property_id')
        if prop_id:
            prop = self.env['real.estate.property'].browse(prop_id)
            # Example: prefill description from property (optional)
            # res.setdefault('description', prop.name or '')
        return res

    # ---------- Live UI updates ----------
    def _sum_percent_for_property(self, property_id, exclude_ids=None):
        domain = [('property_id', '=', property_id)]
        if exclude_ids:
            domain.append(('id', 'not in', exclude_ids))
        lines = self.search(domain)
        total = sum(lines.mapped('commission_percent')) if lines else 0.0
        # round to 4 dp to minimize float noise
        return float_round(total, precision_digits=4)

        # ---------- Live UI updates ----------

    @api.onchange('commission_percent', 'property_id')
    def _onchange_commission(self):
        for rec in self:
            price = 0.0
            if rec.property_id:
                price = (
                        getattr(rec.property_id, 'price', False)
                        or (getattr(rec.property_id, 'product_id', False) and rec.property_id.product_id.list_price)
                        or 0.0
                )
            percent = rec.commission_percent or 0.0
            rec.commission_amount = price * percent / 100.0


    @api.model
    def _cron_send_payment_reminders(self):
        """
        Daily scheduler:
          A) Payment lines: due_date -30, -15, and +1  -> send to company list
          B) Properties:    expiry_date -30, -15, and +1 -> send to property owner(s)
        """
        today = fields.Date.context_today(self)
        company = self.env.company

        # Helper: parse comma-separated emails into a list
        def _parse_emails(value):
            if not value:
                return []
            return [e.strip() for e in value.split(',') if e and e.strip()]

        # Company recipient list (used for payment due reminders)
        company_recipients = _parse_emails(company.payment_reminder_emails or '')

        # Templates (must match target model)
        tpl_due = self.env.ref('quicksol_estate.email_template_payment_due_reminder', raise_if_not_found=False)
        tpl_exp = self.env.ref('quicksol_estate.email_template_contract_expiry_general', raise_if_not_found=False)

        # generic sender: supports multiple explicit recipients and sets context
        def _send_with_template(template, record, recipients, reminder_kind, target_date):
            if not template or not recipients or not record:
                return 0
            sent = 0
            # You can also collapse to one message with comma-joined email_to; here we send one per recipient
            for email in recipients:
                try:
                    template.with_context(
                        reminder_kind=reminder_kind,  # e.g. 'due_30','expiry_15', etc.
                        target_date=target_date,
                    ).send_mail(
                        record.id,
                        force_send=True,
                        email_values={'email_to': email}
                    )
                    sent += 1
                except Exception as e:
                    _logger.exception("Reminder email failed to %s for %s(%s): %s", email, record._name, record.id, e)
            return sent

        processed = 0

        # ------- (A) DUE-DATE REMINDERS on payment lines -> to company list -------
        # Assumes this model is the "payment line" model (adjust search model if needed)
        checks_lines = [
            ('due_30', +30, 'due_30_sent'),
            ('due_15', +15, 'due_15_sent'),
            ('due_plus1', -1, 'due_plus1_sent'),
        ]
        for label, offset, flag in checks_lines:
            target_date = today + timedelta(days=offset)
            lines = self.search([
                ('state', '=', 'payment_initialised'),
                ('due_date', '!=', False),
                ('due_date', '=', target_date),
                (flag, '=', False),
            ])
            for line in lines:
                # Send only to company recipients for due reminders
                sent = _send_with_template(tpl_due, line, company_recipients, label, target_date)
                if sent:
                    line.write({flag: True})
                    processed += sent

        # ------- (B) EXPIRY-DATE REMINDERS on properties -> to owner email(s) -------
        Property = self.env['real.estate.property']
        checks_props = [
            ('expiry_30', +30, 'exp_30_sent'),
            ('expiry_15', +15, 'exp_15_sent'),
            ('expiry_plus1', -1, 'exp_plus1_sent'),
        ]
        for label, offset, flag in checks_props:
            target_date = today + timedelta(days=offset)
            props = Property.search([
                ('expiry_date', '!=', False),
                ('expiry_date', '=', target_date),
                (flag, '=', False),
            ])
            for prop in props:
                # Build owner recipient list; owner_id.email may be comma-separated or single
                owner_emails = []
                if prop.owner_id and prop.owner_id.email:
                    owner_emails = _parse_emails(prop.owner_id.email)

                # Optional: fallback to company recipients if no owner email set
                recipients = owner_emails or company_recipients

                sent = _send_with_template(tpl_exp, prop, recipients, label, target_date)
                if sent:
                    prop.write({flag: True})
                    processed += sent

        _logger.info("Payment/Expiry reminder cron executed. Processed %s outbound emails.", processed)


    def action_payment_done(self):
            self.write({'state': 'payment_confirmed'})

    def create(self, vals_list):
        # Ensure vals_list is always a list
        if not isinstance(vals_list, list):
            vals_list = [vals_list]

        # Group records by property_id
        property_totals = {}

        for vals in vals_list:
            prop_id = vals.get('property_id') or self.env.context.get('default_property_id')
            if hasattr(prop_id, 'id'):
                prop_id = prop_id.id

            if not prop_id:
                continue

            percent = float(vals.get('commission_percent') or 0.0)

            # Accumulate percentages for this property in current batch
            if prop_id not in property_totals:
                property_totals[prop_id] = {
                    'existing': self._sum_percent_for_property(prop_id),
                    'new': 0.0
                }
            property_totals[prop_id]['new'] += percent

        # Validate each property's total
        for prop_id, totals in property_totals.items():
            existing_total = totals['existing']
            new_total = totals['new']
            final_total = existing_total + new_total

            if float_compare(existing_total, 100.0, precision_digits=4) >= 0:
                raise UserError(_("Payment plan for this property already totals 100%. No further lines can be added."))

            if float_compare(final_total, 100.0, precision_digits=4) > 0:
                remaining = float_round(100.0 - existing_total, precision_digits=2)
                raise ValidationError(
                    _("These lines would exceed 100%%. Current total: %(cur).2f%%, remaining: %(rem).2f%%, attempting to add: %(add).2f%%, which would total: %(tot).2f%%.")
                    % {
                        'cur': existing_total,
                        'rem': remaining,
                        'add': new_total,
                        'tot': final_total
                    }
                )

        return super().create(vals_list)

    def write(self, vals):
        # We validate per property while considering edited records
        for rec in self:
            new_percent = float(vals.get('commission_percent', rec.commission_percent) or 0.0)
            prop_id = vals.get('property_id', rec.property_id.id)

            # Sum of other lines (exclude this record id)
            other_total = self._sum_percent_for_property(prop_id, exclude_ids=[rec.id])
            new_total = other_total + new_percent

            if float_compare(new_total, 100.0, precision_digits=4) > 0:
                remaining = float_round(100.0 - other_total, precision_digits=2)
                raise ValidationError(_(
                    "Update would exceed 100%% for this property. "
                    "Other lines total: %(other).2f%%, remaining: %(rem).2f%%, attempted: %(add).2f%%."
                ) % {'other': other_total, 'rem': remaining, 'add': new_percent})

        # Reset reminder_sent if scheduling fields changed (keep your logic)
        if 'due_date' in vals or 'reminder_day' in vals:
            vals.setdefault('reminder_sent', False)

        return super().write(vals)

class AgentPlanLine(models.Model):
        _name = 'agent.commission.ids'
        _description = 'Agent Commission Line'

        # description = fields.Text(string='Description')
        agents_id = fields.Many2one('res.partner', string='Agent Name')
        payment_type = fields.Selection([('percentage', 'Percentage'), ('fixed', 'Fixed')], string='Payment Type')
        fixed_amount = fields.Float(string='Fixed Amount')
        commission_percent = fields.Float(string='Percentage', default=0.0, tracking=True)
        property_id = fields.Many2one('real.estate.property', string='Property')

        @api.constrains('fixed_amount', 'commission_percent')
        def _check_non_negative(self):
            for rec in self:
                if rec.fixed_amount < 0:
                    raise ValidationError(_("Fixed amount cannot be negative."))
                if rec.commission_percent < 0:
                    raise ValidationError(_("Percentage cannot be negative."))

class RealEstateChequeLine(models.Model):
    _name = 'real.estate.cheque.line'
    _description = 'Real Estate Cheque Details'

    estate_id = fields.Many2one(
        'real.estate.property',   # replace with your exact parent model name
        string='Estate',
        ondelete='cascade'
    )

    cheque_date = fields.Date(
        string='Cheque Date',
    )

    cheque_number = fields.Char(
        string='Cheque Number',
    )

    cheque_amount = fields.Float(
        string='Cheque Amount',
    )

    status = fields.Selection(
        [
            ('pending', 'Pending'),
            ('submitted', 'Submitted to Bank'),
            ('cleared', 'Cleared'),
            ('bounced', 'Bounced'),
            ('returned', 'Returned'),
            ('void', 'Voided / Cancelled'),
            ('transferred', 'Transferred to Another Party'),
        ],
        string='Status',
        default='pending',

    )
