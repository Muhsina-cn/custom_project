from odoo import _, api, models
from odoo.exceptions import AccessError
from odoo.osv import expression


class IrModelAccess(models.Model):
    """Force readonly access for specific users/models."""

    _inherit = "ir.model.access"

    @api.model
    def _readonly_model_names_for_user(self):
        """Return a set of model technical names configured as readonly for the user."""
        user = self.env.user
        # sudo(): avoid any accidental access issues while checking rights
        return set(user.sudo().readonly_model_ids.mapped("model"))

    @api.model
    def _is_user_readonly_for_model(self, model_name: str) -> bool:
        """If user is in group, decide whether this model is forced readonly.

        - If user has selected models: readonly applies only to those models.
        - If none selected: readonly applies to all models.
        """
        if not self.env.user.has_group("quicksol_estate.group_users_readonly"):
            return False
        readonly_models = self._readonly_model_names_for_user()
        return (model_name in readonly_models) if readonly_models else True

    @api.model
    def check(self, model, mode="read", raise_exception=True):
        res = super().check(model, mode=mode, raise_exception=raise_exception)

        model_name = model._name if hasattr(model, "_name") else model
        if (
            model_name
            and mode in ("write", "create", "unlink")
            and self._is_user_readonly_for_model(model_name)
        ):
            if raise_exception:
                raise AccessError(_("You are only allowed to read this document."))
            return False

        return res


class IrRule(models.Model):
    """Block write/create/unlink by applying a FALSE domain for readonly models."""

    _inherit = "ir.rule"

    @api.model
    def _readonly_model_names_for_user(self):
        user = self.env.user
        return set(user.sudo().readonly_model_ids.mapped("model"))

    @api.model
    def _is_user_readonly_for_model(self, model_name: str) -> bool:
        if not self.env.user.has_group("quicksol_estate.group_users_readonly"):
            return False
        readonly_models = self._readonly_model_names_for_user()
        return (model_name in readonly_models) if readonly_models else True

    @api.model
    def _compute_domain(self, model_name, mode):
        res = super()._compute_domain(model_name, mode)

        # Technical allowlist to avoid breaking user/session/mail/bus internals.
        technical_allowlist = {
            "res.users.log",
            "res.users",
            "mail.channel",
            "mail.alias",
            "bus.presence",
            "res.lang",
            "mail.channel.member",
        }

        if (
            model_name
            and model_name not in technical_allowlist
            and mode in ("write", "create", "unlink")
            and self._is_user_readonly_for_model(model_name)
        ):
            return expression.AND([res, expression.FALSE_DOMAIN])

        return res

