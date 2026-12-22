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

from manilaclient import api_versions

from osc_lib.cli import format_columns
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


class TestAdoptShareServer(TestShareServer):
    def setUp(self):
        super().setUp()
        self.set_share_api_version('2.51')

        self.share_network = (
            share_fakes.FakeShareNetwork.create_one_share_network()
        )
        self.share_networks_mock.get.return_value = self.share_network

        self.share_network_subnet = (
            share_fakes.FakeShareNetworkSubnet.create_one_share_subnet()
        )
        self.share_network_subnets_mock = (
            self.share_client.share_network_subnets
        )
        self.share_network_subnets_mock.reset_mock()
        self.share_network_subnets_mock.get.return_value = (
            self.share_network_subnet
        )

        self.share_server = share_fakes.FakeShareServer.create_one_server()
        self.share_servers_mock.manage.return_value = self.share_server
        self.share_servers_mock.get.return_value = self.share_server

        self.cmd = share_servers.AdoptShareServer(self.app, None)

    def test_adopt_missing_args(self):
        arglist = []
        verifylist = []

        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_adopt(self):
        arglist = [
            'myhost@backend',
            self.share_network.id,
            'fake-identifier',
        ]
        verifylist = [
            ('host', 'myhost@backend'),
            ('share_network', self.share_network.id),
            ('identifier', 'fake-identifier'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        self.share_servers_mock.manage.assert_called_once_with(
            host='myhost@backend',
            share_network_id=self.share_network.id,
            identifier='fake-identifier',
            driver_options={},
            share_network_subnet_id=None,
        )
        self.assertIn('id', columns)

    def test_adopt_before_subnet_microversion(self):
        for version in ('2.49', '2.50'):
            with self.subTest(api_version=version):
                self.share_client.api_version = api_versions.APIVersion(
                    version
                )
                self.share_servers_mock.reset_mock()
                parsed_args = self.check_parser(
                    self.cmd,
                    [
                        'myhost@backend',
                        self.share_network.id,
                        'fake-identifier',
                    ],
                    [],
                )

                columns, _data = self.cmd.take_action(parsed_args)

                self.share_servers_mock.manage.assert_called_once_with(
                    host='myhost@backend',
                    share_network_id=self.share_network.id,
                    identifier='fake-identifier',
                    driver_options={},
                )
                self.assertIn('id', columns)

    def test_adopt_with_driver_options(self):
        arglist = [
            'myhost@backend',
            self.share_network.id,
            'fake-identifier',
            '--driver-options',
            'key1=value1',
        ]
        verifylist = [
            ('host', 'myhost@backend'),
            ('share_network', self.share_network.id),
            ('identifier', 'fake-identifier'),
            ('driver_options', {'key1': 'value1'}),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        call_kwargs = self.share_servers_mock.manage.call_args[1]
        self.assertEqual({'key1': 'value1'}, call_kwargs['driver_options'])

    def test_adopt_with_subnet_supported_microversion(self):
        self.share_client.api_version = api_versions.APIVersion("2.51")

        arglist = [
            'myhost@backend',
            self.share_network.id,
            'fake-identifier',
            '--share-network-subnet',
            self.share_network_subnet.id,
        ]
        verifylist = [
            ('share_network_subnet', self.share_network_subnet.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        call_kwargs = self.share_servers_mock.manage.call_args[1]
        self.assertEqual(
            self.share_network_subnet.id,
            call_kwargs['share_network_subnet_id'],
        )

    def test_adopt_subnet_not_supported_microversion(self):
        self.share_client.api_version = api_versions.APIVersion("2.50")

        arglist = [
            'myhost@backend',
            self.share_network.id,
            'fake-identifier',
            '--share-network-subnet',
            self.share_network_subnet.id,
        ]
        verifylist = [
            ('share_network_subnet', self.share_network_subnet.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_adopt_with_wait(self):
        arglist = [
            'myhost@backend',
            self.share_network.id,
            'fake-identifier',
            '--wait',
        ]
        verifylist = [('wait', True)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        with mock.patch(
            'osc_lib.utils.wait_for_status', return_value=True
        ) as mock_wait:
            columns, _data = self.cmd.take_action(parsed_args)

        mock_wait.assert_called_once_with(
            status_f=self.share_servers_mock.get,
            res_id=self.share_server.id,
            success_status=['active'],
            error_status=['manage_error', 'error'],
        )
        self.share_servers_mock.get.assert_called_once_with(
            self.share_server.id
        )
        self.assertIn('id', columns)

    def test_adopt_with_wait_error(self):
        arglist = [
            'myhost@backend',
            self.share_network.id,
            'fake-identifier',
            '--wait',
        ]
        verifylist = [('wait', True)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        with mock.patch('osc_lib.utils.wait_for_status', return_value=False):
            self.assertRaisesRegex(
                exceptions.CommandError,
                'Share server adoption failed',
                self.cmd.take_action,
                parsed_args,
            )

        self.share_servers_mock.get.assert_not_called()

    def test_adopt_backend_details_excluded(self):
        self.share_server._info['backend_details'] = {'key': 'value'}

        arglist = [
            'myhost@backend',
            self.share_network.id,
            'fake-identifier',
        ]
        verifylist = []

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        self.assertNotIn('backend_details', columns)


class TestAbandonShareServer(TestShareServer):
    def setUp(self):
        super().setUp()

        self.share_servers = share_fakes.FakeShareServer.create_share_servers()
        self.share_servers_mock.get.return_value = self.share_servers[0]
        self.cmd = share_servers.AbandonShareServer(self.app, None)

    def test_abandon_missing_args(self):
        arglist = []
        verifylist = []

        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_abandon_single(self):
        arglist = [self.share_servers[0].id]
        verifylist = [('share_server', [self.share_servers[0].id])]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_servers_mock.unmanage.assert_called_once_with(
            self.share_servers[0]
        )
        self.assertIsNone(result)

    def test_abandon_multiple(self):
        self.share_servers_mock.get.side_effect = self.share_servers
        arglist = [
            self.share_servers[0].id,
            self.share_servers[1].id,
        ]
        verifylist = [
            (
                'share_server',
                [self.share_servers[0].id, self.share_servers[1].id],
            ),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.assertEqual(
            [mock.call(server) for server in self.share_servers],
            self.share_servers_mock.unmanage.call_args_list,
        )
        self.assertIsNone(result)

    def test_abandon_partial_failure(self):
        self.share_servers_mock.get.side_effect = self.share_servers
        self.share_servers_mock.unmanage.side_effect = [
            exceptions.CommandError('abandon failed'),
            None,
        ]
        parsed_args = self.check_parser(
            self.cmd, [server.id for server in self.share_servers], []
        )

        self.assertRaisesRegex(
            exceptions.CommandError,
            'Failed to abandon 1 of 2 servers',
            self.cmd.take_action,
            parsed_args,
        )

        self.assertEqual(
            [mock.call(server) for server in self.share_servers],
            self.share_servers_mock.unmanage.call_args_list,
        )

    def test_abandon_with_force(self):
        arglist = [self.share_servers[0].id, '--force']
        verifylist = [
            ('share_server', [self.share_servers[0].id]),
            ('force', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.share_servers_mock.unmanage.assert_called_once_with(
            self.share_servers[0], force=True
        )

    def test_abandon_exception(self):
        arglist = [self.share_servers[0].id]
        verifylist = [('share_server', [self.share_servers[0].id])]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.share_servers_mock.unmanage.side_effect = Exception()
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_abandon_with_wait(self):
        arglist = [self.share_servers[0].id, '--wait']
        verifylist = [
            ('share_server', [self.share_servers[0].id]),
            ('wait', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        with mock.patch(
            'osc_lib.utils.wait_for_delete', return_value=True
        ) as mock_wait:
            result = self.cmd.take_action(parsed_args)

        mock_wait.assert_called_once_with(
            manager=self.share_servers_mock,
            res_id=self.share_servers[0].id,
        )
        self.assertIsNone(result)

    def test_abandon_wait_failure(self):
        arglist = [self.share_servers[0].id, '--wait']
        verifylist = [
            ('share_server', [self.share_servers[0].id]),
            ('wait', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        with mock.patch('osc_lib.utils.wait_for_delete', return_value=False):
            self.assertRaises(
                exceptions.CommandError, self.cmd.take_action, parsed_args
            )


class TestSetShareServer(TestShareServer):
    def setUp(self):
        super().setUp()

        self.share_server = share_fakes.FakeShareServer.create_one_server()
        self.share_servers_mock.get.return_value = self.share_server
        self.cmd = share_servers.SetShareServer(self.app, None)

    def test_set_missing_args(self):
        arglist = []
        verifylist = []

        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_set_without_properties(self):
        parsed_args = self.check_parser(self.cmd, [self.share_server.id], [])

        self.assertRaisesRegex(
            exceptions.CommandError,
            'A status or a task state should be provided',
            self.cmd.take_action,
            parsed_args,
        )

        self.share_servers_mock.get.assert_not_called()
        self.share_servers_mock.reset_state.assert_not_called()
        self.share_servers_mock.reset_task_state.assert_not_called()

    def test_set_status_and_task_state(self):
        self.share_client.api_version = api_versions.APIVersion('2.57')
        parsed_args = self.check_parser(
            self.cmd,
            [
                self.share_server.id,
                '--status',
                'error',
                '--task-state',
                'migration_error',
            ],
            [],
        )

        self.cmd.take_action(parsed_args)

        self.share_servers_mock.reset_state.assert_called_once_with(
            self.share_server, 'error'
        )
        self.share_servers_mock.reset_task_state.assert_called_once_with(
            self.share_server, 'migration_error'
        )

    def test_set_status_and_task_state_unsupported_microversion(self):
        self.share_client.api_version = api_versions.APIVersion('2.56')
        parsed_args = self.check_parser(
            self.cmd,
            [
                self.share_server.id,
                '--status',
                'error',
                '--task-state',
                'migration_error',
            ],
            [],
        )

        self.assertRaisesRegex(
            exceptions.CommandError,
            'only available with manila API version >= 2.57',
            self.cmd.take_action,
            parsed_args,
        )

        self.share_servers_mock.get.assert_not_called()
        self.share_servers_mock.reset_state.assert_not_called()
        self.share_servers_mock.reset_task_state.assert_not_called()

    def test_set_status(self):
        arglist = [self.share_server.id, '--status', 'active']
        verifylist = [
            ('share_server', self.share_server.id),
            ('status', 'active'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_servers_mock.reset_state.assert_called_once_with(
            self.share_server, 'active'
        )
        self.assertIsNone(result)

    def test_set_status_without_task_state(self):
        for version in ('2.56', '2.57'):
            with self.subTest(api_version=version):
                self.share_client.api_version = api_versions.APIVersion(
                    version
                )
                self.share_servers_mock.reset_mock()
                parsed_args = self.check_parser(
                    self.cmd,
                    [self.share_server.id, '--status', 'error'],
                    [('task_state', None)],
                )

                self.cmd.take_action(parsed_args)

                self.share_servers_mock.reset_state.assert_called_once_with(
                    self.share_server, 'error'
                )
                self.share_servers_mock.reset_task_state.assert_not_called()

    def test_set_status_exception(self):
        arglist = [self.share_server.id, '--status', 'active']
        verifylist = [
            ('share_server', self.share_server.id),
            ('status', 'active'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.share_servers_mock.reset_state.side_effect = Exception()
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_set_task_state(self):
        self.share_client.api_version = api_versions.APIVersion("2.57")

        arglist = [
            self.share_server.id,
            '--task-state',
            'migration_starting',
        ]
        verifylist = [
            ('share_server', self.share_server.id),
            ('task_state', 'migration_starting'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.share_servers_mock.reset_task_state.assert_called_once_with(
            self.share_server, 'migration_starting'
        )
        self.share_servers_mock.reset_state.assert_not_called()

    def test_set_task_state_without_value(self):
        self.share_client.api_version = api_versions.APIVersion('2.57')
        parsed_args = self.check_parser(
            self.cmd, [self.share_server.id, '--task-state'], []
        )

        self.cmd.take_action(parsed_args)

        self.share_servers_mock.reset_task_state.assert_called_once_with(
            self.share_server, None
        )
        self.share_servers_mock.reset_state.assert_not_called()

    def test_set_task_state_without_value_unsupported_microversion(self):
        self.share_client.api_version = api_versions.APIVersion('2.56')
        parsed_args = self.check_parser(
            self.cmd, [self.share_server.id, '--task-state'], []
        )

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

        self.share_servers_mock.reset_task_state.assert_not_called()

    def test_set_task_state_none_string(self):
        self.share_client.api_version = api_versions.APIVersion("2.57")

        arglist = [self.share_server.id, '--task-state', 'none']
        verifylist = [
            ('share_server', self.share_server.id),
            ('task_state', 'none'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.share_servers_mock.reset_task_state.assert_called_once_with(
            self.share_server, None
        )
        self.share_servers_mock.reset_state.assert_not_called()

    def test_set_task_state_unsupported_microversion(self):
        self.share_client.api_version = api_versions.APIVersion("2.56")

        arglist = [
            self.share_server.id,
            '--task-state',
            'migration_starting',
        ]
        verifylist = [
            ('share_server', self.share_server.id),
            ('task_state', 'migration_starting'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )


class TestShareServerMigrationActions(TestShareServer):
    def setUp(self):
        super().setUp()
        self.set_share_api_version('2.57')
        self.share_server = share_fakes.FakeShareServer.create_one_server(
            methods={'migration_cancel': None, 'migration_complete': None}
        )
        self.share_servers_mock.get.return_value = self.share_server

    def test_actions(self):
        for command_class, method in (
            (share_servers.ShareServerMigrationCancel, 'migration_cancel'),
            (share_servers.ShareServerMigrationComplete, 'migration_complete'),
        ):
            with self.subTest(method=method):
                cmd = command_class(self.app, None)
                parsed_args = self.check_parser(
                    cmd,
                    [self.share_server.id],
                    [('share_server', self.share_server.id)],
                )
                self.assertIsNone(cmd.take_action(parsed_args))
                getattr(self.share_server, method).assert_called_once_with()

    def test_unsupported_microversion(self):
        self.set_share_api_version('2.56')
        for command_class in (
            share_servers.ShareServerMigrationCancel,
            share_servers.ShareServerMigrationComplete,
            share_servers.ShareServerMigrationShow,
        ):
            with self.subTest(command=command_class):
                cmd = command_class(self.app, None)
                parsed_args = self.check_parser(
                    cmd, [self.share_server.id], []
                )
                self.assertRaisesRegex(
                    exceptions.CommandError,
                    '2.57',
                    cmd.take_action,
                    parsed_args,
                )
        self.share_servers_mock.get.assert_not_called()
        self.share_servers_mock.migration_get_progress.assert_not_called()
        self.share_server.migration_cancel.assert_not_called()
        self.share_server.migration_complete.assert_not_called()

    def test_missing_args(self):
        for command_class in (
            share_servers.ShareServerMigrationCancel,
            share_servers.ShareServerMigrationComplete,
            share_servers.ShareServerMigrationShow,
            share_servers.ShareServerMigrationStart,
        ):
            with self.subTest(command=command_class):
                cmd = command_class(self.app, None)
                self.assertRaises(
                    test_utils.ParserException,
                    self.check_parser,
                    cmd,
                    [],
                    [],
                )

    def test_show(self):
        cmd = share_servers.ShareServerMigrationShow(self.app, None)
        progress = {
            'total_progress': 100,
            'task_state': 'migration_success',
            'destination_share_server_id': 'destination-id',
        }
        self.share_servers_mock.migration_get_progress.return_value = progress
        # A completed migration can have a deleted source server.
        self.share_servers_mock.get.side_effect = exceptions.NotFound(404)
        parsed_args = self.check_parser(cmd, [self.share_server.id], [])
        columns, data = cmd.take_action(parsed_args)
        self.assertEqual(progress, dict(zip(columns, data)))
        self.share_servers_mock.migration_get_progress.assert_called_once_with(
            self.share_server.id
        )
        self.share_servers_mock.get.assert_not_called()


class TestShareServerMigrationStart(TestShareServer):
    def setUp(self):
        super().setUp()
        self.set_share_api_version('2.57')
        self.share_server = share_fakes.FakeShareServer.create_one_server(
            methods={'migration_start': None, 'migration_check': None}
        )
        self.share_servers_mock.get.return_value = self.share_server
        self.share_network = (
            share_fakes.FakeShareNetwork.create_one_share_network()
        )
        self.share_networks_mock.get.return_value = self.share_network
        self.cmd = share_servers.ShareServerMigrationStart(self.app, None)
        self.args = [
            self.share_server.id,
            'host@backend',
            '--preserve-snapshots',
            'True',
            '--writable',
            'True',
            '--nondisruptive',
            'False',
        ]

    def test_start(self):
        parsed_args = self.check_parser(self.cmd, self.args, [])
        self.assertEqual(((), ()), self.cmd.take_action(parsed_args))
        self.share_server.migration_start.assert_called_once_with(
            'host@backend', 'True', 'False', 'True', None
        )
        self.share_server.migration_check.assert_not_called()
        self.share_networks_mock.get.assert_not_called()

    def test_start_with_new_share_network(self):
        parsed_args = self.check_parser(
            self.cmd,
            [*self.args, '--new-share-network', self.share_network.name],
            [('new_share_network', self.share_network.name)],
        )
        self.assertEqual(((), ()), self.cmd.take_action(parsed_args))
        self.share_networks_mock.get.assert_called_once_with(
            self.share_network.name
        )
        self.share_server.migration_start.assert_called_once_with(
            'host@backend', 'True', 'False', 'True', self.share_network.id
        )

    def test_check_only(self):
        result = {
            'compatible': False,
            'requested_capabilities': {'writable': 'True'},
            'supported_capabilities': {'writable': False},
        }
        self.share_server.migration_check.return_value = result
        parsed_args = self.check_parser(
            self.cmd,
            [
                *self.args,
                '--check-only',
                '--new-share-network',
                self.share_network.id,
            ],
            [('check_only', True)],
        )
        columns, data = self.cmd.take_action(parsed_args)
        info = dict(zip(columns, data))
        self.assertFalse(info['compatible'])
        for key in ('requested_capabilities', 'supported_capabilities'):
            self.assertIsInstance(info[key], format_columns.DictColumn)
            self.assertEqual(result[key], info[key].machine_readable())
        self.share_server.migration_check.assert_called_once_with(
            'host@backend', 'True', 'False', 'True', self.share_network.id
        )
        self.share_server.migration_start.assert_not_called()
        # Formatting must not modify the client's response.
        self.assertIsInstance(result['requested_capabilities'], dict)

    def test_check_only_empty_result(self):
        self.share_server.migration_check.return_value = {}
        parsed_args = self.check_parser(
            self.cmd, [*self.args, '--check-only'], []
        )
        self.assertEqual(((), ()), self.cmd.take_action(parsed_args))
        self.share_server.migration_check.assert_called_once_with(
            'host@backend', 'True', 'False', 'True', None
        )
        self.share_server.migration_start.assert_not_called()

    def test_unsupported_microversion(self):
        self.set_share_api_version('2.56')
        parsed_args = self.check_parser(self.cmd, self.args, [])
        self.assertRaisesRegex(
            exceptions.CommandError,
            '2.57',
            self.cmd.take_action,
            parsed_args,
        )
        self.share_servers_mock.get.assert_not_called()
        self.share_networks_mock.get.assert_not_called()
        self.share_server.migration_start.assert_not_called()
        self.share_server.migration_check.assert_not_called()

    def test_required_options(self):
        for option in (
            '--preserve-snapshots',
            '--writable',
            '--nondisruptive',
        ):
            with self.subTest(option=option):
                args = list(self.args)
                index = args.index(option)
                del args[index : index + 2]
                self.assertRaises(
                    test_utils.ParserException,
                    self.check_parser,
                    self.cmd,
                    args,
                    [],
                )

    def test_invalid_boolean(self):
        for option in (
            '--preserve-snapshots',
            '--writable',
            '--nondisruptive',
        ):
            with self.subTest(option=option):
                args = list(self.args)
                args[args.index(option) + 1] = 'invalid'
                self.assertRaises(
                    test_utils.ParserException,
                    self.check_parser,
                    self.cmd,
                    args,
                    [],
                )
