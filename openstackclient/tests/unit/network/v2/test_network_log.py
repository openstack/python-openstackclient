# Copyright 2017-2018 FUJITSU LIMITED
# All Rights Reserved
#
#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

from openstack.network.v2 import network_log as _network_log
from openstack.network.v2 import port as _port
from openstack.network.v2 import security_group as _security_group
from openstack.test import fakes as sdk_fakes
from osc_lib import exceptions
from osc_lib import utils

from openstackclient.network.v2 import network_log
from openstackclient.tests.unit.network.v2 import fakes as network_fakes
from openstackclient.tests.unit import utils as tests_utils


RES_TYPE_SG = 'security_group'
RES_TYPE_FWG = 'firewall_group'


class TestNetworkLog(network_fakes.TestNetworkV2):
    def setUp(self):
        super().setUp()
        self.log = sdk_fakes.generate_fake_resource(_network_log.Log)
        # Columns/data for ShowOne commands are generated from the SDK
        # resource via get_osc_show_columns_for_sdk_resource, so derive the
        # expectation from the command's own helper to stay in sync with the
        # resource definition (timestamps, revision_number, etc.).
        self.columns, _attr_columns = network_log._get_columns(self.log)
        self.data = utils.get_item_properties(self.log, _attr_columns)


class TestCreateNetworkLog(TestNetworkLog):
    def setUp(self):
        super().setUp()
        self.network_client.create_log.return_value = self.log
        self.cmd = network_log.CreateNetworkLog(self.app, None)

    def test_create_with_no_options_and_raise(self):
        self.assertRaises(
            tests_utils.ParserException,
            self.check_parser,
            self.cmd,
            [],
            [],
        )

    def test_create_with_mandatory_params(self):
        arglist = [
            self.log.name,
            '--resource-type',
            RES_TYPE_SG,
        ]
        verifylist = [
            ('name', self.log.name),
            ('resource_type', RES_TYPE_SG),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.create_log.assert_called_once_with(
            **{
                'name': self.log.name,
                'resource_type': RES_TYPE_SG,
            }
        )
        self.assertEqual(self.columns, columns)
        self.assertEqual(self.data, data)

    def test_create_with_disable(self):
        arglist = [
            self.log.name,
            '--resource-type',
            RES_TYPE_SG,
            '--disable',
        ]
        verifylist = [
            ('name', self.log.name),
            ('resource_type', RES_TYPE_SG),
            ('enabled', False),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.network_client.create_log.assert_called_once_with(
            **{
                'name': self.log.name,
                'resource_type': RES_TYPE_SG,
                'enabled': False,
            }
        )

    def test_create_with_all_params(self):
        sg = sdk_fakes.generate_fake_resource(_security_group.SecurityGroup)
        port = sdk_fakes.generate_fake_resource(_port.Port)
        self.network_client.find_security_group.return_value = sg
        self.network_client.find_port.return_value = port

        arglist = [
            self.log.name,
            '--description',
            'my-description',
            '--enable',
            '--event',
            'ACCEPT',
            '--resource-type',
            RES_TYPE_SG,
            '--resource',
            sg.id,
            '--target',
            port.id,
        ]
        verifylist = [
            ('name', self.log.name),
            ('description', 'my-description'),
            ('enabled', True),
            ('event', 'ACCEPT'),
            ('resource_type', RES_TYPE_SG),
            ('resource', sg.id),
            ('target', port.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.network_client.find_security_group.assert_called_once_with(
            sg.id, ignore_missing=False
        )
        self.network_client.find_port.assert_called_once_with(
            port.id, ignore_missing=False
        )
        self.network_client.create_log.assert_called_once_with(
            **{
                'name': self.log.name,
                'description': 'my-description',
                'enabled': True,
                'event': 'ACCEPT',
                'resource_type': RES_TYPE_SG,
                'resource_id': sg.id,
                'target_id': port.id,
            }
        )

    def test_create_with_event_lowercase_is_uppercased(self):
        arglist = [
            self.log.name,
            '--resource-type',
            RES_TYPE_SG,
            '--event',
            'accept',
        ]
        verifylist = [
            ('name', self.log.name),
            ('resource_type', RES_TYPE_SG),
            ('event', 'ACCEPT'),
        ]
        # The uppercase conversion runs as the argument "type", so 'accept'
        # becomes 'ACCEPT' before choices validation.
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.network_client.create_log.assert_called_once_with(
            **{
                'name': self.log.name,
                'resource_type': RES_TYPE_SG,
                'event': 'ACCEPT',
            }
        )

    def test_create_with_invalid_event(self):
        arglist = [
            self.log.name,
            '--resource-type',
            RES_TYPE_SG,
            '--event',
            'invalid',
        ]
        verifylist = [
            ('name', self.log.name),
            ('resource_type', RES_TYPE_SG),
            ('event', 'invalid'),
        ]
        self.assertRaises(
            tests_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_create_with_fwg_resource(self):
        fwg_id = 'valid_fwg_id'
        self.network_client.find_firewall_group.return_value = (
            _network_log.Log(id=fwg_id)
        )
        arglist = [
            self.log.name,
            '--resource-type',
            RES_TYPE_FWG,
            '--resource',
            fwg_id,
        ]
        verifylist = [
            ('name', self.log.name),
            ('resource_type', RES_TYPE_FWG),
            ('resource', fwg_id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.network_client.find_firewall_group.assert_called_once_with(
            fwg_id, ignore_missing=False
        )
        self.network_client.create_log.assert_called_once_with(
            **{
                'name': self.log.name,
                'resource_type': RES_TYPE_FWG,
                'resource_id': fwg_id,
            }
        )

    def test_create_with_unsupported_resource_type(self):
        arglist = [
            self.log.name,
            '--resource-type',
            'invalid_type',
            '--resource',
            'some-id',
        ]
        verifylist = [
            ('name', self.log.name),
            ('resource_type', 'invalid_type'),
            ('resource', 'some-id'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )
        self.network_client.create_log.assert_not_called()


class TestDeleteNetworkLog(TestNetworkLog):
    def setUp(self):
        super().setUp()
        self.network_client.find_log.return_value = self.log
        self.network_client.delete_log.return_value = None
        self.cmd = network_log.DeleteNetworkLog(self.app, None)

    def test_delete_with_one_resource(self):
        arglist = [self.log.id]
        verifylist = [('network_log', [self.log.id])]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.network_client.find_log.assert_called_once_with(
            self.log.id, ignore_missing=False
        )
        self.network_client.delete_log.assert_called_once_with(self.log)
        self.assertIsNone(result)

    def test_delete_with_multiple_resources(self):
        logs = list(
            sdk_fakes.generate_fake_resources(_network_log.Log, count=2)
        )
        self.network_client.find_log.side_effect = logs
        arglist = [logs[0].id, logs[1].id]
        verifylist = [('network_log', [logs[0].id, logs[1].id])]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.assertIsNone(result)
        self.assertEqual(2, self.network_client.delete_log.call_count)

    def test_delete_with_no_exist_id(self):
        self.network_client.find_log.side_effect = Exception('not found')
        arglist = ['not_exist']
        verifylist = [('network_log', ['not_exist'])]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )


class TestShowNetworkLog(TestNetworkLog):
    def setUp(self):
        super().setUp()
        self.network_client.find_log.return_value = self.log
        self.cmd = network_log.ShowNetworkLog(self.app, None)

    def test_show_filtered_by_id_or_name(self):
        arglist = [self.log.id]
        verifylist = [('network_log', self.log.id)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.find_log.assert_called_once_with(
            self.log.id, ignore_missing=False
        )
        self.assertEqual(self.columns, columns)
        self.assertEqual(self.data, data)


class TestSetNetworkLog(TestNetworkLog):
    def setUp(self):
        super().setUp()
        self.network_client.find_log.return_value = self.log
        self.network_client.update_log.return_value = None
        self.cmd = network_log.SetNetworkLog(self.app, None)

    def test_set_name(self):
        arglist = [self.log.id, '--name', 'new-name']
        verifylist = [
            ('network_log', self.log.id),
            ('name', 'new-name'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.network_client.update_log.assert_called_once_with(
            self.log, **{'name': 'new-name'}
        )
        self.assertIsNone(result)

    def test_set_description(self):
        arglist = [self.log.id, '--description', 'new-desc']
        verifylist = [
            ('network_log', self.log.id),
            ('description', 'new-desc'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.network_client.update_log.assert_called_once_with(
            self.log, **{'description': 'new-desc'}
        )
        self.assertIsNone(result)

    def test_set_clear_description(self):
        arglist = [self.log.id, '--description', '']
        verifylist = [
            ('network_log', self.log.id),
            ('description', ''),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.network_client.update_log.assert_called_once_with(
            self.log, **{'description': ''}
        )
        self.assertIsNone(result)

    def test_set_enable(self):
        arglist = [self.log.id, '--enable']
        verifylist = [
            ('network_log', self.log.id),
            ('enabled', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.network_client.update_log.assert_called_once_with(
            self.log, **{'enabled': True}
        )
        self.assertIsNone(result)

    def test_set_disable(self):
        arglist = [self.log.id, '--disable']
        verifylist = [
            ('network_log', self.log.id),
            ('enabled', False),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.network_client.update_log.assert_called_once_with(
            self.log, **{'enabled': False}
        )
        self.assertIsNone(result)

    def test_set_and_raises(self):
        self.network_client.update_log.side_effect = Exception('boom')
        arglist = [self.log.id, '--name', 'my-name']
        verifylist = [('network_log', self.log.id), ('name', 'my-name')]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )


class TestListNetworkLog(TestNetworkLog):
    def setUp(self):
        super().setUp()
        self.cmd = network_log.ListNetworkLog(self.app, None)
        self.short_header = (
            'ID',
            'Enabled',
            'Name',
            'Type',
            'Summary',
        )
        self.long_header = (
            'ID',
            'Description',
            'Enabled',
            'Name',
            'Target',
            'Project',
            'Resource',
            'Type',
            'Event',
        )

    def test_list_with_no_option(self):
        self.log = sdk_fakes.generate_fake_resource(
            _network_log.Log, event=None, target_id=None, resource_id=None
        )
        self.network_client.logs.return_value = [self.log]
        parsed_args = self.check_parser(self.cmd, [], [])
        headers, data = self.cmd.take_action(parsed_args)

        self.network_client.logs.assert_called_once_with()
        self.assertEqual(list(self.short_header), headers)
        summary = ',\n'.join(['Event: ALL', 'Logged: (None specified)'])
        rows = list(data)
        self.assertEqual(
            [
                self.log.id,
                self.log.enabled,
                self.log.name,
                self.log.resource_type,
            ],
            list(rows[0][:-1]),
        )
        self.assertIsInstance(rows[0][-1], network_log.SummaryColumn)
        self.assertEqual(summary, rows[0][-1].human_readable())
        self.assertEqual(
            {
                'event': 'ALL',
                'resource_type': self.log.resource_type,
                'resource_id': None,
                'target_id': None,
            },
            rows[0][-1].machine_readable(),
        )

    def test_list_with_long_option(self):
        self.network_client.logs.return_value = [self.log]
        arglist = ['--long']
        verifylist = [('long', True)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        headers, _data = self.cmd.take_action(parsed_args)

        self.network_client.logs.assert_called_once_with()
        self.assertEqual(list(self.long_header), headers)

    def test_list_summary_with_target_and_resource(self):
        target_id = 'port-id'
        resource_id = 'sg-id'
        log = sdk_fakes.generate_fake_resource(
            _network_log.Log,
            target_id=target_id,
            resource_id=resource_id,
            event=None,
        )
        # 'resource_type' clashes with the first argument of the generator
        log.resource_type = 'security_group'
        self.network_client.logs.return_value = [log]
        parsed_args = self.check_parser(self.cmd, [], [])
        _headers, data = self.cmd.take_action(parsed_args)

        rows = list(data)
        summary = rows[0][-1].human_readable()
        self.assertIn(f'(security_group) {resource_id}', summary)
        self.assertIn(f'(port) {target_id}', summary)
        self.assertIn(' on ', summary)
        self.assertEqual(
            {
                'event': 'ALL',
                'resource_type': 'security_group',
                'resource_id': resource_id,
                'target_id': target_id,
            },
            rows[0][-1].machine_readable(),
        )

    def test_list_summary_machine_readable_with_event(self):
        log = sdk_fakes.generate_fake_resource(
            _network_log.Log,
            event='drop',
            target_id='port-id',
            resource_id='sg-id',
        )
        log.resource_type = 'security_group'
        self.network_client.logs.return_value = [log]
        parsed_args = self.check_parser(self.cmd, [], [])
        _headers, data = self.cmd.take_action(parsed_args)

        rows = list(data)
        self.assertEqual(
            {
                'event': 'DROP',
                'resource_type': 'security_group',
                'resource_id': 'sg-id',
                'target_id': 'port-id',
            },
            rows[0][-1].machine_readable(),
        )


class TestListLoggableResource(network_fakes.TestNetworkV2):
    def setUp(self):
        super().setUp()
        self.cmd = network_log.ListLoggableResource(self.app, None)
        self.loggable = sdk_fakes.generate_fake_resource(
            _network_log.LoggableResource
        )
        self.network_client.loggable_resources.return_value = [self.loggable]

    def test_list_with_no_option(self):
        parsed_args = self.check_parser(self.cmd, [], [])
        headers, data = self.cmd.take_action(parsed_args)

        self.network_client.loggable_resources.assert_called_once_with()
        self.assertEqual(['Supported types'], headers)
        self.assertEqual([(self.loggable.type,)], list(data))

    def test_list_with_long_option(self):
        arglist = ['--long']
        verifylist = [('long', True)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        headers, data = self.cmd.take_action(parsed_args)

        self.network_client.loggable_resources.assert_called_once_with()
        self.assertEqual(['Supported types'], headers)
        self.assertEqual([(self.loggable.type,)], list(data))
