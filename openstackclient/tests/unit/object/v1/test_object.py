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
import os
from unittest import mock

import fixtures
from openstack import exceptions as sdk_exceptions
from openstack.object_store.v1 import obj as _obj
from osc_lib.cli import format_columns
from osc_lib import exceptions

from openstackclient.object.v1 import object as obj
from openstackclient.tests.unit.object.v1 import fakes as object_fakes
from openstackclient.tests.unit import utils


class TestObjectList(object_fakes.TestObjectV1):
    columns = ('Name',)
    datalist = ((object_fakes.object_name_2,),)

    def setUp(self):
        super().setUp()

        # Get the command object to test
        self.cmd = obj.ListObject(self.app, None)

    def test_object_list_objects_no_options(self):
        self.object_store_sdk_client.objects.return_value = [
            _obj.Object.existing(**object_fakes.OBJECT),
            _obj.Object.existing(**object_fakes.OBJECT_2),
        ]

        arglist = [
            object_fakes.container_name,
        ]
        verifylist = [
            ('container', object_fakes.container_name),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.objects.assert_called_with(
            paginated=False,
            container=object_fakes.container_name,
        )

        self.assertEqual(self.columns, columns)
        datalist = (
            (object_fakes.object_name_1,),
            (object_fakes.object_name_2,),
        )
        self.assertEqual(datalist, tuple(data))

    def test_object_list_objects_prefix(self):
        self.object_store_sdk_client.objects.return_value = [
            _obj.Object.existing(**object_fakes.OBJECT_2),
        ]

        arglist = [
            '--prefix',
            'floppy',
            object_fakes.container_name_2,
        ]
        verifylist = [
            ('prefix', 'floppy'),
            ('container', object_fakes.container_name_2),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.objects.assert_called_with(
            paginated=False,
            container=object_fakes.container_name_2,
            prefix='floppy',
        )

        self.assertEqual(self.columns, columns)
        self.assertEqual(self.datalist, tuple(data))

    def test_object_list_objects_delimiter(self):
        self.object_store_sdk_client.objects.return_value = [
            _obj.Object.existing(**object_fakes.OBJECT_2),
        ]

        arglist = [
            '--delimiter',
            '=',
            object_fakes.container_name_2,
        ]
        verifylist = [
            ('delimiter', '='),
            ('container', object_fakes.container_name_2),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.objects.assert_called_with(
            paginated=False,
            container=object_fakes.container_name_2,
            delimiter='=',
        )

        self.assertEqual(self.columns, columns)
        self.assertEqual(self.datalist, tuple(data))

    def test_object_list_objects_marker(self):
        self.object_store_sdk_client.objects.return_value = [
            _obj.Object.existing(**object_fakes.OBJECT_2),
        ]

        arglist = [
            '--marker',
            object_fakes.object_name_2,
            object_fakes.container_name_2,
        ]
        verifylist = [
            ('marker', object_fakes.object_name_2),
            ('container', object_fakes.container_name_2),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.objects.assert_called_with(
            paginated=False,
            container=object_fakes.container_name_2,
            marker=object_fakes.object_name_2,
        )

        self.assertEqual(self.columns, columns)
        self.assertEqual(self.datalist, tuple(data))

    def test_object_list_objects_end_marker(self):
        self.object_store_sdk_client.objects.return_value = [
            _obj.Object.existing(**object_fakes.OBJECT_2),
        ]

        arglist = [
            '--end-marker',
            object_fakes.object_name_2,
            object_fakes.container_name_2,
        ]
        verifylist = [
            ('end_marker', object_fakes.object_name_2),
            ('container', object_fakes.container_name_2),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.objects.assert_called_with(
            paginated=False,
            container=object_fakes.container_name_2,
            end_marker=object_fakes.object_name_2,
        )

        self.assertEqual(self.columns, columns)
        self.assertEqual(self.datalist, tuple(data))

    def test_object_list_objects_limit(self):
        self.object_store_sdk_client.objects.return_value = [
            _obj.Object.existing(**object_fakes.OBJECT_2),
        ]

        arglist = [
            '--limit',
            '2',
            object_fakes.container_name_2,
        ]
        verifylist = [
            ('limit', 2),
            ('container', object_fakes.container_name_2),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.objects.assert_called_with(
            paginated=False,
            container=object_fakes.container_name_2,
            limit=2,
        )

        self.assertEqual(self.columns, columns)
        self.assertEqual(self.datalist, tuple(data))

    def test_object_list_objects_long(self):
        self.object_store_sdk_client.objects.return_value = [
            _obj.Object.existing(**object_fakes.OBJECT),
            _obj.Object.existing(**object_fakes.OBJECT_2),
        ]

        arglist = [
            '--long',
            object_fakes.container_name,
        ]
        verifylist = [
            ('long', True),
            ('container', object_fakes.container_name),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.objects.assert_called_with(
            paginated=False,
            container=object_fakes.container_name,
        )

        collist = ('Name', 'Bytes', 'Hash', 'Content Type', 'Last Modified')
        self.assertEqual(collist, columns)
        datalist = (
            (
                object_fakes.object_name_1,
                object_fakes.object_bytes_1,
                object_fakes.object_hash_1,
                object_fakes.object_content_type_1,
                object_fakes.object_modified_1,
            ),
            (
                object_fakes.object_name_2,
                object_fakes.object_bytes_2,
                object_fakes.object_hash_2,
                object_fakes.object_content_type_2,
                object_fakes.object_modified_2,
            ),
        )
        self.assertEqual(datalist, tuple(data))

    def test_object_list_objects_all(self):
        self.object_store_sdk_client.objects.return_value = [
            _obj.Object.existing(**object_fakes.OBJECT),
            _obj.Object.existing(**object_fakes.OBJECT_2),
        ]

        arglist = [
            '--all',
            object_fakes.container_name,
        ]
        verifylist = [
            ('all', True),
            ('container', object_fakes.container_name),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        # In base command class Lister in cliff, abstract method take_action()
        # returns a tuple containing the column names and an iterable
        # containing the data to be listed.
        columns, data = self.cmd.take_action(parsed_args)

        self.object_store_sdk_client.objects.assert_called_with(
            container=object_fakes.container_name,
            paginated=True,
        )

        self.assertEqual(self.columns, columns)
        datalist = (
            (object_fakes.object_name_1,),
            (object_fakes.object_name_2,),
        )
        self.assertEqual(datalist, tuple(data))

    def test_list_subdirectory_and_filters(self):
        self.object_store_sdk_client.objects.return_value = [
            _obj.Object(subdir='directory/')
        ]
        parsed_args = self.check_parser(
            self.cmd,
            [
                'container',
                '--all',
                '--delimiter',
                '/',
                '--end-marker',
                'z',
                '--limit',
                '1',
            ],
            [],
        )
        columns, data = self.cmd.take_action(parsed_args)
        self.assertEqual(('Name',), columns)
        self.assertEqual([('directory/',)], list(data))
        self.object_store_sdk_client.objects.assert_called_once_with(
            container='container',
            paginated=True,
            delimiter='/',
            end_marker='z',
            limit=1,
        )


class TestObjectShow(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = obj.ShowObject(self.app, None)
        self.object_store_sdk_client.get_endpoint.return_value = (
            object_fakes.ENDPOINT
        )
        self.resource = _obj.Object(
            id=object_fakes.object_name_1,
            container=object_fakes.container_name,
            content_type='text/plain',
        )
        self.resource.metadata = {}
        self.object_store_sdk_client.get_object_metadata.return_value = (
            self.resource
        )

    def test_object_show(self):
        parsed_args = self.check_parser(
            self.cmd,
            [object_fakes.container_name, object_fakes.object_name_1],
            [
                ('container', object_fakes.container_name),
                ('object', object_fakes.object_name_1),
            ],
        )
        columns, data = self.cmd.take_action(parsed_args)
        self.object_store_sdk_client.get_object_metadata.assert_called_once_with(
            object_fakes.object_name_1, container=object_fakes.container_name
        )
        self.assertEqual(
            ('account', 'container', 'content-type', 'object'), columns
        )
        self.assertEqual(
            (
                object_fakes.ACCOUNT_ID,
                object_fakes.container_name,
                'text/plain',
                object_fakes.object_name_1,
            ),
            data,
        )

    def test_object_show_metadata(self):
        self.resource.content_length = 80
        self.resource.last_modified_at = 'yesterday'
        self.resource.etag = 'checksum'
        self.resource.manifest = 'container/prefix'
        self.resource.metadata = {'first': 'one'}
        parsed_args = self.check_parser(
            self.cmd,
            [object_fakes.container_name, object_fakes.object_name_1],
            [],
        )
        columns, data = self.cmd.take_action(parsed_args)
        self.assertEqual(
            (
                'account',
                'container',
                'content-length',
                'content-type',
                'etag',
                'last-modified',
                'object',
                'properties',
                'x-object-manifest',
            ),
            columns,
        )
        self.assertItemEqual(
            (
                object_fakes.ACCOUNT_ID,
                object_fakes.container_name,
                80,
                'text/plain',
                'checksum',
                'yesterday',
                object_fakes.object_name_1,
                format_columns.DictColumn({'first': 'one'}),
                'container/prefix',
            ),
            data,
        )

    def test_object_show_content_length(self):
        for length in (
            0,
            None,
        ):
            with self.subTest(length=length):
                self.object_store_client.reset_mock()
                self.resource.content_length = length
                parsed_args = self.check_parser(
                    self.cmd,
                    [object_fakes.container_name, object_fakes.object_name_1],
                    [],
                )
                columns, data = self.cmd.take_action(parsed_args)
                result = dict(zip(columns, data))
                if length is None:
                    self.assertNotIn('content-length', result)
                else:
                    self.assertEqual(length, result['content-length'])

    def test_object_show_empty_manifest(self):
        self.resource.manifest = ''
        parsed_args = self.check_parser(
            self.cmd,
            [object_fakes.container_name, object_fakes.object_name_1],
            [],
        )
        columns, data = self.cmd.take_action(parsed_args)
        self.assertEqual('', dict(zip(columns, data))['x-object-manifest'])


class TestObjectSet(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = obj.SetObject(self.app, None)
        self.resource = _obj.Object(
            id=object_fakes.object_name_1,
            container=object_fakes.container_name,
            last_modified_at='yesterday',
        )
        self.resource.metadata = {'existing': 'old', 'content_type': 'custom'}
        self.object_store_sdk_client.get_object_metadata.return_value = (
            self.resource
        )

    def test_object_set(self):
        for properties in (
            {'first': 'one', 'second': 'two'},
            {
                'content_type': 'value',
                'delete_after': 'value',
                'content-type': 'value',
                'container': 'value',
                'obj': 'value',
                'X-Object-Meta-prefixed': 'value',
            },
        ):
            with self.subTest(properties=properties):
                self.object_store_sdk_client.reset_mock()
                self.resource.metadata = {
                    'existing': 'old',
                    'content_type': 'custom',
                }
                args = [
                    object_fakes.container_name,
                    object_fakes.object_name_1,
                ]
                for key, value in properties.items():
                    args.extend(['--property', f'{key}={value}'])
                parsed_args = self.check_parser(
                    self.cmd, args, [('property', properties)]
                )
                self.assertIsNone(self.cmd.take_action(parsed_args))
                self.object_store_sdk_client.get_object_metadata.assert_called_once_with(
                    object_fakes.object_name_1,
                    container=object_fakes.container_name,
                )
                self.assertEqual(
                    {
                        'X-Object-Meta-existing': 'old',
                        'X-Object-Meta-content_type': 'custom',
                    },
                    self.resource.metadata,
                )
                self.object_store_sdk_client.set_object_metadata.assert_called_once_with(
                    self.resource,
                    **{
                        'X-Object-Meta-' + key.lower(): value
                        for key, value in properties.items()
                    },
                )

    def test_object_set_empty_value(self):
        parsed_args = self.check_parser(
            self.cmd,
            [
                object_fakes.container_name,
                object_fakes.object_name_1,
                '--property',
                'EXISTING=',
            ],
            [('property', {'EXISTING': ''})],
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.get_object_metadata.assert_called_once_with(
            object_fakes.object_name_1,
            container=object_fakes.container_name,
        )
        self.assertEqual(
            {'X-Object-Meta-content_type': 'custom'}, self.resource.metadata
        )
        self.object_store_sdk_client.set_object_metadata.assert_called_once_with(
            self.resource,
            **{'X-Object-Meta-existing': ''},
        )

    def test_object_set_non_ascii(self):
        parsed_args = self.check_parser(
            self.cmd,
            [
                object_fakes.container_name,
                object_fakes.object_name_1,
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
        self.object_store_sdk_client.set_object_metadata.assert_called_once_with(
            self.resource,
            **{'X-Object-Meta-first': 'one'},
        )
        self.assertIn(
            'Cannot set property key to non-ascii value', self.log.output
        )
        self.assertIn(
            'Cannot set property café to non-ascii value', self.log.output
        )

    def test_object_set_only_non_ascii(self):
        parsed_args = self.check_parser(
            self.cmd,
            [
                object_fakes.container_name,
                object_fakes.object_name_1,
                '--property',
                'key=café',
            ],
            [],
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.get_object_metadata.assert_not_called()
        self.object_store_sdk_client.set_object_metadata.assert_not_called()

    def test_object_set_no_property(self):
        self.assertRaises(
            utils.ParserException,
            self.check_parser,
            self.cmd,
            [object_fakes.container_name, object_fakes.object_name_1],
            [],
        )


class TestObjectUnset(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = obj.UnsetObject(self.app, None)
        self.resource = _obj.Object(
            id=object_fakes.object_name_1,
            container=object_fakes.container_name,
            last_modified_at='yesterday',
        )
        self.resource.metadata = {'first': 'one', 'content_type': 'custom'}
        self.object_store_sdk_client.get_object_metadata.return_value = (
            self.resource
        )

    def test_object_unset(self):
        parsed_args = self.check_parser(
            self.cmd,
            [
                object_fakes.container_name,
                object_fakes.object_name_1,
                '--property',
                'FIRST',
                '--property',
                'content_type',
                '--property',
                'delete_after',
            ],
            [('property', ['FIRST', 'content_type', 'delete_after'])],
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.get_object_metadata.assert_called_once_with(
            object_fakes.object_name_1, container=object_fakes.container_name
        )
        self.assertEqual(
            {
                'X-Object-Meta-first': 'one',
                'X-Object-Meta-content_type': 'custom',
            },
            self.resource.metadata,
        )
        self.object_store_sdk_client.delete_object_metadata.assert_called_once_with(
            self.resource,
            keys=[
                'X-Object-Meta-first',
                'X-Object-Meta-content_type',
                'X-Object-Meta-delete_after',
            ],
        )

    def test_object_unset_no_metadata(self):
        self.resource.metadata = {}
        parsed_args = self.check_parser(
            self.cmd,
            [
                object_fakes.container_name,
                object_fakes.object_name_1,
                '--property',
                'missing',
            ],
            [],
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_sdk_client.delete_object_metadata.assert_not_called()

    def test_object_unset_no_property(self):
        self.assertRaises(
            utils.ParserException,
            self.check_parser,
            self.cmd,
            [object_fakes.container_name, object_fakes.object_name_1],
            [],
        )


class TestObjectCreate(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = obj.CreateObject(self.app, None)

    def test_multiple_objects_with_name(self):
        parsed_args = self.check_parser(
            self.cmd, ['container', 'first', 'second', '--name', 'renamed'], []
        )
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )
        self.object_store_sdk_client.create_object.assert_not_called()

    def test_create(self):
        for options, names in (
            ([], ['first', 'second']),
            (['--name', 'directory/object name'], ['first']),
        ):
            with self.subTest(options=options):
                client = self.object_store_sdk_client
                client.reset_mock()
                expected = [options[1] if options else name for name in names]
                client.create_object.side_effect = [
                    _obj.Object(
                        name=name, container='container', etag='checksum'
                    )
                    for name in expected
                ]
                parsed_args = self.check_parser(
                    self.cmd, ['container', *names, *options], []
                )
                with mock.patch(
                    'builtins.open', mock.mock_open(read_data=b'content')
                ) as opened:
                    columns, data = self.cmd.take_action(parsed_args)
                self.assertEqual(('object', 'container', 'etag'), columns)
                self.assertEqual(
                    [(name, 'container', 'checksum') for name in expected],
                    list(data),
                )
                self.assertEqual(
                    [mock.call(name, 'rb') for name in names],
                    opened.call_args_list,
                )
                self.assertEqual(
                    [
                        mock.call(
                            'container',
                            name,
                            data=opened(),
                            generate_checksums=False,
                        )
                        for name in expected
                    ],
                    client.create_object.call_args_list,
                )
                self.assertEqual(len(names), opened().__exit__.call_count)

    def test_missing_file(self):
        parsed_args = self.check_parser(self.cmd, ['container', 'missing'], [])
        with mock.patch('builtins.open', side_effect=FileNotFoundError):
            self.assertRaises(
                FileNotFoundError, self.cmd.take_action, parsed_args
            )
        self.object_store_sdk_client.create_object.assert_not_called()


class TestObjectDelete(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = obj.DeleteObject(self.app, None)

    def test_delete_objects(self):
        parsed_args = self.check_parser(
            self.cmd, ['container', 'first', 'directory/object name'], []
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        calls = self.object_store_sdk_client.delete_object.call_args_list
        self.assertEqual(
            ['first', 'directory/object name'],
            [call.args[0].id for call in calls],
        )
        for call in calls:
            self.assertEqual('container', call.args[0].container)
            self.assertFalse(call.args[0].is_static_large_object)
            self.assertEqual({'ignore_missing': False}, call.kwargs)

    def test_delete_missing_object(self):
        self.object_store_sdk_client.delete_object.side_effect = (
            sdk_exceptions.NotFoundException('missing')
        )
        parsed_args = self.check_parser(self.cmd, ['container', 'missing'], [])
        self.assertRaises(
            sdk_exceptions.NotFoundException, self.cmd.take_action, parsed_args
        )


class TestObjectSave(object_fakes.TestObjectV1):
    def setUp(self):
        super().setUp()
        self.cmd = obj.SaveObject(self.app, None)
        self.object_store_sdk_client.stream_object.return_value = iter(
            [b'file ', b'content']
        )

    def test_save_to_stdout(self):
        parsed_args = self.check_parser(
            self.cmd, ['container', 'object', '--file', '-'], []
        )
        output = io.BytesIO()
        self.app.stdout = io.TextIOWrapper(output, encoding='utf-8')
        self.addCleanup(self.app.stdout.close)
        self.object_store_sdk_client.stream_object.return_value = iter(
            [b'file ', b'content\x00\xff']
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.assertEqual(b'file content\x00\xff', output.getvalue())
        self.assertFalse(output.closed)
        self.object_store_sdk_client.stream_object.assert_called_once_with(
            'object', container='container', chunk_size=64 * 1024
        )

    def test_save_to_file(self):
        for explicit_filename in (False, True):
            with self.subTest(explicit_filename=explicit_filename):
                directory = self.useFixture(fixtures.TempDir()).path
                filename = os.path.join(directory, 'nested', 'download')
                self.object_store_sdk_client.reset_mock()
                self.object_store_sdk_client.stream_object.return_value = iter(
                    [b'file ', b'content']
                )
                name = (
                    'directory/object name' if explicit_filename else filename
                )
                args = ['container', name]
                if explicit_filename:
                    args.extend(['--file', filename])
                parsed_args = self.check_parser(self.cmd, args, [])
                self.assertIsNone(self.cmd.take_action(parsed_args))
                with open(filename, 'rb') as stream:
                    self.assertEqual(b'file content', stream.read())
                self.object_store_sdk_client.stream_object.assert_called_once_with(
                    name, container='container', chunk_size=64 * 1024
                )

    def test_save_missing_object_does_not_truncate_file(self):
        directory = self.useFixture(fixtures.TempDir()).path
        filename = os.path.join(directory, 'download')
        with open(filename, 'wb') as stream:
            stream.write(b'existing content')
        self.object_store_sdk_client.stream_object.side_effect = (
            sdk_exceptions.NotFoundException('missing')
        )
        parsed_args = self.check_parser(
            self.cmd, ['container', 'missing', '--file', filename], []
        )
        self.assertRaises(
            sdk_exceptions.NotFoundException, self.cmd.take_action, parsed_args
        )
        with open(filename, 'rb') as stream:
            self.assertEqual(b'existing content', stream.read())
