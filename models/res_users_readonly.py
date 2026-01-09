from odoo import fields, models


class ResUsers(models.Model):
    _inherit = "res.users"

    readonly_model_ids = fields.Many2many(
        comodel_name="ir.model",
        relation="res_users_readonly_ir_model_rel",
        column1="user_id",
        column2="model_id",
        string="Readonly Models",
        help=(
            "If the user is in the 'Readonly Access' group, the selected models "
            "will be forced to readonly (no create/write/delete). If empty, "
            "readonly will apply to all models (except a small technical allowlist)."
        ),
    )

