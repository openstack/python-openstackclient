#   Licensed under the Apache License, Version 2.0 (the "License"); you may
#   not use this file except in compliance with the License. You may obtain
#   a copy of the License at
#
#        http://www.apache.org/licenses/LICENSE-2.0
#
#   Unless required by applicable law or agreed to in writing, software
#   distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#   WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#   License for the specific language governing permissions and limitations
#   under the License.

import uuid

from openstackclient.tests.functional import base


class ShareTypeTests(base.TestCase):
    """Functional tests for share type commands."""

    def _create_share_type(
        self, name=None, dhss='false', add_cleanup=True, extra_args=''
    ):
        name = name or uuid.uuid4().hex
        cmd_output = self.openstack(
            f'share type create {name} {dhss} {extra_args}',
            parse_output=True,
        )
        if add_cleanup:
            self.addCleanup(
                self.openstack,
                f'share type delete {cmd_output["id"]}',
            )
        return cmd_output

    def test_share_type_create(self):
        name = uuid.uuid4().hex
        cmd_output = self._create_share_type(name=name)

        self.assertEqual(name, cmd_output['name'])
        self.assertIsNotNone(cmd_output['id'])
        self.assertEqual('public', cmd_output['visibility'])

    def test_share_type_create_public(self):
        cmd_output = self._create_share_type(extra_args='--public true')

        self.assertEqual('public', cmd_output['visibility'])

    def test_share_type_create_private(self):
        cmd_output = self._create_share_type(extra_args='--public false')

        self.assertEqual('private', cmd_output['visibility'])

    def test_share_type_list(self):
        cmd_output = self._create_share_type()

        list_output = self.openstack('share type list', parse_output=True)
        ids = [t['ID'] for t in list_output]
        self.assertIn(cmd_output['id'], ids)

    def test_share_type_show(self):
        cmd_output = self._create_share_type()

        show_output = self.openstack(
            f'share type show {cmd_output["id"]}',
            parse_output=True,
        )
        self.assertEqual(cmd_output['id'], show_output['id'])
        self.assertEqual(cmd_output['name'], show_output['name'])

    def test_share_type_delete(self):
        cmd_output = self._create_share_type(add_cleanup=False)
        type_id = cmd_output['id']

        list_output = self.openstack('share type list', parse_output=True)
        self.assertIn(type_id, [t['ID'] for t in list_output])

        self.openstack(f'share type delete {type_id}')

        list_output_after = self.openstack(
            'share type list', parse_output=True
        )
        self.assertNotIn(type_id, [t['ID'] for t in list_output_after])

    def test_share_type_set_extra_specs(self):
        cmd_output = self._create_share_type()
        type_id = cmd_output['id']

        self.openstack(
            f'share type set {type_id} --extra-specs snapshot_support=True'
        )

        show_output = self.openstack(
            f'share type show {type_id}',
            parse_output=True,
        )
        self.assertIn(
            'snapshot_support',
            show_output.get('optional_extra_specs', ''),
        )

    def test_share_type_unset_extra_specs(self):
        cmd_output = self._create_share_type(
            extra_args='--extra-specs snapshot_support=True'
        )
        type_id = cmd_output['id']

        self.openstack(f'share type unset {type_id} snapshot_support')

        show_output = self.openstack(
            f'share type show {type_id}',
            parse_output=True,
        )
        self.assertNotIn(
            'snapshot_support',
            show_output.get('optional_extra_specs', ''),
        )
