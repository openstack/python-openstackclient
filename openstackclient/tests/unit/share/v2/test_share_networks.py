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

from manilaclient import api_versions
from osc_lib import exceptions
from unittest import mock

from osc_lib import utils as oscutils

from openstackclient.share.v2 import share_networks
from openstackclient.tests.unit.share.v2 import fakes as share_fakes
from openstackclient.tests.unit import utils as test_utils


class TestShareNetwork(share_fakes.TestShare):
    def setUp(self):
        super().setUp()

        self.share_networks_mock = self.share_client.share_networks
        self.share_networks_mock.reset_mock()

        self.security_services_mock = self.share_client.security_services
        self.security_services_mock.reset_mock()

        self.set_share_api_version(api_versions.MAX_VERSION)


class TestListShareNetwork(TestShareNetwork):
    columns = ['ID', 'Name']

    def setUp(self):
        super().setUp()

        self.share_networks = (
            share_fakes.FakeShareNetwork.create_share_networks()
        )
        self.share_networks_mock.list.return_value = self.share_networks
        self.cmd = share_networks.ListShareNetwork(self.app, None)

        self.values = (
            oscutils.get_item_properties(s, self.columns)
            for s in self.share_networks
        )

    def test_list_no_args(self):
        arglist = []
        verifylist = []

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        self.share_networks_mock.list.assert_called_once_with(
            search_opts={
                'all_tenants': False,
                'project_id': None,
                'name': None,
                'created_since': None,
                'created_before': None,
                'neutron_net_id': None,
                'neutron_subnet_id': None,
                'network_type': None,
                'segmentation_id': None,
                'cidr': None,
                'ip_version': None,
                'security_service_id': None,
                'name~': None,
                'description~': None,
                'description': None,
            }
        )
        self.assertEqual(self.columns, columns)

    def test_list_with_name_filter(self):
        sn = self.share_networks[0]
        arglist = ['--name', sn.name]
        verifylist = [('name', sn.name)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_networks_mock.list.call_args[1]['search_opts']
        self.assertEqual(sn.name, call_args['name'])

    def test_list_with_security_service_id_filter(self):
        service = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.return_value = service
        parsed_args = self.check_parser(
            self.cmd, ['--security-service', service.id], []
        )

        self.cmd.take_action(parsed_args)

        self.security_services_mock.get.assert_called_once_with(service.id)
        search_opts = self.share_networks_mock.list.call_args.kwargs[
            'search_opts'
        ]
        self.assertEqual(service.id, search_opts['security_service_id'])
        self.assertNotIn('security_service', search_opts)

    def test_list_with_security_service_name_filter(self):
        service = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.side_effect = Exception('not found')
        self.security_services_mock.find.return_value = service
        parsed_args = self.check_parser(
            self.cmd, ['--security-service', service.name], []
        )

        self.cmd.take_action(parsed_args)

        self.security_services_mock.find.assert_called_once_with(
            name=service.name
        )
        search_opts = self.share_networks_mock.list.call_args.kwargs[
            'search_opts'
        ]
        self.assertEqual(service.id, search_opts['security_service_id'])
        self.assertNotIn('security_service', search_opts)

    def test_list_with_ip_version_filter(self):
        arglist = ['--ip-version', '4']
        verifylist = [('ip_version', '4')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_networks_mock.list.call_args[1]['search_opts']
        self.assertEqual('4', call_args['ip_version'])

    def test_list_all_projects(self):
        arglist = ['--all-projects']
        verifylist = [('all_projects', True)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_networks_mock.list.call_args[1]['search_opts']
        self.assertTrue(call_args['all_tenants'])
        self.assertIn('Project ID', columns)

    def test_list_with_project(self):
        project = self.identity_client.projects.get.return_value
        project.id = 'test-project-id'

        arglist = ['--project', 'test-project-id']
        verifylist = [('project', 'test-project-id')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        call_args = self.share_networks_mock.list.call_args[1]['search_opts']
        self.assertEqual(project.id, call_args['project_id'])
        self.assertTrue(call_args['all_tenants'])

    def test_list_detail(self):
        arglist = ['--detail']
        verifylist = [('detail', True)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        self.assertIn('Status', columns)
        self.assertIn('Description', columns)

    def test_list_pattern_filter_old_microversion(self):
        self.set_share_api_version('2.35')

        arglist = ['--description', 'test']
        verifylist = [('description', 'test')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )


class TestShowShareNetwork(TestShareNetwork):
    def setUp(self):
        super().setUp()

        self.share_network = (
            share_fakes.FakeShareNetwork.create_one_share_network()
        )
        self.share_networks_mock.get.return_value = self.share_network
        self.security_services_mock.list.return_value = []

        self.cmd = share_networks.ShowShareNetwork(self.app, None)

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
        arglist = [self.share_network.id]
        verifylist = [('share_network', self.share_network.id)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        self.share_networks_mock.get.assert_called_once_with(
            self.share_network.id
        )
        self.assertIn('id', columns)
        self.assertIn('name', columns)

    def test_show_no_subnets_key(self):
        """Test show when share_network_subnets is missing from _info."""
        self.share_network._info.pop('share_network_subnets', None)

        arglist = [self.share_network.id]
        verifylist = [('share_network', self.share_network.id)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        self.share_networks_mock.get.assert_called_once_with(
            self.share_network.id
        )

    def test_show_non_table_formatter(self):
        """Test show with non-table formatter skips convert_dict_list."""
        arglist = [
            self.share_network.id,
            '-f',
            'json',
        ]
        verifylist = [('share_network', self.share_network.id)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        self.share_networks_mock.get.assert_called_once_with(
            self.share_network.id
        )


class TestCreateShareNetwork(TestShareNetwork):
    def setUp(self):
        super().setUp()

        self.share_network = (
            share_fakes.FakeShareNetwork.create_one_share_network()
        )
        self.share_networks_mock.create.return_value = self.share_network
        self.cmd = share_networks.CreateShareNetwork(self.app, None)

    def test_create_no_args(self):
        # Create with no args is valid (all optional)
        arglist = []
        verifylist = []

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        self.share_networks_mock.create.assert_called_once_with(
            name=None,
            description=None,
            neutron_net_id=None,
            neutron_subnet_id=None,
        )

    def test_create_with_name_and_description(self):
        arglist = [
            '--name',
            self.share_network.name,
            '--description',
            self.share_network.description,
        ]
        verifylist = [
            ('name', self.share_network.name),
            ('description', self.share_network.description),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        self.share_networks_mock.create.assert_called_once_with(
            name=self.share_network.name,
            description=self.share_network.description,
            neutron_net_id=None,
            neutron_subnet_id=None,
        )

    def test_create_with_availability_zone_old_microversion(self):
        self.set_share_api_version('2.50')

        arglist = ['--availability-zone', 'az1']
        verifylist = [('availability_zone', 'az1')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_create_neutron_net_not_found(self):
        neutron_client = mock.Mock()
        neutron_client.find_network.side_effect = Exception('not found')
        self.app.client_manager.network = neutron_client

        arglist = ['--neutron-net-id', 'bad-net-id']
        verifylist = [('neutron_net_id', 'bad-net-id')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_create_neutron_subnet_not_found(self):
        neutron_client = mock.Mock()
        neutron_client.find_network.return_value = mock.Mock(id='net-id')
        neutron_client.find_subnet.side_effect = Exception('not found')
        self.app.client_manager.network = neutron_client

        arglist = [
            '--neutron-net-id',
            'some-net-id',
            '--neutron-subnet-id',
            'bad-subnet-id',
        ]
        verifylist = [
            ('neutron_net_id', 'some-net-id'),
            ('neutron_subnet_id', 'bad-subnet-id'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_create_with_availability_zone(self):
        arglist = ['--availability-zone', 'az1']
        verifylist = [('availability_zone', 'az1')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        call_kwargs = self.share_networks_mock.create.call_args[1]
        self.assertEqual('az1', call_kwargs.get('availability_zone'))
        self.assertIn('id', columns)

    def test_create_no_subnets_in_response(self):
        """Test create when share_network_subnets missing from response."""
        fake_network = share_fakes.FakeShareNetwork.create_one_share_network()
        fake_network._info.pop('share_network_subnets', None)
        self.share_networks_mock.create.return_value = fake_network

        arglist = ['--name', 'test-net']
        verifylist = [('name', 'test-net')]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        _columns, _data = self.cmd.take_action(parsed_args)

        self.share_networks_mock.create.assert_called_once()


class TestDeleteShareNetwork(TestShareNetwork):
    def setUp(self):
        super().setUp()

        self.share_networks = (
            share_fakes.FakeShareNetwork.create_share_networks()
        )
        self.share_networks_mock.get.return_value = self.share_networks[0]

        self.cmd = share_networks.DeleteShareNetwork(self.app, None)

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
        arglist = [self.share_networks[0].id]
        verifylist = [('share_network', [self.share_networks[0].id])]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.delete.assert_called_once_with(
            self.share_networks[0]
        )
        self.assertIsNone(result)

    def test_delete_multiple(self):
        arglist = [
            self.share_networks[0].id,
            self.share_networks[1].id,
        ]
        verifylist = [
            (
                'share_network',
                [
                    self.share_networks[0].id,
                    self.share_networks[1].id,
                ],
            ),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.assertEqual(2, self.share_networks_mock.delete.call_count)
        self.assertIsNone(result)

    def test_delete_exception(self):
        arglist = [self.share_networks[0].id]
        verifylist = [('share_network', [self.share_networks[0].id])]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.share_networks_mock.delete.side_effect = exceptions.CommandError()
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_delete_with_wait(self):
        arglist = [
            self.share_networks[0].id,
            '--wait',
        ]
        verifylist = [
            ('share_network', [self.share_networks[0].id]),
            ('wait', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        with mock.patch(
            'osc_lib.utils.wait_for_delete', return_value=True
        ) as mock_wait:
            result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.delete.assert_called_once_with(
            self.share_networks[0]
        )
        mock_wait.assert_called_once_with(
            manager=self.share_networks_mock,
            res_id=self.share_networks[0].id,
        )
        self.assertIsNone(result)

    def test_delete_wait_failure(self):
        """Test delete --wait when wait_for_delete returns False."""
        arglist = [
            self.share_networks[0].id,
            '--wait',
        ]
        verifylist = [
            ('share_network', [self.share_networks[0].id]),
            ('wait', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        with mock.patch('osc_lib.utils.wait_for_delete', return_value=False):
            self.assertRaises(
                exceptions.CommandError, self.cmd.take_action, parsed_args
            )


class TestSetShareNetwork(TestShareNetwork):
    def setUp(self):
        super().setUp()

        self.share_network = (
            share_fakes.FakeShareNetwork.create_one_share_network()
        )
        self.share_networks_mock.get.return_value = self.share_network
        self.cmd = share_networks.SetShareNetwork(self.app, None)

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

    def test_set_name(self):
        arglist = [
            self.share_network.id,
            '--name',
            'new-name',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('name', 'new-name'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.update.assert_called_once_with(
            self.share_network, name='new-name'
        )
        self.assertIsNone(result)

    def test_set_name_old_microversion(self):
        self.set_share_api_version('2.62')
        parsed_args = self.check_parser(
            self.cmd, [self.share_network.id, '--name', 'new-name'], []
        )

        self.cmd.take_action(parsed_args)

        self.share_networks_mock.update.assert_called_once_with(
            self.share_network, name='new-name'
        )

    def test_set_description(self):
        arglist = [
            self.share_network.id,
            '--description',
            'new-description',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('description', 'new-description'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.update.assert_called_once_with(
            self.share_network, description='new-description'
        )
        self.assertIsNone(result)

    def test_set_status(self):
        arglist = [
            self.share_network.id,
            '--status',
            'active',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('status', 'active'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.reset_state.assert_called_once_with(
            self.share_network, 'active'
        )
        self.assertIsNone(result)

    def test_set_status_old_microversion(self):
        self.set_share_api_version('2.62')

        arglist = [
            self.share_network.id,
            '--status',
            'active',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('status', 'active'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_set_update_exception(self):
        arglist = [
            self.share_network.id,
            '--name',
            'new-name',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('name', 'new-name'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.share_networks_mock.update.side_effect = exceptions.CommandError()

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_set_add_security_service(self):
        fake_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.return_value = fake_ss

        arglist = [
            self.share_network.id,
            '--new-security-service',
            fake_ss.id,
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('new_security_service', fake_ss.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.add_security_service.assert_called_once_with(
            self.share_network, fake_ss
        )
        self.assertIsNone(result)

    def test_set_current_security_service_without_new_service(self):
        parsed_args = self.check_parser(
            self.cmd,
            [
                self.share_network.id,
                '--current-security-service',
                'current-service',
                '--name',
                'new-name',
                '--status',
                'active',
            ],
            [],
        )

        self.assertRaisesRegex(
            exceptions.CommandError,
            '--current-security-service requires --new-security-service',
            self.cmd.take_action,
            parsed_args,
        )

        self.share_networks_mock.update.assert_not_called()
        self.share_networks_mock.reset_state.assert_not_called()
        self.security_services_mock.get.assert_not_called()

    def test_set_restart_check_without_new_security_service(self):
        parsed_args = self.check_parser(
            self.cmd, [self.share_network.id, '--restart-check'], []
        )

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

        self.share_networks_mock.add_security_service.assert_not_called()
        self.share_networks_mock.update_share_network_security_service.assert_not_called()

    def test_set_restart_check_old_microversion(self):
        self.set_share_api_version('2.62')
        parsed_args = self.check_parser(
            self.cmd,
            [
                self.share_network.id,
                '--restart-check',
                '--new-security-service',
                'new-service',
            ],
            [],
        )

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

        self.share_networks_mock.add_security_service.assert_not_called()
        self.share_networks_mock.add_security_service_check.assert_not_called()

    def _test_restart_security_service_check(self, replace=False):
        self.set_share_api_version('2.63')
        new_service = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        current_service = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.side_effect = [
            new_service,
            current_service,
        ]
        arglist = [
            self.share_network.id,
            '--new-security-service',
            new_service.id,
            '--restart-check',
        ]
        if replace:
            arglist.extend(['--current-security-service', current_service.id])
            check = self.share_networks_mock.update_share_network_security_service_check
            expected_args = (
                self.share_network,
                current_service,
                new_service,
            )
        else:
            check = self.share_networks_mock.add_security_service_check
            expected_args = (self.share_network, new_service)
        check.return_value = (None, {'compatible': True})
        parsed_args = self.check_parser(self.cmd, arglist, [])

        result = self.cmd.take_action(parsed_args)

        check.assert_called_once_with(*expected_args, reset_operation=True)
        self.share_networks_mock.add_security_service.assert_not_called()
        self.share_networks_mock.update_share_network_security_service.assert_not_called()
        self.assertIsNone(result)

    def test_set_add_security_service_restart_check(self):
        self._test_restart_security_service_check()

    def test_set_update_security_service_restart_check(self):
        self._test_restart_security_service_check(replace=True)

    def test_set_check_only_without_new_security_service(self):
        arglist = [
            self.share_network.id,
            '--check-only',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('check_only', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_set_add_security_service_check_only(self):
        fake_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.return_value = fake_ss
        self.share_networks_mock.add_security_service_check.return_value = (
            None,
            {'compatible': True},
        )

        arglist = [
            self.share_network.id,
            '--new-security-service',
            fake_ss.id,
            '--check-only',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('new_security_service', fake_ss.id),
            ('check_only', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.add_security_service_check.assert_called_once_with(
            self.share_network,
            fake_ss,
            reset_operation=False,
        )
        self.assertIsNone(result)

    def test_set_update_security_service(self):
        fake_new_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        fake_cur_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.side_effect = [
            fake_new_ss,
            fake_cur_ss,
        ]

        arglist = [
            self.share_network.id,
            '--new-security-service',
            fake_new_ss.id,
            '--current-security-service',
            fake_cur_ss.id,
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('new_security_service', fake_new_ss.id),
            ('current_security_service', fake_cur_ss.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.update_share_network_security_service.assert_called_once_with(
            self.share_network,
            fake_cur_ss,
            fake_new_ss,
        )
        self.assertIsNone(result)

    def test_set_update_security_service_check_only(self):
        fake_new_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        fake_cur_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.side_effect = [
            fake_new_ss,
            fake_cur_ss,
        ]
        self.share_networks_mock.update_share_network_security_service_check.return_value = (
            None,
            {'compatible': True},
        )

        arglist = [
            self.share_network.id,
            '--new-security-service',
            fake_new_ss.id,
            '--current-security-service',
            fake_cur_ss.id,
            '--check-only',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('new_security_service', fake_new_ss.id),
            ('current_security_service', fake_cur_ss.id),
            ('check_only', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.update_share_network_security_service_check.assert_called_once_with(
            self.share_network,
            fake_cur_ss,
            fake_new_ss,
            reset_operation=False,
        )
        self.assertIsNone(result)

    def test_set_old_microversion_with_check_only(self):
        """--check-only raises error with API < 2.63."""
        self.set_share_api_version('2.62')

        arglist = [
            self.share_network.id,
            '--check-only',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('check_only', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_set_add_security_service_check_only_incompatible(self):
        """check_only with compatible=False logs cannot-add message."""
        fake_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.return_value = fake_ss
        self.share_networks_mock.add_security_service_check.return_value = (
            None,
            {'compatible': False},
        )

        arglist = [
            self.share_network.id,
            '--new-security-service',
            fake_ss.id,
            '--check-only',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('new_security_service', fake_ss.id),
            ('check_only', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.add_security_service_check.assert_called_once()
        self.assertIsNone(result)

    def test_set_add_security_service_check_only_pending(self):
        """check_only with compatible=None logs pending message."""
        fake_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.return_value = fake_ss
        self.share_networks_mock.add_security_service_check.return_value = (
            None,
            {'compatible': None},
        )

        arglist = [
            self.share_network.id,
            '--new-security-service',
            fake_ss.id,
            '--check-only',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('new_security_service', fake_ss.id),
            ('check_only', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.add_security_service_check.assert_called_once()
        self.assertIsNone(result)

    def test_set_update_security_service_check_only_incompatible(self):
        """Update check with compatible=False logs cannot-replace message."""
        fake_new_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        fake_cur_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.side_effect = [
            fake_new_ss,
            fake_cur_ss,
        ]
        self.share_networks_mock.update_share_network_security_service_check.return_value = (
            None,
            {'compatible': False},
        )

        arglist = [
            self.share_network.id,
            '--new-security-service',
            fake_new_ss.id,
            '--current-security-service',
            fake_cur_ss.id,
            '--check-only',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('new_security_service', fake_new_ss.id),
            ('current_security_service', fake_cur_ss.id),
            ('check_only', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.update_share_network_security_service_check.assert_called_once()
        self.assertIsNone(result)

    def test_set_update_security_service_check_only_pending(self):
        """Update check with compatible=None logs pending message."""
        fake_new_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        fake_cur_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.side_effect = [
            fake_new_ss,
            fake_cur_ss,
        ]
        self.share_networks_mock.update_share_network_security_service_check.return_value = (
            None,
            {'compatible': None},
        )

        arglist = [
            self.share_network.id,
            '--new-security-service',
            fake_new_ss.id,
            '--current-security-service',
            fake_cur_ss.id,
            '--check-only',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('new_security_service', fake_new_ss.id),
            ('current_security_service', fake_cur_ss.id),
            ('check_only', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.update_share_network_security_service_check.assert_called_once()
        self.assertIsNone(result)

    def test_set_reset_state_exception(self):
        arglist = [
            self.share_network.id,
            '--status',
            'active',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('status', 'active'),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.share_networks_mock.reset_state.side_effect = (
            exceptions.CommandError()
        )
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )


class TestUnsetShareNetwork(TestShareNetwork):
    def setUp(self):
        super().setUp()

        self.share_network = (
            share_fakes.FakeShareNetwork.create_one_share_network()
        )
        self.share_networks_mock.get.return_value = self.share_network
        self.cmd = share_networks.UnsetShareNetwork(self.app, None)

    def test_unset_missing_args(self):
        arglist = []
        verifylist = []

        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_unset_name(self):
        arglist = [
            self.share_network.id,
            '--name',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('name', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.update.assert_called_once_with(
            self.share_network, name=''
        )
        self.assertIsNone(result)

    def test_unset_description(self):
        arglist = [
            self.share_network.id,
            '--description',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('description', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.update.assert_called_once_with(
            self.share_network, description=''
        )
        self.assertIsNone(result)

    def test_unset_security_service(self):
        fake_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.return_value = fake_ss

        arglist = [
            self.share_network.id,
            '--security-service',
            fake_ss.id,
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('security_service', fake_ss.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.share_networks_mock.remove_security_service.assert_called_once_with(
            self.share_network, fake_ss
        )
        self.assertIsNone(result)

    def test_unset_exception(self):
        arglist = [
            self.share_network.id,
            '--name',
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('name', True),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.share_networks_mock.update.side_effect = exceptions.CommandError()

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_unset_security_service_exception(self):
        fake_ss = (
            share_fakes.FakeShareSecurityService.create_fake_security_service()
        )
        self.security_services_mock.get.return_value = fake_ss
        self.share_networks_mock.remove_security_service.side_effect = (
            exceptions.CommandError()
        )

        arglist = [
            self.share_network.id,
            '--security-service',
            fake_ss.id,
        ]
        verifylist = [
            ('share_network', self.share_network.id),
            ('security_service', fake_ss.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )
