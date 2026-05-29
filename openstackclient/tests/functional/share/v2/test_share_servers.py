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

from openstackclient.tests.functional.share.v2 import common


class ShareServerTests(common.ShareTestCase):
    """Functional tests for share server commands.

    Share servers are created automatically by Manila when a share is
    provisioned on a DHSS=True share type. They are not user-creatable
    directly, so these tests provision a DHSS=True share type, share
    network, and share (via ``create_share_server``) to guarantee a
    share server exists to test against, rather than relying on one
    already being present in the environment.
    """

    def test_share_server_list(self):
        share_server = self.create_share_server()
        share_server_list = self.openstack(
            'share server list', parse_output=True
        )
        self.assertIsInstance(share_server_list, list)
        matching = [
            server
            for server in share_server_list
            if server['ID'] == share_server['id']
        ]
        self.assertEqual(1, len(matching))
        for col in ('ID', 'Host', 'Status', 'Share Network ID'):
            self.assertIn(col, matching[0])
        self.assertEqual('active', matching[0]['Status'])

    def test_share_server_show(self):
        share_server = self.create_share_server()
        share_server_show_output = self.openstack(
            f'share server show {share_server["id"]}',
            parse_output=True,
        )
        self.assertEqual(share_server['id'], share_server_show_output['id'])
        self.assertEqual('active', share_server_show_output['status'])
        self.assertIn('host', share_server_show_output)

    def test_share_server_list_with_filters(self):
        share_server = self.create_share_server()

        filtered_by_host = self.openstack(
            f'share server list --host {share_server["host"]}',
            parse_output=True,
        )
        self.assertIn(share_server['id'], [s['ID'] for s in filtered_by_host])
        for server in filtered_by_host:
            self.assertEqual(share_server['host'], server['Host'])

        filtered_by_status = self.openstack(
            f'share server list --status {share_server["status"]}',
            parse_output=True,
        )
        self.assertIn(
            share_server['id'], [s['ID'] for s in filtered_by_status]
        )
        for server in filtered_by_status:
            self.assertEqual('active', server['Status'])
