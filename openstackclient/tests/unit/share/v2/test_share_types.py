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
import copy
from unittest import mock

from manilaclient import exceptions as manila_exceptions
from manilaclient.v2 import share_types as share_types_client
from osc_lib import exceptions

from openstackclient.share.v2 import share_types
from openstackclient.tests.unit.share.v2 import fakes


class TestShareType(fakes.TestShare):
    def setUp(self):
        super().setUp()
        self.share_types_mock = self.share_client.share_types
        self.share_types_mock.reset_mock()

    def expected_data(self, resource, formatter='table'):
        required = {'driver_handles_share_servers': True}
        optional = {
            'replication_type': 'readable',
            'mount_snapshot_support': False,
            'revert_to_snapshot_support': False,
            'create_share_from_snapshot_support': True,
            'snapshot_support': True,
        }
        if formatter == 'table':
            required = 'driver_handles_share_servers : True'
            optional = (
                'replication_type : readable\n'
                'mount_snapshot_support : False\n'
                'revert_to_snapshot_support : False\n'
                'create_share_from_snapshot_support : True\n'
                'snapshot_support : True'
            )
        return (
            resource.id,
            resource.name,
            'public',
            resource.is_default,
            required,
            optional,
            resource.description,
        )


class TestFormatShareType(TestShareType):
    def test_format_preserves_resource(self):
        info = copy.deepcopy(fakes.FakeShareType.create_one_sharetype()._info)
        resource = share_types_client.ShareType(
            self.share_types_mock, copy.deepcopy(info), loaded=True
        )
        for formatter in ('table', 'json', 'table', 'json'):
            with self.subTest(formatter=formatter):
                data = share_types.format_share_type(resource, formatter)
                self.assertEqual(
                    self.expected_data(resource, formatter),
                    tuple(data[key] for key in share_types.ATTRIBUTES),
                )
                self.assertEqual(info, resource._info)
                self.assertEqual(info['extra_specs'], resource.extra_specs)
                self.assertEqual(
                    info['required_extra_specs'], resource.required_extra_specs
                )
        data['required_extra_specs']['new'] = 'value'
        self.assertEqual(info, resource._info)

    def test_legacy_visibility(self):
        for public in (True, False):
            with self.subTest(public=public):
                info = copy.deepcopy(
                    fakes.FakeShareType.create_one_sharetype()._info
                )
                del info['share_type_access:is_public']
                info['os-share-type-access:is_public'] = public
                resource = share_types_client.ShareType(
                    self.share_types_mock, info, loaded=True
                )

                data = share_types.format_share_type(resource)

                self.assertEqual(
                    'public' if public else 'private', data['visibility']
                )
                self.assertNotIn('os-share-type-access:is_public', data)

    def test_current_visibility_takes_precedence(self):
        resource = fakes.FakeShareType.create_one_sharetype(
            attrs={
                'share_type_access:is_public': False,
                'os-share-type-access:is_public': True,
            }
        )
        self.assertEqual(
            'private', share_types.format_share_type(resource)['visibility']
        )

    def test_missing_fields_keep_empty_string_output(self):
        resource = fakes.FakeShareType.create_one_sharetype()
        del resource._info['description']
        del resource._info['is_default']
        self.share_types_mock.create.return_value = resource
        self.share_types_mock.get.return_value = resource
        self.share_types_mock.list.return_value = [resource]
        for command_class, args in (
            (share_types.CreateShareType, ['example', 'false']),
            (share_types.ShowShareType, [resource.id]),
            (share_types.ListShareType, []),
        ):
            for formatter in ('table', 'json'):
                with self.subTest(command=command_class, formatter=formatter):
                    cmd = command_class(self.app, None)
                    parsed_args = self.check_parser(
                        cmd, [*args, '-f', formatter], []
                    )
                    _columns, data = cmd.take_action(parsed_args)
                    if command_class is share_types.ListShareType:
                        data = next(iter(data))
                    self.assertEqual('', data[3])
                    self.assertEqual('', data[6])


