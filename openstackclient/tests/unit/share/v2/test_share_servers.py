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

from unittest import mock

from osc_lib import exceptions

from openstackclient.share.v2 import share_servers
from openstackclient.tests.unit.identity.v3 import fakes as identity_fakes
from openstackclient.tests.unit.share.v2 import fakes as share_fakes
from openstackclient.tests.unit import utils as test_utils


class TestShareServer(share_fakes.TestShare):
    def setUp(self):
        super().setUp()

        self.share_servers_mock = self.share_client.share_servers
        self.share_servers_mock.reset_mock()

        self.share_networks_mock = self.share_client.share_networks
        self.share_networks_mock.reset_mock()

        self.projects_mock = self.identity_client.projects
        self.projects_mock.reset_mock()


class TestDeleteShareServer(TestShareServer):
    def setUp(self):
        super().setUp()

        self.share_servers = share_fakes.FakeShareServer.create_share_servers()
        self.share_servers_mock.get.return_value = self.share_servers[0]
        self.cmd = share_servers.DeleteShareServer(self.app, None)

    def test_delete_missing_args(self):
        arglist = []
        verifylist = []

        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_delete_single(self):
        arglist = [self.share_servers[0].id]
        verifylist = [('share_servers', [self.share_servers[0].id])]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_servers_mock.delete.assert_called_once_with(
            self.share_servers[0]
        )
        self.assertIsNone(result)

    def test_delete_multiple(self):
        arglist = [
            self.share_servers[0].id,
            self.share_servers[1].id,
        ]
        verifylist = [
            (
                'share_servers',
                [
                    self.share_servers[0].id,
                    self.share_servers[1].id,
                ],
            ),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.assertEqual(2, self.share_servers_mock.delete.call_count)
        self.assertIsNone(result)

    def test_delete_exception(self):
        arglist = [self.share_servers[0].id]
        verifylist = [('share_servers', [self.share_servers[0].id])]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.share_servers_mock.delete.side_effect = exceptions.CommandError()
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_delete_with_wait(self):
        arglist = [
            self.share_servers[0].id,
            '--wait',
        ]
        verifylist = [
            ('share_servers', [self.share_servers[0].id]),
            ('wait', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        with mock.patch(
            'osc_lib.utils.wait_for_delete', return_value=True
        ) as mock_wait:
            result = self.cmd.take_action(parsed_args)

        self.share_servers_mock.delete.assert_called_once_with(
            self.share_servers[0]
        )
        mock_wait.assert_called_once_with(
            manager=self.share_servers_mock,
            res_id=self.share_servers[0].id,
        )
        self.assertIsNone(result)

    def test_delete_wait_failure(self):
        """Test --wait when wait_for_delete returns False."""
        arglist = [
            self.share_servers[0].id,
            '--wait',
        ]
        verifylist = [
            ('share_servers', [self.share_servers[0].id]),
            ('wait', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        with mock.patch('osc_lib.utils.wait_for_delete', return_value=False):
            self.assertRaises(
                exceptions.CommandError, self.cmd.take_action, parsed_args
            )


class TestShowShareServer(TestShareServer):
    def setUp(self):
        super().setUp()

        self.share_server = share_fakes.FakeShareServer.create_one_server()
        self.share_servers_mock.get.return_value = self.share_server
        self.cmd = share_servers.ShowShareServer(self.app, None)

    def test_show_missing_args(self):
        arglist = []
        verifylist = []

        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_show(self):
        arglist = [self.share_server.id]
        verifylist = [('share_server', self.share_server.id)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        self.share_servers_mock.get.assert_called_once_with(
            self.share_server.id
        )
        self.assertIn('id', columns)
        self.assertIn('status', columns)

    def test_show_backend_details_excluded(self):
        self.share_server._info['backend_details'] = {'key': 'value'}

        arglist = [self.share_server.id]
        verifylist = [('share_server', self.share_server.id)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        self.assertNotIn('backend_details', columns)


class TestListShareServer(TestShareServer):
    columns = [
        'ID',
        'Host',
        'Status',
        'Share Network ID',
        'Project ID',
    ]

    def setUp(self):
        super().setUp()

        self.share_servers = share_fakes.FakeShareServer.create_share_servers()
        self.share_servers_mock.list.return_value = self.share_servers
        self.cmd = share_servers.ListShareServer(self.app, None)

    def test_list_no_args(self):
        arglist = []
        verifylist = []

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        self.share_servers_mock.list.assert_called_once_with(
            search_opts={
                'status': None,
                'host': None,
                'project_id': None,
            }
        )
        self.assertEqual(self.columns, columns)

    def test_list_with_status_filter(self):
        arglist = ['--status', 'active']
        verifylist = [('status', 'active')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_servers_mock.list.call_args[1]['search_opts']
        self.assertEqual('active', call_args['status'])

    def test_list_with_host_filter(self):
        arglist = ['--host', 'myhost@backend']
        verifylist = [('host', 'myhost@backend')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_servers_mock.list.call_args[1]['search_opts']
        self.assertEqual('myhost@backend', call_args['host'])

    def test_list_with_share_network_filter(self):
        fake_sn = share_fakes.FakeShareNetwork.create_one_share_network()
        self.share_networks_mock.get.return_value = fake_sn

        arglist = ['--share-network', fake_sn.id]
        verifylist = [('share_network', fake_sn.id)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_servers_mock.list.call_args[1]['search_opts']
        self.assertEqual(fake_sn.id, call_args['share_network'])

    def test_list_with_project_filter(self):
        project = identity_fakes.FakeProject.create_one_project()
        self.projects_mock.get.return_value = project

        arglist = ['--project', project.id]
        verifylist = [('project', project.id)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_servers_mock.list.call_args[1]['search_opts']
        self.assertEqual(project.id, call_args['project_id'])

    def test_list_with_share_network_subnet_filter(self):
        self.set_share_api_version('2.51')

        arglist = ['--share-network-subnet', 'fake-subnet-id']
        verifylist = [('share_network_subnet', 'fake-subnet-id')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_servers_mock.list.call_args[1]['search_opts']
        self.assertEqual(
            'fake-subnet-id', call_args['share_network_subnet_id']
        )

    def test_list_share_network_subnet_before_min_microversion(self):
        self.set_share_api_version('2.50')

        arglist = ['--share-network-subnet', 'fake-subnet-id']
        verifylist = [('share_network_subnet', 'fake-subnet-id')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_list_with_source_share_server_id_filter(self):
        self.set_share_api_version('2.57')

        arglist = ['--source-share-server-id', 'fake-source-id']
        verifylist = [('source_share_server_id', 'fake-source-id')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_servers_mock.list.call_args[1]['search_opts']
        self.assertEqual('fake-source-id', call_args['source_share_server_id'])

    def test_list_source_share_server_id_before_min_microversion(self):
        self.set_share_api_version('2.56')

        arglist = ['--source-share-server-id', 'fake-source-id']
        verifylist = [('source_share_server_id', 'fake-source-id')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_list_with_identifier_filter(self):
        self.set_share_api_version('2.49')

        arglist = ['--identifier', 'fake-identifier']
        verifylist = [('identifier', 'fake-identifier')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_servers_mock.list.call_args[1]['search_opts']
        self.assertEqual('fake-identifier', call_args['identifier'])

    def test_list_identifier_before_min_microversion(self):
        self.set_share_api_version('2.48')

        arglist = ['--identifier', 'fake-identifier']
        verifylist = [('identifier', 'fake-identifier')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )
