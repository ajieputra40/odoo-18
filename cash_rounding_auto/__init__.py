from . import models


def post_init_hook(env):
    """
    Automatically enable the 'Cash Rounding' feature in Accounting settings
    upon module installation.
    """
    config_settings = env['res.config.settings'].create({
        'group_cash_rounding': True,
    })
    config_settings.execute()
