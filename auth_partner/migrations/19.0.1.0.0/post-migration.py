# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).


def migrate(cr, version):
    """Let the existing mail templates be saved again.

    Since 19.0, saving a mail template renders it first. A template that indexes
    the context (``object.env.context['token']``) only renders while a mail is
    being sent, so it could no longer be edited. The templates of this module
    are noupdate: rewrite the expression in the ones already in the database.
    """
    if not version:
        return
    cr.execute(
        r"""
        UPDATE mail_template
           SET body_html = regexp_replace(
                   body_html::text,
                   'env\.context\[''(\w+)''\]',
                   'env.context.get(''\1'')',
                   'g'
               )::jsonb
         WHERE model = 'auth.partner'
        """
    )
