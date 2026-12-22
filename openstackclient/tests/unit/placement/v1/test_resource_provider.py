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

import ddt
from openstack.placement.v1 import resource_provider as _resource_provider
from openstack.placement.v1 import (
    resource_provider_allocation as _resource_provider_allocation,
)
from openstack.test import fakes as sdk_fakes
from osc_lib import exceptions

from openstackclient.placement.v1 import resource_provider
from openstackclient.tests.unit.placement.v1 import fakes as placement_fakes
from openstackclient.tests.unit import utils as test_utils


@ddt.ddt
class TestCreateResourceProvider(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        self.rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            id=str(uuid.uuid4()),
            name='test-rp',
            generation=0,
            parent_provider_uuid=None,
            root_provider_uuid=None,
        )
        self.placement_client.create_resource_provider.return_value = self.rp
        uuid_patcher = mock.patch.object(resource_provider, 'uuid')
        self.uuid_mock = uuid_patcher.start()
        self.addCleanup(uuid_patcher.stop)
        self.uuid_mock.uuid4.return_value = uuid.UUID(self.rp.id)
        self.cmd = resource_provider.CreateResourceProvider(self.app, None)
        self.expected_columns = ('uuid', 'name', 'generation')
        self.expected_data = (self.rp.id, 'test-rp', 0)

    def test_create_resource_provider_no_options(self):
        arglist = ['test-rp']
        verifylist = [('name', 'test-rp')]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.create_resource_provider.assert_called_once_with(
            name='test-rp', id=self.rp.id
        )
        self.uuid_mock.uuid4.assert_called_once_with()
        self.placement_client.get_resource_provider.assert_not_called()
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual(self.expected_data, tuple(data))

    def test_create_resource_provider(self):
        custom_uuid = str(uuid.uuid4())
        self.placement_client.create_resource_provider.return_value = (
            sdk_fakes.generate_fake_resource(
                _resource_provider.ResourceProvider,
                id=custom_uuid,
                name='test-rp',
                generation=0,
            )
        )
        arglist = ['test-rp', '--uuid', custom_uuid]
        verifylist = [('name', 'test-rp'), ('uuid', custom_uuid)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.create_resource_provider.assert_called_once_with(
            name='test-rp', id=custom_uuid
        )
        self.uuid_mock.uuid4.assert_not_called()
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual((custom_uuid, 'test-rp', 0), tuple(data))

    def test_create_resource_provider_empty_response_with_uuid(self):
        self.placement_client.create_resource_provider.return_value = (
            _resource_provider.ResourceProvider(id=self.rp.id, name='test-rp')
        )
        self.placement_client.get_resource_provider.return_value = self.rp
        parsed_args = self.check_parser(
            self.cmd, ['test-rp', '--uuid', self.rp.id], []
        )

        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.get_resource_provider.assert_called_once_with(
            self.rp.id
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual(self.expected_data, tuple(data))

    @ddt.data('test-rp', '00000000-0000-0000-0000-000000000001')
    def test_create_resource_provider_empty_response_without_uuid(self, name):
        self.set_placement_api_version('1.0')
        self.rp.name = name
        self.placement_client.create_resource_provider.return_value = (
            _resource_provider.ResourceProvider(id=self.rp.id, name=name)
        )
        self.placement_client.get_resource_provider.return_value = self.rp
        parsed_args = self.check_parser(self.cmd, [name], [])

        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.create_resource_provider.assert_called_once_with(
            name=name, id=self.rp.id
        )
        self.placement_client.get_resource_provider.assert_called_once_with(
            self.rp.id
        )
        self.placement_client.find_resource_provider.assert_not_called()
        self.uuid_mock.uuid4.assert_called_once_with()
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual((self.rp.id, name, 0), tuple(data))

    def test_create_resource_provider_v14(self):
        self.set_placement_api_version('1.14')
        parent_uuid = str(uuid.uuid4())
        rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            name='test-rp',
            generation=0,
            parent_provider_uuid=parent_uuid,
            root_provider_uuid=self.rp.id,
        )
        self.placement_client.create_resource_provider.return_value = rp

        arglist = ['test-rp', '--parent-provider', parent_uuid]
        verifylist = [
            ('name', 'test-rp'),
            ('parent_provider', parent_uuid),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.create_resource_provider.assert_called_once_with(
            name='test-rp', id=self.rp.id, parent_provider_uuid=parent_uuid
        )
        expected_columns = (
            'uuid',
            'name',
            'generation',
            'root_provider_uuid',
            'parent_provider_uuid',
        )
        self.assertEqual(expected_columns, columns)
        self.assertEqual(
            (rp.id, 'test-rp', 0, self.rp.id, parent_uuid),
            tuple(data),
        )

    def test_create_resource_provider_pre_v14(self):
        parent_uuid = str(uuid.uuid4())
        arglist = ['test-rp', '--parent-provider', parent_uuid]
        verifylist = [
            ('name', 'test-rp'),
            ('parent_provider', parent_uuid),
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


@ddt.ddt
class TestListResourceProvider(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        self.rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            name='test-rp',
            generation=1,
            parent_provider_uuid=None,
            root_provider_uuid=None,
        )
        self.placement_client.resource_providers.return_value = iter([self.rp])
        self.cmd = resource_provider.ListResourceProvider(self.app, None)
        self.expected_columns = ('uuid', 'name', 'generation')

    def test_list_resource_provider_no_options(self):
        arglist = []
        parsed_args = self.check_parser(self.cmd, arglist, [])
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.resource_providers.assert_called_once_with()
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual([(self.rp.id, 'test-rp', 1)], list(data))

    def test_list_resource_provider(self):
        arglist = ['--name', 'test-rp', '--uuid', self.rp.id]
        verifylist = [
            ('name', 'test-rp'),
            ('uuid', self.rp.id),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.resource_providers.assert_called_once_with(
            name='test-rp', uuid=self.rp.id
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual([(self.rp.id, 'test-rp', 1)], list(data))

    def test_list_resource_provider_v14(self):
        self.set_placement_api_version('1.14')
        rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            name='test-rp',
            generation=1,
            parent_provider_uuid=None,
            root_provider_uuid=None,
        )
        self.placement_client.resource_providers.return_value = iter([rp])

        arglist = []
        parsed_args = self.check_parser(self.cmd, arglist, [])
        columns, data = self.cmd.take_action(parsed_args)

        expected_columns = (
            'uuid',
            'name',
            'generation',
            'root_provider_uuid',
            'parent_provider_uuid',
        )
        self.assertEqual(expected_columns, columns)
        self.assertEqual([(rp.id, 'test-rp', 1, None, None)], list(data))

    def test_list_resource_provider_pre_v14(self):
        arglist = []
        parsed_args = self.check_parser(self.cmd, arglist, [])
        columns, data = self.cmd.take_action(parsed_args)

        self.assertEqual(self.expected_columns, columns)
        self.assertEqual([(self.rp.id, 'test-rp', 1)], list(data))

    def test_list_resource_provider_resource_v4(self):
        self.set_placement_api_version('1.4')
        arglist = ['--resource', 'VCPU=4']
        verifylist = [
            ('resource', ['VCPU=4']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.resource_providers.assert_called_once_with(
            resources='VCPU:4'
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual([(self.rp.id, 'test-rp', 1)], list(data))

    def test_list_resource_provider_resource_pre_v4(self):
        arglist = ['--resource', 'VCPU=4']
        verifylist = [
            ('resource', ['VCPU=4']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_list_resource_provider_member_of_v3(self):
        self.set_placement_api_version('1.3')
        agg_uuid = str(uuid.uuid4())
        arglist = ['--member-of', agg_uuid]
        parsed_args = self.check_parser(self.cmd, arglist, [])
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.resource_providers.assert_called_once_with(
            member_of=[f'in:{agg_uuid}']
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual([(self.rp.id, 'test-rp', 1)], list(data))

    def test_list_resource_provider_member_of_pre_v3(self):
        agg_uuid = str(uuid.uuid4())
        arglist = ['--member-of', agg_uuid]
        parsed_args = self.check_parser(self.cmd, arglist, [])
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    @ddt.data(
        ('1.14', ['--in-tree', 'parent'], {'in_tree': 'parent'}),
        (
            '1.18',
            ['--required', 'A', '--required', 'B'],
            {'required': ['A,B']},
        ),
        (
            '1.22',
            ['--required', 'A', '--forbidden', 'B'],
            {'required': ['A,!B']},
        ),
        (
            '1.39',
            [
                '--required',
                'A,B',
                '--required',
                'C,D',
                '--required',
                'E',
                '--forbidden',
                'F',
            ],
            {'required': ['in:A,B', 'in:C,D', 'E,!F']},
        ),
        (
            '1.24',
            ['--member-of', 'agg1,agg2', '--member-of', 'agg3'],
            {'member_of': ['in:agg1,agg2', 'in:agg3']},
        ),
    )
    @ddt.unpack
    def test_list_filters(self, version, args, expected):
        self.set_placement_api_version(version)
        parsed_args = self.check_parser(self.cmd, args, [])

        self.cmd.take_action(parsed_args)

        self.placement_client.resource_providers.assert_called_once_with(
            **expected
        )

    @ddt.data(
        ('1.3', ['--resource', 'VCPU=1']),
        ('1.13', ['--in-tree', 'parent']),
        ('1.17', ['--required', 'A']),
        ('1.21', ['--forbidden', 'A']),
        ('1.38', ['--required', 'A,B']),
        ('1.23', ['--member-of', 'agg1', '--member-of', 'agg2']),
    )
    @ddt.unpack
    def test_list_filters_wrong_version(self, version, args):
        self.set_placement_api_version('1.39')
        # The server is capable, but the explicit user selection is too old.
        self.placement_client.default_microversion = version
        parsed_args = self.check_parser(self.cmd, args, [])

        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

        self.placement_client.resource_providers.assert_not_called()

    @ddt.data(
        (['--forbidden', 'A'], {'required': ['!A'], 'microversion': '1.22'}),
        (
            ['--required', 'A,B'],
            {'required': ['in:A,B'], 'microversion': '1.39'},
        ),
        (
            ['--member-of', 'agg1', '--member-of', 'agg2'],
            {'member_of': ['in:agg1', 'in:agg2'], 'microversion': '1.24'},
        ),
        (
            [
                '--required',
                'A,B',
                '--forbidden',
                'C',
                '--member-of',
                'agg1',
                '--member-of',
                'agg2',
            ],
            {
                'required': ['in:A,B', '!C'],
                'member_of': ['in:agg1', 'in:agg2'],
                'microversion': '1.39',
            },
        ),
    )
    @ddt.unpack
    def test_list_filters_without_default_microversion(self, args, expected):
        self.set_placement_api_version('1.39')
        self.placement_client.default_microversion = None
        parsed_args = self.check_parser(self.cmd, args, [])

        self.cmd.take_action(parsed_args)

        self.placement_client.resource_providers.assert_called_once_with(
            **expected
        )
        self.assertIsNone(self.placement_client.default_microversion)


@ddt.ddt
class TestShowResourceProvider(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        self.rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            name='test-rp',
            generation=1,
            parent_provider_uuid=None,
            root_provider_uuid=None,
        )
        self.placement_client.get_resource_provider.return_value = self.rp
        self.cmd = resource_provider.ShowResourceProvider(self.app, None)
        self.expected_columns = ('uuid', 'name', 'generation')

    def test_show_resource_provider(self):
        arglist = [self.rp.id]
        verifylist = [
            ('uuid', self.rp.id),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.get_resource_provider.assert_called_once_with(
            self.rp.id
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual((self.rp.id, 'test-rp', 1), tuple(data))

    def test_show_resource_provider_v14(self):
        self.set_placement_api_version('1.14')
        rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            name='test-rp',
            generation=1,
            parent_provider_uuid=None,
            root_provider_uuid=None,
        )
        self.placement_client.get_resource_provider.return_value = rp

        arglist = [rp.id]
        parsed_args = self.check_parser(self.cmd, arglist, [])
        columns, data = self.cmd.take_action(parsed_args)

        expected_columns = (
            'uuid',
            'name',
            'generation',
            'root_provider_uuid',
            'parent_provider_uuid',
        )
        self.assertEqual(expected_columns, columns)
        self.assertEqual((rp.id, 'test-rp', 1, None, None), tuple(data))

    @ddt.data(('1.27', 7), ('1.28', 7), ('1.28', None), ('1.39', 0))
    @ddt.unpack
    def test_show_resource_provider_allocations(self, version, generation):
        consumer_uuid = str(uuid.uuid4())
        mock_alloc = sdk_fakes.generate_fake_resource(
            _resource_provider_allocation.ResourceProviderAllocation,
            consumer_id=consumer_uuid,
            resources={'VCPU': 4},
            consumer_generation=generation,
        )
        mock_alloc.microversion = version
        expected_allocation = {'resources': {'VCPU': 4}}
        if version != '1.27':
            expected_allocation['consumer_generation'] = generation
        self.placement_client.resource_provider_allocations.return_value = [
            mock_alloc
        ]

        arglist = [self.rp.id, '--allocations']
        verifylist = [
            ('uuid', self.rp.id),
            ('allocations', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.resource_provider_allocations.assert_called_once_with(
            self.rp.id
        )
        self.assertEqual((*self.expected_columns, 'allocations'), columns)
        self.assertEqual(
            (
                self.rp.id,
                'test-rp',
                1,
                {consumer_uuid: expected_allocation},
            ),
            tuple(data),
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


class TestSetResourceProvider(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        self.rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            name='new-name',
            generation=2,
            parent_provider_uuid=None,
            root_provider_uuid=None,
        )
        self.placement_client.update_resource_provider.return_value = self.rp
        self.cmd = resource_provider.SetResourceProvider(self.app, None)
        self.expected_columns = ('uuid', 'name', 'generation')

    def test_set_resource_provider(self):
        arglist = [self.rp.id, '--name', 'new-name']
        verifylist = [
            ('uuid', self.rp.id),
            ('name', 'new-name'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.update_resource_provider.assert_called_once_with(
            self.rp.id, name='new-name'
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual((self.rp.id, 'new-name', 2), tuple(data))

    def test_set_resource_provider_v14(self):
        self.set_placement_api_version('1.14')
        parent_uuid = str(uuid.uuid4())
        rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            name='new-name',
            generation=2,
            parent_provider_uuid=parent_uuid,
            root_provider_uuid=self.rp.id,
        )
        self.placement_client.update_resource_provider.return_value = rp

        arglist = [
            rp.id,
            '--name',
            'new-name',
            '--parent-provider',
            parent_uuid,
        ]
        parsed_args = self.check_parser(self.cmd, arglist, [])
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.update_resource_provider.assert_called_once_with(
            rp.id, name='new-name', parent_provider_id=parent_uuid
        )
        expected_columns = (
            'uuid',
            'name',
            'generation',
            'root_provider_uuid',
            'parent_provider_uuid',
        )
        self.assertEqual(expected_columns, columns)
        self.assertEqual(
            (rp.id, 'new-name', 2, self.rp.id, parent_uuid),
            tuple(data),
        )

    def test_set_resource_provider_pre_v14(self):
        parent_uuid = str(uuid.uuid4())
        arglist = [
            self.rp.id,
            '--name',
            'new-name',
            '--parent-provider',
            parent_uuid,
        ]
        verifylist = [
            ('uuid', self.rp.id),
            ('name', 'new-name'),
            ('parent_provider', parent_uuid),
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


class TestDeleteResourceProvider(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        self.rp_uuid = str(uuid.uuid4())
        self.cmd = resource_provider.DeleteResourceProvider(self.app, None)

    def test_delete_resource_provider(self):
        arglist = [self.rp_uuid]
        verifylist = [
            ('uuid', self.rp_uuid),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)
        self.assertIsNone(result)

        self.placement_client.delete_resource_provider.assert_called_once_with(
            self.rp_uuid, ignore_missing=False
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