class TestCreateShareType(TestShareType):
    def setUp(self):
        super().setUp()
        self.resource = fakes.FakeShareType.create_one_sharetype()
        self.share_types_mock.create.return_value = self.resource
        self.cmd = share_types.CreateShareType(self.app, None)

    def test_create(self):
        for formatter in ('table', 'json'):
            with self.subTest(formatter=formatter):
                self.share_types_mock.create.reset_mock()
                self.resource = fakes.FakeShareType.create_one_sharetype()
                self.share_types_mock.create.return_value = self.resource
                args = self.check_parser(
                    self.cmd, ['example', 'false', '-f', formatter], []
                )

                columns, data = self.cmd.take_action(args)

                self.share_types_mock.create.assert_called_once_with(
                    name='example',
                    spec_driver_handles_share_servers=False,
                    is_public=True,
                    extra_specs={},
                )
                self.assertEqual(tuple(share_types.ATTRIBUTES), columns)
                self.assertEqual(
                    self.expected_data(self.resource, formatter), data
                )

    def test_create_options(self):
        self.set_share_api_version('2.41')
        args = self.check_parser(
            self.cmd,
            [
                'example',
                'true',
                '--public',
                'false',
                '--description',
                'desc',
                '--snapshot-support',
                'false',
                '--create-share-from-snapshot-support',
                'true',
                '--revert-to-snapshot-support',
                'false',
                '--mount-snapshot-support',
                'false',
                '--extra-specs',
                'replication_type=readable',
            ],
            [],
        )

        self.cmd.take_action(args)

        self.share_types_mock.create.assert_called_once_with(
            name='example',
            spec_driver_handles_share_servers=True,
            is_public=False,
            description='desc',
            extra_specs={
                'replication_type': 'readable',
                'snapshot_support': 'False',
                'create_share_from_snapshot_support': 'True',
                'revert_to_snapshot_support': 'False',
                'mount_snapshot_support': 'False',
            },
        )

    def test_create_false_extra_specs(self):
        args = self.check_parser(
            self.cmd,
            ['example', 'false', '--extra-specs', 'snapshot_support=False'],
            [],
        )
        self.cmd.take_action(args)
        self.assertEqual(
            {'snapshot_support': 'False'},
            self.share_types_mock.create.call_args.kwargs['extra_specs'],
        )

    def test_create_invalid_arguments(self):
        for options in (
            ['example', 'invalid'],
            ['example', 'true', '--public', 'invalid'],
            ['example', 'true', '--extra-specs', 'invalid'],
            ['example', 'true', '--extra-specs', 'snapshot_support=invalid'],
            [
                'example',
                'true',
                '--extra-specs',
                'driver_handles_share_servers=false',
            ],
            [
                'example',
                'true',
                '--snapshot-support',
                'true',
                '--extra-specs',
                'snapshot_support=false',
            ],
            ['example', 'true', '--extra-specs', 'key=one', 'key=two'],
        ):
            with self.subTest(options=options):
                args = self.check_parser(self.cmd, options, [])
                self.assertRaises(
                    exceptions.CommandError, self.cmd.take_action, args
                )
                self.share_types_mock.create.assert_not_called()

    def test_create_missing_required_arguments(self):
        for options in ([], ['example']):
            with self.subTest(options=options):
                self.assertRaises(
                    SystemExit, self.cmd.get_parser('test').parse_args, options
                )

    def test_create_description_old_version(self):
        self.set_share_api_version('2.40')
        args = self.check_parser(
            self.cmd, ['example', 'false', '--description', 'desc'], []
        )
        self.assertRaisesRegex(
            exceptions.CommandError, '2.41', self.cmd.take_action, args
        )
        self.share_types_mock.create.assert_not_called()


