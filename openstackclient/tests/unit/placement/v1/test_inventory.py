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
import uuid

from openstack.placement.v1 import resource_provider as _resource_provider
from openstack.placement.v1 import (
    resource_provider_inventory as _rp_inventory,
)
from openstack.test import fakes as sdk_fakes
from osc_lib import exceptions

from openstackclient.placement.v1 import inventory
from openstackclient.tests.unit.placement.v1 import fakes as placement_fakes
from openstackclient.tests.unit import utils as test_utils


class TestParseResourceArgument(test_utils.TestCase):
    def test_total_shorthand(self):
        name, field, value = inventory.parse_resource_argument('VCPU=16')
        self.assertEqual('VCPU', name)
        self.assertEqual('total', field)
        self.assertEqual(16, value)

    def test_explicit_total(self):
        name, field, value = inventory.parse_resource_argument('VCPU:total=16')
        self.assertEqual('VCPU', name)
        self.assertEqual('total', field)
        self.assertEqual(16, value)

    def test_explicit_field(self):
        name, field, value = inventory.parse_resource_argument(
            'VCPU:min_unit=2'
        )
        self.assertEqual('VCPU', name)
        self.assertEqual('min_unit', field)
        self.assertEqual(2, value)

    def test_allocation_ratio_float(self):
        name, field, value = inventory.parse_resource_argument(
            'VCPU:allocation_ratio=2.5'
        )
        self.assertEqual('VCPU', name)
        self.assertEqual('allocation_ratio', field)
        self.assertEqual(2.5, value)

    def test_missing_equals(self):
        self.assertRaises(
            ValueError, inventory.parse_resource_argument, 'VCPU'
        )

    def test_unknown_field(self):
        self.assertRaises(
            ValueError, inventory.parse_resource_argument, 'VCPU:bogus=16'
        )

    def test_multiple_colons(self):
        self.assertRaises(
            ValueError,
            inventory.parse_resource_argument,
            'VCPU:min_unit:max_unit=16',
        )

    def test_empty_name(self):
        self.assertRaises(
            ValueError, inventory.parse_resource_argument, ':total=16'
        )


class TestSetInventory(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        rp_uuid = str(uuid.uuid4())
        self.rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            id=rp_uuid,
            name='test-rp',
            generation=1,
        )
        self.inventory = sdk_fakes.generate_fake_resource(
            _rp_inventory.ResourceProviderInventory,
            resource_class='VCPU',
            resource_provider_id=rp_uuid,
            resource_provider_generation=1,
            allocation_ratio=1.0,
            min_unit=1,
            max_unit=16,
            reserved=0,
            step_size=1,
            total=16,
        )
        self.cmd = inventory.SetInventory(self.app, None)
        self.expected_columns = (
            'resource_class',
            'allocation_ratio',
            'min_unit',
            'max_unit',
            'reserved',
            'step_size',
            'total',
        )
        self.expected_data = [('VCPU', 1.0, 1, 16, 0, 1, 16)]

    def test_set_inventory_no_options(self):
        self.placement_client.get_resource_provider.return_value = self.rp
        self.placement_client.resource_provider_inventories.return_value = (
            iter([self.inventory])
        )

        arglist = [self.rp.id, '--resource', 'VCPU=16']
        verifylist = [('uuid', self.rp.id), ('resource', ['VCPU=16'])]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.get_resource_provider.assert_called_once_with(
            self.rp.id
        )
        self.placement_client.set_resource_provider_inventories.assert_called_once_with(
            self.rp.id, {'VCPU': {'total': 16}}, 1
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual(self.expected_data, list(data))

    def test_set_inventory_options(self):
        inv_memory = sdk_fakes.generate_fake_resource(
            _rp_inventory.ResourceProviderInventory,
            resource_class='MEMORY_MB',
            resource_provider_id=self.rp.id,
            allocation_ratio=1.5,
            min_unit=128,
            max_unit=16384,
            reserved=512,
            step_size=128,
            total=16384,
        )
        self.placement_client.get_resource_provider.return_value = self.rp
        self.placement_client.resource_provider_inventories.return_value = (
            iter([self.inventory, inv_memory])
        )

        arglist = [
            self.rp.id,
            '--resource',
            'VCPU=16',
            '--resource',
            'MEMORY_MB=16384',
            '--resource',
            'MEMORY_MB:allocation_ratio=1.5',
            '--resource',
            'MEMORY_MB:reserved=512',
        ]
        verifylist = [
            ('uuid', self.rp.id),
            (
                'resource',
                [
                    'VCPU=16',
                    'MEMORY_MB=16384',
                    'MEMORY_MB:allocation_ratio=1.5',
                    'MEMORY_MB:reserved=512',
                ],
            ),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.set_resource_provider_inventories.assert_called_once_with(
            self.rp.id,
            {
                'VCPU': {'total': 16},
                'MEMORY_MB': {
                    'total': 16384,
                    'allocation_ratio': 1.5,
                    'reserved': 512,
                },
            },
            1,
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual(
            [
                ('VCPU', 1.0, 1, 16, 0, 1, 16),
                ('MEMORY_MB', 1.5, 128, 16384, 512, 128, 16384),
            ],
            list(data),
        )

    def test_set_inventory_amend(self):
        existing_inv = sdk_fakes.generate_fake_resource(
            _rp_inventory.ResourceProviderInventory,
            resource_class='DISK_GB',
            resource_provider_id=self.rp.id,
            allocation_ratio=1.0,
            min_unit=1,
            max_unit=1000,
            reserved=0,
            step_size=1,
            total=1000,
        )
        updated_vcpu = sdk_fakes.generate_fake_resource(
            _rp_inventory.ResourceProviderInventory,
            resource_class='VCPU',
            resource_provider_id=self.rp.id,
            allocation_ratio=1.0,
            min_unit=1,
            max_unit=16,
            reserved=0,
            step_size=1,
            total=16,
        )
        self.placement_client.get_resource_provider.return_value = self.rp
        self.placement_client.resource_provider_inventories.side_effect = [
            iter([existing_inv]),
            iter([existing_inv, updated_vcpu]),
        ]

        arglist = [self.rp.id, '--resource', 'VCPU=16', '--amend']
        verifylist = [
            ('uuid', self.rp.id),
            ('resource', ['VCPU=16']),
            ('amend', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.set_resource_provider_inventories.assert_called_once_with(
            self.rp.id,
            {
                'DISK_GB': {
                    'allocation_ratio': 1.0,
                    'min_unit': 1,
                    'max_unit': 1000,
                    'reserved': 0,
                    'step_size': 1,
                    'total': 1000,
                },
                'VCPU': {'total': 16},
            },
            1,
        )
        self.placement_client.resource_provider_inventories.assert_has_calls(
            [mock.call(self.rp.id), mock.call(self.rp.id)]
        )
        self.assertEqual(
            2, self.placement_client.resource_provider_inventories.call_count
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual(
            [
                ('DISK_GB', 1.0, 1, 1000, 0, 1, 1000),
                ('VCPU', 1.0, 1, 16, 0, 1, 16),
            ],
            list(data),
        )

    def test_set_inventory_dry_run(self):
        self.placement_client.get_resource_provider.return_value = self.rp

        arglist = [self.rp.id, '--resource', 'VCPU=16', '--dry-run']
        verifylist = [
            ('uuid', self.rp.id),
            ('resource', ['VCPU=16']),
            ('dry_run', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.set_resource_provider_inventories.assert_not_called()
        self.assertEqual(self.expected_columns, columns)
        self.placement_client.get_resource_provider.assert_called_once_with(
            self.rp.id
        )
        self.placement_client.resource_provider_inventories.assert_not_called()
        self.assertEqual(
            [('VCPU', None, None, None, None, None, 16)], list(data)
        )

    def test_set_inventory_v3(self):
        self.set_placement_api_version('1.3')
        agg_uuid = str(uuid.uuid4())

        self.placement_client.resource_providers.return_value = iter([self.rp])
        self.placement_client.resource_provider_inventories.return_value = (
            iter([self.inventory])
        )

        arglist = [agg_uuid, '--aggregate', '--resource', 'VCPU=16']
        verifylist = [
            ('uuid', agg_uuid),
            ('aggregate', True),
            ('resource', ['VCPU=16']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.resource_providers.assert_called_once_with(
            member_of=agg_uuid
        )
        expected_columns = (
            'resource_provider',
            'resource_class',
            'allocation_ratio',
            'min_unit',
            'max_unit',
            'reserved',
            'step_size',
            'total',
        )
        self.assertEqual(expected_columns, columns)
        self.placement_client.set_resource_provider_inventories.assert_called_once_with(
            self.rp.id, {'VCPU': {'total': 16}}, 1
        )
        self.placement_client.resource_provider_inventories.assert_called_once_with(
            self.rp.id
        )
        self.assertEqual(
            [(self.rp.id, 'VCPU', 1.0, 1, 16, 0, 1, 16)], list(data)
        )

    def test_set_inventory_pre_v3(self):
        agg_uuid = str(uuid.uuid4())
        arglist = [agg_uuid, '--aggregate', '--resource', 'VCPU=16']
        verifylist = [
            ('uuid', agg_uuid),
            ('aggregate', True),
            ('resource', ['VCPU=16']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_no_input(self):
        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            [],
            [],
        )
        self.assertEqual([], self.placement_client.mock_calls)


class TestSetClassInventory(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        rp_uuid = str(uuid.uuid4())
        self.rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            id=rp_uuid,
            name='test-rp',
            generation=1,
        )
        self.inventory = sdk_fakes.generate_fake_resource(
            _rp_inventory.ResourceProviderInventory,
            resource_class='VCPU',
            resource_provider_id=rp_uuid,
            allocation_ratio=1.0,
            min_unit=1,
            max_unit=16,
            reserved=0,
            step_size=1,
            total=16,
        )
        self.cmd = inventory.SetClassInventory(self.app, None)
        self.expected_columns = (
            'allocation_ratio',
            'min_unit',
            'max_unit',
            'reserved',
            'step_size',
            'total',
        )

    def test_set_class_inventory_no_options(self):
        self.placement_client.get_resource_provider.return_value = self.rp
        self.placement_client.update_resource_provider_inventory.return_value = self.inventory

        arglist = [self.rp.id, 'VCPU', '--total', '16']
        verifylist = [
            ('uuid', self.rp.id),
            ('resource_class', 'VCPU'),
            ('total', 16),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.get_resource_provider.assert_called_once_with(
            self.rp.id
        )
        self.placement_client.update_resource_provider_inventory.assert_called_once_with(
            'VCPU',
            resource_provider=self.rp.id,
            resource_provider_generation=1,
            total=16,
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual((1.0, 1, 16, 0, 1, 16), tuple(data))

    def test_set_class_inventory_options(self):
        inv = sdk_fakes.generate_fake_resource(
            _rp_inventory.ResourceProviderInventory,
            resource_class='VCPU',
            resource_provider_id=self.rp.id,
            allocation_ratio=2.5,
            min_unit=1,
            max_unit=8,
            reserved=2,
            step_size=2,
            total=16,
        )
        self.placement_client.get_resource_provider.return_value = self.rp
        self.placement_client.update_resource_provider_inventory.return_value = inv

        arglist = [
            self.rp.id,
            'VCPU',
            '--total',
            '16',
            '--allocation-ratio',
            '2.5',
            '--min-unit',
            '1',
            '--max-unit',
            '8',
            '--reserved',
            '2',
            '--step-size',
            '2',
        ]
        verifylist = [
            ('uuid', self.rp.id),
            ('resource_class', 'VCPU'),
            ('total', 16),
            ('allocation_ratio', 2.5),
            ('min_unit', 1),
            ('max_unit', 8),
            ('reserved', 2),
            ('step_size', 2),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.update_resource_provider_inventory.assert_called_once_with(
            'VCPU',
            resource_provider=self.rp.id,
            resource_provider_generation=1,
            total=16,
            allocation_ratio=2.5,
            min_unit=1,
            max_unit=8,
            reserved=2,
            step_size=2,
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual((2.5, 1, 8, 2, 2, 16), tuple(data))

    def test_set_class_inventory_underscore_aliases(self):
        """Underscore-style options work as hidden aliases."""
        self.placement_client.get_resource_provider.return_value = self.rp
        self.placement_client.update_resource_provider_inventory.return_value = self.inventory

        arglist = [
            self.rp.id,
            'VCPU',
            '--total',
            '16',
            '--allocation_ratio',
            '1.0',
            '--min_unit',
            '1',
        ]
        verifylist = [
            ('uuid', self.rp.id),
            ('resource_class', 'VCPU'),
            ('total', 16),
            ('allocation_ratio', 1.0),
            ('min_unit', 1),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.update_resource_provider_inventory.assert_called_once_with(
            'VCPU',
            resource_provider=self.rp.id,
            resource_provider_generation=1,
            total=16,
            allocation_ratio=1.0,
            min_unit=1,
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual((1.0, 1, 16, 0, 1, 16), tuple(data))

    def test_no_input(self):
        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            [],
            [],
        )
        self.assertEqual([], self.placement_client.mock_calls)

    def test_missing_resource_class(self):
        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            [self.rp.id, '--total', '16'],
            [],
        )
        self.assertEqual([], self.placement_client.mock_calls)

    def test_missing_total(self):
        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            [self.rp.id, 'VCPU'],
            [],
        )
        self.assertEqual([], self.placement_client.mock_calls)


class TestDeleteInventory(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        self.rp_uuid = str(uuid.uuid4())
        self.cmd = inventory.DeleteInventory(self.app, None)

    def test_delete_inventory_v5(self):
        self.set_placement_api_version('1.5')
        arglist = [self.rp_uuid]
        verifylist = [
            ('uuid', self.rp_uuid),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)
        self.assertIsNone(result)

        self.placement_client.delete_resource_provider_inventories.assert_called_once_with(
            self.rp_uuid
        )

    def test_delete_inventory_pre_v5(self):
        arglist = [self.rp_uuid]
        parsed_args = self.check_parser(self.cmd, arglist, [])
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_delete_inventory_pre_v5_with_class(self):
        arglist = [self.rp_uuid, '--resource-class', 'VCPU']
        verifylist = [
            ('uuid', self.rp_uuid),
            ('resource_class', 'VCPU'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)
        self.assertIsNone(result)

        self.placement_client.delete_resource_provider_inventory.assert_called_once_with(
            'VCPU', resource_provider=self.rp_uuid, ignore_missing=False
        )

    def test_delete_inventory_with_class_v5(self):
        self.set_placement_api_version('1.5')
        arglist = [self.rp_uuid, '--resource-class', 'VCPU']
        verifylist = [
            ('uuid', self.rp_uuid),
            ('resource_class', 'VCPU'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)
        self.assertIsNone(result)

        self.placement_client.delete_resource_provider_inventory.assert_called_once_with(
            'VCPU', resource_provider=self.rp_uuid, ignore_missing=False
        )

    def test_no_input(self):
        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            [],
            [],
        )
        self.assertEqual([], self.placement_client.mock_calls)


class TestShowInventory(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        rp_uuid = str(uuid.uuid4())
        self.rp_uuid = rp_uuid
        self.inventory = sdk_fakes.generate_fake_resource(
            _rp_inventory.ResourceProviderInventory,
            resource_class='VCPU',
            resource_provider_id=rp_uuid,
            allocation_ratio=1.0,
            min_unit=1,
            max_unit=16,
            reserved=0,
            step_size=1,
            total=16,
        )
        self.rp_with_usages = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            id=rp_uuid,
            usages={'VCPU': 4},
        )
        self.cmd = inventory.ShowInventory(self.app, None)
        self.expected_columns = (
            'allocation_ratio',
            'min_unit',
            'max_unit',
            'reserved',
            'step_size',
            'total',
            'used',
        )

    def test_show_inventory(self):
        self.placement_client.get_resource_provider_inventory.return_value = (
            self.inventory
        )
        self.placement_client.fetch_resource_provider_usages.return_value = (
            self.rp_with_usages
        )

        arglist = [self.rp_uuid, 'VCPU']
        verifylist = [
            ('uuid', self.rp_uuid),
            ('resource_class', 'VCPU'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.get_resource_provider_inventory.assert_called_once_with(
            'VCPU', resource_provider=self.rp_uuid
        )
        self.placement_client.fetch_resource_provider_usages.assert_called_once_with(
            self.rp_uuid
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual((1.0, 1, 16, 0, 1, 16, 4), tuple(data))

    def test_no_input(self):
        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            [],
            [],
        )
        self.assertEqual([], self.placement_client.mock_calls)

    def test_missing_resource_class(self):
        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            [self.rp_uuid],
            [],
        )
        self.assertEqual([], self.placement_client.mock_calls)


class TestListInventory(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        rp_uuid = str(uuid.uuid4())
        self.rp_uuid = rp_uuid
        self.inventory = sdk_fakes.generate_fake_resource(
            _rp_inventory.ResourceProviderInventory,
            resource_class='VCPU',
            resource_provider_id=rp_uuid,
            allocation_ratio=1.0,
            min_unit=1,
            max_unit=16,
            reserved=0,
            step_size=1,
            total=16,
        )
        self.rp_with_usages = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            id=rp_uuid,
            usages={'VCPU': 4},
        )
        self.cmd = inventory.ListInventory(self.app, None)
        self.expected_columns = (
            'resource_class',
            'allocation_ratio',
            'min_unit',
            'max_unit',
            'reserved',
            'step_size',
            'total',
            'used',
        )

    def test_list_inventory(self):
        self.placement_client.resource_provider_inventories.return_value = (
            iter([self.inventory])
        )
        self.placement_client.fetch_resource_provider_usages.return_value = (
            self.rp_with_usages
        )

        arglist = [self.rp_uuid]
        verifylist = [
            ('uuid', self.rp_uuid),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.resource_provider_inventories.assert_called_once_with(
            self.rp_uuid
        )
        self.placement_client.fetch_resource_provider_usages.assert_called_once_with(
            self.rp_uuid
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual([('VCPU', 1.0, 1, 16, 0, 1, 16, 4)], list(data))

    def test_no_input(self):
        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            [],
            [],
        )
        self.assertEqual([], self.placement_client.mock_calls)
