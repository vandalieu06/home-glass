from odoo import http
from odoo.http import request
from odoo.addons.http_routing.models.ir_http import url_for

URL = '/eliminar-mis-datos'


class PrivacyController(http.Controller):

    @http.route(URL, type='http', auth='public', website=True, methods=['GET', 'POST'])
    def erase_request(self, email=None, **kwargs):
        if request.httprequest.method == 'GET':
            return request.render('selector_packs.data_erase_form', {'step': 'ask'})
        # La dirección sale de la configuración y no de la petición, que se puede falsear
        url = request.website.get_base_url().rstrip('/') + url_for(URL)
        request.env['hg.data.request'].sudo()._start_from_web(email, url)
        return request.render('selector_packs.data_erase_form', {'step': 'sent'})

    @http.route(f'{URL}/<string:token>', type='http', auth='public', website=True, methods=['GET', 'POST'], sitemap=False)
    def erase_confirm(self, token, **kwargs):
        """Se confirma con un botón: los antivirus de correo abren solos los enlaces"""
        data_request = request.env['hg.data.request'].sudo()._get_by_token(token)
        if not data_request:
            step = 'expired'
        elif request.httprequest.method == 'GET':
            step = 'confirm'
        else:
            data_request._confirm_from_web()
            step = 'done'
        return request.render('selector_packs.data_erase_form', {'step': step})