class TestDeleteShareType(TestShareType):
    def test_delete_multiple(self):
        resources = fakes.FakeShareType.create_share_types(count=2)
        self.share_types_mock.get.side_effect = resources
        cmd = share_types.DeleteShareType(self.app, None)
        args = self.check_parser(cmd, [r.id for r in resources], [])

        cmd.take_action(args)

        self.assertEqual(
            [mock.call(r.id) for r in resources],
            self.share_types_mock.get.call_args_list,
        )
        self.assertEqual(
            [mock.call(r) for r in resources],
            self.share_types_mock.delete.call_args_list,
        )

    def test_delete_continues_after_failure(self):
        resources = fakes.FakeShareType.create_share_types(count=2)
        self.share_types_mock.get.side_effect = resources
        self.share_types_mock.delete.side_effect = [
            RuntimeError('failed'),
            None,
        ]
        cmd = share_types.DeleteShareType(self.app, None)
        args = self.check_parser(cmd, [r.id for r in resources], [])

        self.assertRaisesRegex(
            exceptions.CommandError,
            '1 of 2 share types failed to delete',
            cmd.take_action,
            args,
        )
        self.assertEqual(
            [mock.call(r) for r in resources],
            self.share_types_mock.delete.call_args_list,
        )


class TestSetShareType(TestShareType):
    def setUp(self):
        super().setUp()
        self.resource = fakes.FakeShareType.create_one_sharetype(
            methods={'update': mock.Mock(), 'set_keys': mock.Mock()}
        )
        self.share_types_mock.get.return_value = self.resource
        self.cmd = share_types.SetShareType(self.app, None)

    def test_set_properties_and_specs(self):
        self.set_share_api_version('2.50')
        args = self.check_parser(
            self.cmd,
            [
                self.resource.id,
                '--name',
                'new',
                '--description',
                '',
                '--public',
                'false',
                '--extra-specs',
                'snapshot_support=False',
            ],
            [],
        )
        self.cmd.take_action(args)
        self.resource.update.assert_called_once_with(
            name='new', description='', is_public=False
        )
        self.resource.set_keys.assert_called_once_with(
            {'snapshot_support': 'False'}
        )

    def test_set_specs_without_property_update(self):
        args = self.check_parser(
            self.cmd, [self.resource.id, '--extra-specs', 'key=value'], []
        )
        self.cmd.take_action(args)
        self.resource.update.assert_not_called()
        self.resource.set_keys.assert_called_once_with({'key': 'value'})

    def test_set_properties_old_version(self):
        self.set_share_api_version('2.49')
        for option in ('--name', '--description', '--public'):
            with self.subTest(option=option):
                args = self.check_parser(
                    self.cmd, [self.resource.id, option, 'true'], []
                )
                self.assertRaisesRegex(
                    exceptions.CommandError, '2.50', self.cmd.take_action, args
                )
                self.resource.update.assert_not_called()
                self.resource.set_keys.assert_not_called()

    def test_set_invalid_input_before_writes(self):
        self.set_share_api_version('2.50')
        for options in (
            ['--public', 'invalid'],
            ['--extra-specs', 'malformed'],
            ['--extra-specs', 'snapshot_support=invalid'],
            ['--extra-specs', 'key=one', 'key=two'],
        ):
            with self.subTest(options=options):
                args = self.check_parser(
                    self.cmd, [self.resource.id, '--name', 'new', *options], []
                )
                self.assertRaises(
                    exceptions.CommandError, self.cmd.take_action, args
                )
                self.resource.update.assert_not_called()
                self.resource.set_keys.assert_not_called()

    def test_set_api_errors(self):
        self.set_share_api_version('2.50')
        for method, options, message in (
            (self.resource.update, ['--name', 'new'], 'properties'),
            (
                self.resource.set_keys,
                ['--extra-specs', 'key=value'],
                'extra specs',
            ),
        ):
            with self.subTest(options=options):
                method.side_effect = RuntimeError('failed')
                args = self.check_parser(
                    self.cmd, [self.resource.id, *options], []
                )
                self.assertRaisesRegex(
                    exceptions.CommandError,
                    message,
                    self.cmd.take_action,
                    args,
                )
                method.side_effect = None


