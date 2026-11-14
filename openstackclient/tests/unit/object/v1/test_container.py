#   Copyright 2013 OpenStack Foundation
#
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
#


import io
from unittest import mock

from openstack import exceptions as sdk_exceptions
from openstack.object_store.v1 import container as _container
from openstack.object_store.v1 import obj as _obj
from osc_lib.cli import format_columns

from openstackclient.object.v1 import container
from openstackclient.tests.unit.object.v1 import fakes as object_fakes


class TestContainerDelete(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = container.DeleteContainer(self.app, None)

    def test_container_delete(self):
        parsed_args = self.check_parser(self.cmd, ['first', 'second'], [])
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.assertEqual(
            ['first', 'second'],
            [
                call.args[0]
                for call in self.object_store_sdk_client.delete_container.call_args_list
            ],
        )
        for (
            call
        ) in self.object_store_sdk_client.delete_container.call_args_list:
            self.assertEqual({'ignore_missing': False}, call.kwargs)
        self.object_store_sdk_client.objects.assert_not_called()
        self.object_store_sdk_client.delete_object.assert_not_called()

    def test_recursive_delete(self):
        for option in (
            '--recursive',
            '-r',
        ):
            with self.subTest(option=option):
                self.object_store_sdk_client.reset_mock()
                self.object_store_sdk_client.objects.return_value = [
                    _obj.Object(id='object', container='container'),
                ]
                parsed_args = self.check_parser(
                    self.cmd,
                    [option, 'container'],
                    [],
                )
                self.assertIsNone(self.cmd.take_action(parsed_args))
                self.object_store_sdk_client.objects.assert_called_once_with(
                    'container'
                )
                call = self.object_store_sdk_client.delete_object.call_args
                self.assertEqual('object', call.args[0].id)
                self.assertEqual('container', call.args[0].container)
                self.assertFalse(call.args[0].is_static_large_object)
                self.assertEqual({'ignore_missing': False}, call.kwargs)
                self.object_store_sdk_client.delete_container.assert_called_once_with(
                    'container',
                    ignore_missing=False,
                )

    def test_delete_missing_container(self):
        self.object_store_sdk_client.delete_container.side_effect = (
            sdk_exceptions.NotFoundException('missing')
        )
        parsed_args = self.check_parser(self.cmd, ['missing'], [])
        self.assertRaises(
            sdk_exceptions.NotFoundException, self.cmd.take_action, parsed_args
        )
        self.object_store_sdk_client.delete_container.assert_called_once_with(
            'missing', ignore_missing=False
        )


class TestContainerList(object_fakes.TestObjectV1):
    columns = ('Name',)

    def setUp(self):
        super().setUp()

        # Get the command object to test
        self.cmd = container.ListContainer(self.app, None)

    def test_object_list_containers_no_options(self):
        self.object_store_sdk_client.containers.return_value = [
            _container.Container.existing(**object_fakes.CONTAINER),
            _container.Container.existing(**object_fakes.CONTAINER_3),
            _container.Container.existing(**object_fakes.CONTAINER_2),
        ]

        arglist = []
        verifylist = []
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.containers.assert_called_with(
            paginated=False
        )

        self.assertEqual(self.columns, columns)
        datalist = (
            (object_fakes.container_name,),
            (object_fakes.container_name_3,),
            (object_fakes.container_name_2,),
        )
        self.assertEqual(datalist, tuple(data))

    def test_object_list_containers_prefix(self):
        self.object_store_sdk_client.containers.return_value = [
            _container.Container.existing(**object_fakes.CONTAINER),
            _container.Container.existing(**object_fakes.CONTAINER_3),
        ]

        arglist = [
            '--prefix',
            'bit',
        ]
        verifylist = [
            ('prefix', 'bit'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.containers.assert_called_with(
            paginated=False,
            prefix='bit',
        )

        self.assertEqual(self.columns, columns)
        datalist = (
            (object_fakes.container_name,),
            (object_fakes.container_name_3,),
        )
        self.assertEqual(datalist, tuple(data))

    def test_object_list_containers_marker(self):
        self.object_store_sdk_client.containers.return_value = [
            _container.Container.existing(**object_fakes.CONTAINER),
            _container.Container.existing(**object_fakes.CONTAINER_3),
        ]

        arglist = [
            '--marker',
            object_fakes.container_name,
            '--end-marker',
            object_fakes.container_name_3,
        ]
        verifylist = [
            ('marker', object_fakes.container_name),
            ('end_marker', object_fakes.container_name_3),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.containers.assert_called_with(
            paginated=False,
            marker=object_fakes.container_name,
            end_marker=object_fakes.container_name_3,
        )

        self.assertEqual(self.columns, columns)
        datalist = (
            (object_fakes.container_name,),
            (object_fakes.container_name_3,),
        )
        self.assertEqual(datalist, tuple(data))

    def test_object_list_containers_limit(self):
        self.object_store_sdk_client.containers.return_value = [
            _container.Container.existing(**object_fakes.CONTAINER),
            _container.Container.existing(**object_fakes.CONTAINER_3),
        ]

        arglist = [
            '--limit',
            '2',
        ]
        verifylist = [
            ('limit', 2),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.containers.assert_called_with(
            paginated=False,
            limit=2,
        )

        self.assertEqual(self.columns, columns)
        datalist = (
            (object_fakes.container_name,),
            (object_fakes.container_name_3,),
        )
        self.assertEqual(datalist, tuple(data))

    def test_object_list_containers_long(self):
        self.object_store_sdk_client.containers.return_value = [
            _container.Container.existing(**object_fakes.CONTAINER),
            _container.Container.existing(**object_fakes.CONTAINER_3),
        ]

        arglist = [
            '--long',
        ]
        verifylist = [
            ('long', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.containers.assert_called_with(
            paginated=False
        )

        collist = ('Name', 'Bytes', 'Count')
        self.assertEqual(collist, columns)
        datalist = (
            (
                object_fakes.container_name,
                object_fakes.container_bytes,
                object_fakes.container_count,
            ),
            (
                object_fakes.container_name_3,
                object_fakes.container_bytes * 3,
                object_fakes.container_count * 3,
            ),
        )
        self.assertEqual(datalist, tuple(data))

    def test_object_list_containers_all(self):
        self.object_store_sdk_client.containers.return_value = [
            _container.Container.existing(**object_fakes.CONTAINER),
            _container.Container.existing(**object_fakes.CONTAINER_2),
            _container.Container.existing(**object_fakes.CONTAINER_3),
        ]

        arglist = [
            '--all',
        ]
        verifylist = [
            ('all', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.containers.assert_called_with(
            paginated=True,
        )

        self.assertEqual(self.columns, columns)
        datalist = (
            (object_fakes.container_name,),
            (object_fakes.container_name_2,),
            (object_fakes.container_name_3,),
        )
        self.assertEqual(datalist, tuple(data))


class TestContainerShow(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = container.ShowContainer(self.app, None)
        self.object_store_sdk_client.get_endpoint.return_value = (
            object_fakes.ENDPOINT
        )
        self.resource = _container.Container(
            name=object_fakes.container_name,
            bytes_used=1024,
            object_count=2,
            storage_policy='Policy-0',
        )
        self.resource.metadata = {}
        self.object_store_sdk_client.get_container_metadata.return_value = (
            self.resource
        )

    def test_container_show(self):
        parsed_args = self.check_parser(
            self.cmd,
            [object_fakes.container_name],
            [('container', object_fakes.container_name)],
        )
        columns, data = self.cmd.take_action(parsed_args)
        self.object_store_sdk_client.get_container_metadata.assert_called_once_with(
            object_fakes.container_name
        )
        self.assertEqual(
            (
                'account',
                'bytes_used',
                'container',
                'object_count',
                'storage_policy',
            ),
            columns,
        )
        self.assertEqual(
            (
                object_fakes.ACCOUNT_ID,
                1024,
                object_fakes.container_name,
                2,
                'Policy-0',
            ),
            data,
        )

    def test_container_show_metadata(self):
        self.resource.metadata = {'first': 'one'}
        self.resource.read_ACL = '.r:*'
        self.resource.write_ACL = 'project:user'
        self.resource.sync_to = 'https://example.com/container'
        self.resource.sync_key = 'sync-key'
        parsed_args = self.check_parser(
            self.cmd, [object_fakes.container_name], []
        )
        columns, data = self.cmd.take_action(parsed_args)
        self.assertEqual(
            (
                'account',
                'bytes_used',
                'container',
                'object_count',
                'properties',
                'read_acl',
                'storage_policy',
                'sync_key',
                'sync_to',
                'write_acl',
            ),
            columns,
        )
        self.assertItemEqual(
            (
                object_fakes.ACCOUNT_ID,
                1024,
                object_fakes.container_name,
                2,
                format_columns.DictColumn({'first': 'one'}),
                '.r:*',
                'Policy-0',
                'sync-key',
                'https://example.com/container',
                'project:user',
            ),
            data,
        )

    def test_container_show_empty_acl(self):
        self.resource.read_ACL = ''
        parsed_args = self.check_parser(
            self.cmd, [object_fakes.container_name], []
        )
        columns, data = self.cmd.take_action(parsed_args)
        self.assertEqual('', dict(zip(columns, data))['read_acl'])

    def test_container_show_counters(self):
        for count in (
            0,
            None,
        ):
            with self.subTest(count=count):
                self.object_store_sdk_client.reset_mock()
                self.resource.bytes_used = count
                self.resource.object_count = count
                parsed_args = self.check_parser(
                    self.cmd, [object_fakes.container_name], []
                )
                columns, data = self.cmd.take_action(parsed_args)
                result = dict(zip(columns, data))
                self.assertEqual(count, result['bytes_used'])
                self.assertEqual(count, result['object_count'])


class TestContainerSet(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = container.SetContainer(self.app, None)

    def test_container_set(self):
        parsed_args = self.check_parser(
            self.cmd,
            [
                object_fakes.container_name,
                '--property',
                'first=one',
                '--property',
                'second=two',
            ],
            [('property', {'first': 'one', 'second': 'two'})],
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.set_container_metadata.assert_called_once_with(
            object_fakes.container_name,
            refresh=False,
            **{
                'X-Container-Meta-first': 'one',
                'X-Container-Meta-second': 'two',
            },
        )

    def test_container_set_system_named_properties(self):
        properties = {
            'read_ACL': '.r:*',
            'sync_key': 'value',
            'content-type': 'value',
            'refresh': 'value',
            'container': 'value',
            'X-Container-Meta-prefixed': 'value',
        }
        args = [object_fakes.container_name]
        for key, value in properties.items():
            args.extend(['--property', f'{key}={value}'])
        parsed_args = self.check_parser(self.cmd, args, [])
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.set_container_metadata.assert_called_once_with(
            object_fakes.container_name,
            refresh=False,
            **{
                'X-Container-Meta-' + key: value
                for key, value in properties.items()
            },
        )

    def test_container_set_non_ascii(self):
        parsed_args = self.check_parser(
            self.cmd,
            [
                object_fakes.container_name,
                '--property',
                'first=one',
                '--property',
                'key=café',
                '--property',
                'café=value',
            ],
            [],
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.set_container_metadata.assert_called_once_with(
            object_fakes.container_name,
            refresh=False,
            **{'X-Container-Meta-first': 'one'},
        )
        self.assertIn(
            'Cannot set property key to non-ascii value', self.log.output
        )
        self.assertIn(
            'Cannot set property café to non-ascii value', self.log.output
        )

    def test_container_set_only_non_ascii(self):
        parsed_args = self.check_parser(
            self.cmd,
            [object_fakes.container_name, '--property', 'key=café'],
            [],
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.set_container_metadata.assert_not_called()

    def test_container_set_no_property(self):
        parsed_args = self.check_parser(
            self.cmd, [object_fakes.container_name], []
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.set_container_metadata.assert_not_called()
        self.object_store_sdk_client.delete_container_metadata.assert_not_called()

    def test_container_set_acl(self):
        for read_acl, write_acl in (('.r:*', 'project:user'), ('', '')):
            with self.subTest(read_acl=read_acl, write_acl=write_acl):
                self.object_store_sdk_client.reset_mock()
                parsed_args = self.check_parser(
                    self.cmd,
                    [
                        'container',
                        '--read-acl',
                        read_acl,
                        '--write-acl',
                        write_acl,
                        '--property',
                        'read_ACL=custom',
                        '--property',
                        'write_ACL=custom',
                    ],
                    [],
                )
                self.assertIsNone(self.cmd.take_action(parsed_args))
                setter = self.object_store_sdk_client.set_container_metadata
                setter.assert_called_once_with(
                    'container',
                    refresh=False,
                    read_ACL=read_acl,
                    write_ACL=write_acl,
                    **{
                        'X-Container-Meta-read_ACL': 'custom',
                        'X-Container-Meta-write_ACL': 'custom',
                    },
                )
                metadata = setter.call_args.kwargs.copy()
                metadata.pop('refresh')
                self.assertEqual(
                    {
                        'x-container-read': read_acl,
                        'x-container-write': write_acl,
                        'X-Container-Meta-read_ACL': 'custom',
                        'X-Container-Meta-write_ACL': 'custom',
                    },
                    _container.Container()._calculate_headers(metadata),
                )


class TestContainerUnset(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = container.UnsetContainer(self.app, None)

    def test_container_unset(self):
        parsed_args = self.check_parser(
            self.cmd,
            [
                object_fakes.container_name,
                '--property',
                'first',
                '--property',
                'read_ACL',
                '--property',
                'sync_key',
            ],
            [('property', ['first', 'read_ACL', 'sync_key'])],
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.delete_container_metadata.assert_called_once_with(
            object_fakes.container_name,
            [
                'X-Container-Meta-first',
                'X-Container-Meta-read_ACL',
                'X-Container-Meta-sync_key',
            ],
        )

    def test_container_unset_no_property(self):
        parsed_args = self.check_parser(
            self.cmd, [object_fakes.container_name], []
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.set_container_metadata.assert_not_called()
        self.object_store_sdk_client.delete_container_metadata.assert_not_called()

    def test_container_unset_acl(self):
        for option, attr, header in (
            ('--read-acl', 'read_ACL', 'x-container-read'),
            ('--write-acl', 'write_ACL', 'x-container-write'),
        ):
            with self.subTest(option=option):
                self.object_store_sdk_client.reset_mock()
                parsed_args = self.check_parser(
                    self.cmd, ['container', option], []
                )
                self.assertIsNone(self.cmd.take_action(parsed_args))
                setter = self.object_store_sdk_client.set_container_metadata
                setter.assert_called_once_with(
                    'container', refresh=False, **{attr: ''}
                )
                metadata = setter.call_args.kwargs.copy()
                metadata.pop('refresh')
                self.assertEqual(
                    {header: ''},
                    _container.Container()._calculate_headers(metadata),
                )
                self.object_store_sdk_client.delete_container_metadata.assert_not_called()


class TestContainerCreate(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = container.CreateContainer(self.app, None)
        self.object_store_sdk_client.get_endpoint.return_value = (
            object_fakes.ENDPOINT
        )

    def test_create(self):
        for options, attrs in (
            ([], {}),
            (['--storage-policy', 'Policy-1'], {'storage_policy': 'Policy-1'}),
            (['--public'], {'read_ACL': '.r:*,.rlistings'}),
            (
                [
                    '--read-acl',
                    'project:user',
                    '--write-acl',
                    'project:writer',
                ],
                {'read_ACL': 'project:user', 'write_ACL': 'project:writer'},
            ),
        ):
            with self.subTest(options=options):
                self.object_store_sdk_client.reset_mock()
                self.object_store_sdk_client.create_container.return_value = (
                    _container.Container(name='container', transaction_id='tx')
                )
                parsed_args = self.check_parser(
                    self.cmd, ['container', *options], []
                )
                columns, data = self.cmd.take_action(parsed_args)
                self.assertEqual(
                    ('account', 'container', 'x-trans-id'), columns
                )
                self.assertEqual(
                    [(object_fakes.ACCOUNT_ID, 'container', 'tx')], list(data)
                )
                self.object_store_sdk_client.create_container.assert_called_once_with(
                    'container', **attrs
                )

    def test_create_multiple(self):
        self.object_store_sdk_client.create_container.side_effect = [
            _container.Container(name=name, transaction_id='tx')
            for name in ('first', 'second')
        ]
        parsed_args = self.check_parser(self.cmd, ['first', 'second'], [])
        _, data = self.cmd.take_action(parsed_args)
        self.assertEqual(
            [
                (object_fakes.ACCOUNT_ID, name, 'tx')
                for name in ('first', 'second')
            ],
            list(data),
        )
        self.assertEqual(
            [mock.call('first'), mock.call('second')],
            self.object_store_sdk_client.create_container.call_args_list,
        )


class TestContainerSave(object_fakes.TestObjectV1):
    def test_save_to_stdout(self):
        client = self.object_store_sdk_client
        client.objects.return_value = iter([_obj.Object(name='-')])
        client.stream_object.return_value = iter(
            [b'file ', b'content\x00\xff']
        )
        output = io.BytesIO()
        self.app.stdout = io.TextIOWrapper(output, encoding='utf-8')
        self.addCleanup(self.app.stdout.close)
        cmd = container.SaveContainer(self.app, None)
        parsed_args = self.check_parser(cmd, ['container'], [])
        self.assertIsNone(cmd.take_action(parsed_args))
        self.assertEqual(b'file content\x00\xff', output.getvalue())
        self.assertFalse(output.closed)
        client.stream_object.assert_called_once_with(
            '-', container='container', chunk_size=64 * 1024
        )

    def test_save_all_objects(self):
        client = self.object_store_sdk_client
        client.objects.return_value = iter(
            [
                _obj.Object(name='nested/first'),
                _obj.Object(name='nested/second'),
            ]
        )
        cmd = container.SaveContainer(self.app, None)
        parsed_args = self.check_parser(cmd, ['container'], [])
        with mock.patch.object(container.common, 'save_object') as save:
            self.assertIsNone(cmd.take_action(parsed_args))
        client.objects.assert_called_once_with('container')
        self.assertEqual(
            [
                mock.call(client, 'container', 'nested/first', stdout=None),
                mock.call(client, 'container', 'nested/second', stdout=None),
            ],
            save.call_args_list,
        )
