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

from openstackclient.tests.functional.share.v2 import common


class ShareNetworkTests(common.ShareTestCase):
    """Functional tests for share network commands."""

    def test_share_network_create(self):
        name = uuid.uuid4().hex
        share_network = self.create_share_network(name=name)

        self.assertEqual(name, share_network['name'])
        self.assertIsNotNone(share_network['id'])

        share_network_list = self.openstack(
            'share network list', parse_output=True
        )
        ids = [n['ID'] for n in share_network_list]
        self.assertIn(share_network['id'], ids)

    def test_share_network_list(self):
        share_network = self.create_share_network()

        share_network_list = self.openstack(
            'share network list', parse_output=True
        )
        self.assertIsInstance(share_network_list, list)
        self.assertTrue(len(share_network_list) > 0)

        ids = [n['ID'] for n in share_network_list]
        self.assertIn(share_network['id'], ids)

        # Look up the specific entry by ID rather than assuming position
        # 0, since concurrently running tests can create other share
        # networks and change list ordering.
        matching = [
            n for n in share_network_list if n['ID'] == share_network['id']
        ]
        self.assertEqual(1, len(matching))
        for col in ('ID', 'Name'):
            self.assertIn(col, matching[0])

    def test_share_network_show(self):
        share_network = self.create_share_network()

        share_network_show_output = self.openstack(
            f'share network show {share_network["id"]}',
            parse_output=True,
        )
        self.assertEqual(share_network['id'], share_network_show_output['id'])
        self.assertEqual(
            share_network['name'], share_network_show_output['name']
        )

    def test_share_network_delete(self):
        share_network = self.create_share_network(add_cleanup=False)
        network_id = share_network['id']

        share_network_list = self.openstack(
            'share network list', parse_output=True
        )
        self.assertIn(network_id, [n['ID'] for n in share_network_list])

        self.openstack(f'share network delete {network_id}')

        share_network_list_after = self.openstack(
            'share network list', parse_output=True
        )
        self.assertNotIn(
            network_id, [n['ID'] for n in share_network_list_after]
        )

    def test_share_network_set(self):
        share_network = self.create_share_network()
        network_id = share_network['id']
        new_name = uuid.uuid4().hex

        self.openstack(f'share network set {network_id} --name {new_name}')

        share_network_show_output = self.openstack(
            f'share network show {network_id}',
            parse_output=True,
        )
        self.assertEqual(new_name, share_network_show_output['name'])

    def test_share_network_unset(self):
        name = uuid.uuid4().hex
        share_network = self.create_share_network(name=name)
        network_id = share_network['id']

        self.openstack(f'share network unset {network_id} --name')

        share_network_show_output = self.openstack(
            f'share network show {network_id}',
            parse_output=True,
        )
        self.assertIsNone(share_network_show_output.get('name'))