class TestUnsetShareType(TestShareType):
    def setUp(self):
        super().setUp()
        self.resource = fakes.FakeShareType.create_one_sharetype(
            methods={'unset_keys': mock.Mock()}
        )
        self.share_types_mock.get.return_value = self.resource
        self.cmd = share_types.UnsetShareType(self.app, None)

    def test_unset_specs(self):
        args = self.check_parser(
            self.cmd, [self.resource.id, 'key1', 'key2'], []
        )
        self.cmd.take_action(args)
        self.resource.unset_keys.assert_called_once_with(['key1', 'key2'])

    def test_unset_failure(self):
        self.resource.unset_keys.side_effect = RuntimeError('failed')
        args = self.check_parser(self.cmd, [self.resource.id, 'key'], [])
        self.assertRaisesRegex(
            exceptions.CommandError, 'extra spec', self.cmd.take_action, args
        )


class TestFindShareType(TestShareType):
    def test_find_default_by_name(self):
        named_type = fakes.FakeShareType.create_one_sharetype(
            attrs={'name': 'default', 'is_default': False}
        )
        configured_default = fakes.FakeShareType.create_one_sharetype(
            attrs={'name': 'gold', 'is_default': True}
        )
        self.share_types_mock.find.return_value = named_type
        self.share_types_mock.get.return_value = configured_default

        result = share_types.find_share_type(self.share_types_mock, 'default')

        self.assertIs(named_type, result)
        self.share_types_mock.find.assert_called_once_with(name='default')
        self.share_types_mock.get.assert_not_called()

    def test_find_default_not_found(self):
        self.share_types_mock.find.side_effect = manila_exceptions.NotFound(
            404
        )

        self.assertRaisesRegex(
            exceptions.CommandError,
            "No sharetype with a name or ID of 'default' exists",
            share_types.find_share_type,
            self.share_types_mock,
            'default',
        )

        self.share_types_mock.get.assert_not_called()

    def test_find_default_ambiguous(self):
        self.share_types_mock.find.side_effect = (
            manila_exceptions.NoUniqueMatch
        )

        self.assertRaisesRegex(
            exceptions.CommandError,
            "More than one sharetype exists with the name 'default'",
            share_types.find_share_type,
            self.share_types_mock,
            'default',
        )

        self.share_types_mock.get.assert_not_called()

    def test_find_other_names_and_ids(self):
        for name_or_id in (
            'gold',
            'Default',
            '12345678-1234-1234-1234-123456789abc',
        ):
            with self.subTest(name_or_id=name_or_id):
                with mock.patch.object(
                    share_types.oscutils, 'find_resource'
                ) as find_resource:
                    result = share_types.find_share_type(
                        self.share_types_mock, name_or_id
                    )

                    self.assertIs(find_resource.return_value, result)
                    find_resource.assert_called_once_with(
                        self.share_types_mock, name_or_id
                    )


class TestShareTypeDefaultLookup(TestShareType):
    commands = (
        (share_types.ShowShareType, ['default']),
        (share_types.DeleteShareType, ['default']),
        (share_types.SetShareType, ['default', '--name', 'renamed']),
        (share_types.UnsetShareType, ['default', 'custom_spec']),
    )

    def test_commands_resolve_default_by_name(self):
        self.set_share_api_version('2.50')
        for command_class, args in self.commands:
            with self.subTest(command=command_class.__name__):
                self.share_types_mock.reset_mock()
                named_type = fakes.FakeShareType.create_one_sharetype(
                    attrs={'name': 'default', 'is_default': False},
                    methods={
                        'update': mock.Mock(),
                        'unset_keys': mock.Mock(),
                    },
                )
                self.share_types_mock.find.return_value = named_type
                self.share_types_mock.get.return_value = (
                    fakes.FakeShareType.create_one_sharetype(
                        attrs={'name': 'gold', 'is_default': True}
                    )
                )
                cmd = command_class(self.app, None)
                parsed_args = self.check_parser(cmd, args, [])

                result = cmd.take_action(parsed_args)

                self.share_types_mock.find.assert_called_once_with(
                    name='default'
                )
                self.share_types_mock.get.assert_not_called()
                if command_class is share_types.ShowShareType:
                    columns, data = result
                    self.assertEqual(named_type.id, data[columns.index('id')])
                elif command_class is share_types.DeleteShareType:
                    self.share_types_mock.delete.assert_called_once_with(
                        named_type
                    )
                elif command_class is share_types.SetShareType:
                    named_type.update.assert_called_once_with(name='renamed')
                else:
                    named_type.unset_keys.assert_called_once_with(
                        ['custom_spec']
                    )

    def test_commands_do_not_fall_back_to_configured_default(self):
        for command_class, args in self.commands:
            with self.subTest(command=command_class.__name__):
                self.share_types_mock.reset_mock()
                self.share_types_mock.find.side_effect = (
                    manila_exceptions.NotFound(404)
                )
                cmd = command_class(self.app, None)
                parsed_args = self.check_parser(cmd, args, [])

                self.assertRaises(
                    exceptions.CommandError, cmd.take_action, parsed_args
                )

                self.share_types_mock.find.assert_called_once_with(
                    name='default'
                )
                self.share_types_mock.get.assert_not_called()
                self.share_types_mock.delete.assert_not_called()


