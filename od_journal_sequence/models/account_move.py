# -*- coding: utf-8 -*-

from odoo import api, fields, models
import logging

_logger = logging.getLogger(__name__)

class AccountMove(models.Model):
    _inherit = "account.move"

   
    def _post(self, soft=True):     
        res = super()._post(soft=soft)
        for move in self:
            if move.journal_id and move.journal_id.sequence_id:
                _logger.info('gituuuuu')

                journal = move.journal_id.sudo()

                journal_type = getattr(journal, 'type', None) or getattr(journal, 'journal_type', None)

                is_refund_move = move.move_type in ('out_refund', 'in_refund')

                has_refund_flag = getattr(journal, 'refund_sequence', False)

                seq = journal.sequence_id

                if (
                    is_refund_move
                    and journal_type in ('sale', 'purchase')
                    and has_refund_flag
                    and journal.refund_sequence_id
                ):
                    seq = journal.refund_sequence_id

                next_name = seq.next_by_id(sequence_date=move.date)

                
                


                move.sudo().write({'name': next_name})

        return res

    def _constrains_date_sequence(self):
        return True
