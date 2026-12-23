from psycopg2 import IntegrityError

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form, TransactionCase, tagged
from odoo.tools import mute_logger

from .common import create_pack, create_user


@tagged('post_install', '-at_install')
class TestPack(TransactionCase):

    def setUp(self):
        super().setUp()
        self.pack = create_pack(self.env)

    def _content(self, pack):
        return (
            [(s.step_id, s.sequence, s.line_ids.mapped('product_tmpl_id')) for s in pack.step_ids],
            [(c.product_tmpl_id, c.quantity) for c in pack.concept_ids],
        )

    def test_new_pack_has_every_step_empty_and_is_editable(self):
        with Form(self.env['hg.pack']) as form:
            form.name = 'Pack vacío'
        pack = form.save()
        self.assertEqual(pack.step_ids.step_id, self.env['hg.step'].search([]))
        self.assertFalse(pack.step_ids.line_ids)
        with Form(pack) as form:
            form.description = 'Editado sin productos'
        self.assertEqual(pack.description, 'Editado sin productos')

    def test_copy_duplicates_content_and_keeps_original(self):
        before = self._content(self.pack)
        copy = self.pack.copy()
        self.assertEqual(self._content(copy), before)
        self.assertEqual(self._content(self.pack), before)
        self.assertFalse(copy.step_ids & self.pack.step_ids)
        self.assertNotEqual(copy.name, self.pack.name)

    def test_copy_points_to_its_own_concepts(self):
        step, concept = self.pack.step_ids[1], self.pack.concept_ids
        step.included_concept_id = concept
        copy = self.pack.copy()
        self.assertEqual(copy.step_ids[1].included_concept_id, copy.concept_ids)
        self.assertEqual(step.included_concept_id, concept)
        with self.assertRaises(ValidationError):
            copy.step_ids[1].included_concept_id = concept

    @mute_logger('odoo.sql_db')
    def test_repeated_product_is_rejected(self):
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.pack.step_ids[2].line_ids = [
                (0, 0, {'product_tmpl_id': self.env.ref('selector_packs.plato_nature').id})]
            self.pack.flush()

    @mute_logger('odoo.sql_db')
    def test_repeated_step_is_rejected(self):
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.pack.step_ids = [(0, 0, {'step_id': self.pack.step_ids[0].step_id.id})]
            self.pack.flush()

    def test_only_sale_managers_can_edit(self):
        salesman = create_user(self.env, 'hg_comercial', 'sales_team.group_sale_salesman')
        manager = create_user(self.env, 'hg_responsable', 'sales_team.group_sale_manager')
        self.assertTrue(self.pack.with_user(salesman).name)
        for record in (self.pack, self.pack.step_ids[0], self.pack.concept_ids):
            with self.assertRaises(AccessError):
                record.with_user(salesman).write({'sequence': 5})
            record.with_user(manager).write({'sequence': 5})
        with self.assertRaises(AccessError):
            self.pack.step_ids.line_ids.with_user(salesman).unlink()
        self.pack.with_user(manager).copy()

    def test_deleting_a_pack_deletes_its_content_but_not_products(self):
        steps, lines = self.pack.step_ids, self.pack.step_ids.line_ids
        products = lines.product_tmpl_id
        self.pack.unlink()
        self.assertFalse(steps.exists() | self.env['hg.pack.step'])
        self.assertFalse(lines.exists())
        self.assertEqual(products.exists(), products)
