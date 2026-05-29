# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

from unittest import mock

from openstackclient.tests.functional.share.v2 import common
from openstackclient.tests.unit import utils


class TestShareFunctionalHelpers(utils.TestCase):
    def setUp(self):
        super().setUp()
        self.case = common.ShareTestCase()
        patcher = mock.patch.object(self.case, 'openstack')
        self.cli = patcher.start()
        self.addCleanup(patcher.stop)

    def test_create_share_waits_and_refreshes(self):
        self.cli.side_effect = [
            {'id': 'share-id', 'status': 'creating'},
            {
                'id': 'share-id',
                'status': 'available',
                'share_server_id': 'server-id',
            },
        ]
        with mock.patch.object(self.case, 'wait_for_status') as wait:
            share = self.case.create_share(name='test-share')
        wait.assert_called_once_with('share', 'share-id')
        self.assertNotIn('--wait', self.cli.call_args_list[0].args[0])
        self.assertEqual('server-id', share['share_server_id'])
        self.assertEqual('available', share['status'])

    def test_create_share_without_wait(self):
        self.cli.return_value = {'id': 'share-id', 'status': 'creating'}
        with mock.patch.object(self.case, 'wait_for_status') as wait:
            share = self.case.create_share(name='test-share', wait=False)
        wait.assert_not_called()
        self.cli.assert_called_once_with(
            'share create NFS 1 --name test-share', parse_output=True
        )
        self.assertEqual('creating', share['status'])

    def test_create_share_cleanup_survives_wait_failure(self):
        self.cli.return_value = {'id': 'share-id', 'status': 'creating'}
        with mock.patch.object(
            self.case, 'wait_for_status', side_effect=AssertionError('error')
        ):
            self.assertRaises(AssertionError, self.case.create_share)
        self.case.doCleanups()
        self.cli.assert_called_with('share delete share-id --wait')

    def test_wait_for_status_rejects_error(self):
        self.cli.return_value = {'status': 'error'}
        with mock.patch.object(common.time, 'sleep') as sleep:
            self.assertRaises(
                AssertionError, self.case.wait_for_status, 'share', 'share-id'
            )
        sleep.assert_not_called()

    def test_create_share_network_with_neutron_ids(self):
        self.cli.return_value = {'id': 'share-network-id'}
        self.case.create_share_network(
            name='test-network',
            neutron_net_id='net-id',
            neutron_subnet_id='subnet-id',
        )
        self.cli.assert_called_once_with(
            'share network create --name test-network '
            '--neutron-net-id net-id --neutron-subnet-id subnet-id',
            parse_output=True,
        )

    def _create_share_server(self, status):
        self.cli.side_effect = [
            {'id': 'net-id'},
            {'id': 'subnet-id'},
            {'id': 'server-id', 'status': status},
        ]
        with (
            mock.patch.object(
                self.case, 'create_share_type', return_value={'id': 'type-id'}
            ),
            mock.patch.object(
                self.case,
                'create_share_network',
                return_value={'id': 'share-network-id'},
            ) as network,
            mock.patch.object(
                self.case,
                'create_share',
                return_value={
                    'id': 'share-id',
                    'status': 'available',
                    'share_server_id': 'server-id',
                },
            ) as share,
        ):
            server = self.case.create_share_server()
        network.assert_called_once_with(
            neutron_net_id='net-id', neutron_subnet_id='subnet-id'
        )
        share.assert_called_once_with(
            share_type='type-id', share_network='share-network-id'
        )
        self.cli.assert_called_with(
            'share server show server-id', parse_output=True
        )
        return server

    def test_create_share_server_selects_own_server(self):
        server = self._create_share_server('active')
        self.assertEqual('server-id', server['id'])
        self.assertEqual('active', server['status'])

    def test_create_share_server_rejects_error(self):
        self.assertRaises(AssertionError, self._create_share_server, 'error')

    def test_create_share_server_cleanup_order(self):
        available_share = {
            'id': 'share-id',
            'status': 'available',
            'share_server_id': 'server-id',
        }
        self.cli.side_effect = [
            {'id': 'net-id'},
            {'id': 'subnet-id'},
            {'id': 'type-id'},
            {'id': 'share-network-id'},
            {'id': 'share-id', 'status': 'creating'},
            available_share,
            available_share,
            {'id': 'server-id', 'status': 'active'},
            '',  # share delete
            [{'ID': 'server-id'}],  # servers retained on the network
            '',  # share server delete
            '',  # share network delete
            '',  # share type delete
            '',  # subnet delete
            '',  # network delete
        ]

        self.case.create_share_server()
        self.assertTrue(self.case.doCleanups())

        deletes = [
            call.args[0]
            for call in self.cli.call_args_list
            if ' delete ' in call.args[0]
        ]
        self.assertEqual(
            [
                'share delete share-id --wait',
                'share server delete server-id --wait',
                'share network delete share-network-id',
                'share type delete type-id',
                'subnet delete subnet-id',
                'network delete net-id',
            ],
            deletes,
        )

    def test_delete_share_servers_scoped_to_network(self):
        self.cli.side_effect = [[{'ID': 'server-id'}], '']
        self.case._delete_share_servers('share-network-id')
        self.assertEqual(
            [
                mock.call(
                    'share server list --share-network share-network-id',
                    parse_output=True,
                ),
                mock.call('share server delete server-id --wait'),
            ],
            self.cli.call_args_list,
        )

    def test_delete_share_servers_already_removed(self):
        self.cli.return_value = []
        self.case._delete_share_servers('share-network-id')
        self.cli.assert_called_once_with(
            'share server list --share-network share-network-id',
            parse_output=True,
        )