class TestListShareType(TestShareType):
    def setUp(self):
        super().setUp()
        self.share_types_list = fakes.FakeShareType.create_share_types(count=3)
        self.share_types_mock.list.return_value = self.share_types_list
        self.cmd = share_types.ListShareType(self.app, None)

    def test_share_type_list_no_options(self):
        arglist = []
        verifylist = []
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        columns, data = self.cmd.take_action(parsed_args)

        self.share_types_mock.list.assert_called_once_with(
            search_opts={}, show_all=False
        )
        self.assertEqual(
            [
                'ID',
                'Name',
                'Visibility',
                'Is Default',
                'Required Extra Specs',
                'Optional Extra Specs',
                'Description',
            ],
            columns,
        )
        self.assertEqual(
            [self.expected_data(item) for item in self.share_types_list],
            list(data),
        )

    def test_share_type_list_all(self):
        arglist = ['--all']
        verifylist = [('all', True)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.cmd.take_action(parsed_args)

        self.share_types_mock.list.assert_called_once_with(
            search_opts={}, show_all=True
        )

    def test_share_type_list_json(self):
        parsed_args = self.check_parser(self.cmd, ['-f', 'json'], [])

        _columns, data = self.cmd.take_action(parsed_args)

        self.assertEqual(
            [
                self.expected_data(item, 'json')
                for item in self.share_types_list
            ],
            list(data),
        )

    def test_share_type_list_extra_specs(self):
        self.set_share_api_version('2.43')
        parsed_args = self.check_parser(
            self.cmd, ['--extra-specs', 'snapshot_support=False'], []
        )

        self.cmd.take_action(parsed_args)

        self.share_types_mock.list.assert_called_once_with(
            search_opts={'extra_specs': {'snapshot_support': 'False'}},
            show_all=False,
        )

    def test_share_type_list_extra_specs_old_version(self):
        self.set_share_api_version('2.42')
        parsed_args = self.check_parser(
            self.cmd, ['--extra-specs', 'snapshot_support=False'], []
        )

        self.assertRaisesRegex(
            exceptions.CommandError, '2.43', self.cmd.take_action, parsed_args
        )
        self.share_types_mock.list.assert_not_called()


class TestShowShareType(TestShareType):
    def setUp(self):
        super().setUp()
        self.share_type = fakes.FakeShareType.create_one_sharetype()
        self.share_types_mock.get.return_value = self.share_type
        self.cmd = share_types.ShowShareType(self.app, None)

    def test_share_type_show(self):
        arglist = [self.share_type.id]
        verifylist = [('share_type', self.share_type.id)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        columns, data = self.cmd.take_action(parsed_args)

        self.share_types_mock.get.assert_called_once_with(self.share_type.id)
        self.assertEqual(tuple(share_types.ATTRIBUTES), columns)
        self.assertEqual(self.expected_data(self.share_type), data)

    def test_share_type_show_json(self):
        parsed_args = self.check_parser(
            self.cmd, [self.share_type.id, '-f', 'json'], []
        )

        columns, data = self.cmd.take_action(parsed_args)

        self.assertEqual(tuple(share_types.ATTRIBUTES), columns)
        self.assertEqual(self.expected_data(self.share_type, 'json'), data)
