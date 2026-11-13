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

import copy

from openstack.object_store.v1 import obj as _obj
from osc_lib.cli import format_columns

from openstackclient.object.v1 import object as obj
from openstackclient.tests.unit.object.v1 import fakes as object_fakes


class TestObjectList(object_fakes.TestObjectV1):
    columns = ('Name',)
    datalist = ((object_fakes.object_name_2,),)

    def setUp(self):
        super().setUp()

        # Get the command object to test
        self.cmd = obj.ListObject(self.app, None)

    def test_object_list_objects_no_options(self):
        self.object_store_client.object_list.return_value = [
            copy.deepcopy(object_fakes.OBJECT),
            copy.deepcopy(object_fakes.OBJECT_2),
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

        self.object_store_client.object_list.assert_called_with(
            container=object_fakes.container_name,
        )

        self.assertEqual(self.columns, columns)
        datalist = (
            (object_fakes.object_name_1,),
            (object_fakes.object_name_2,),
        )
        self.assertEqual(datalist, tuple(data))

    def test_object_list_objects_prefix(self):
        self.object_store_client.object_list.return_value = [
            copy.deepcopy(object_fakes.OBJECT_2),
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

        self.object_store_client.object_list.assert_called_with(
            container=object_fakes.container_name_2,
            prefix='floppy',
        )

        self.assertEqual(self.columns, columns)
        self.assertEqual(self.datalist, tuple(data))

    def test_object_list_objects_delimiter(self):
        self.object_store_client.object_list.return_value = [
            copy.deepcopy(object_fakes.OBJECT_2),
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

        self.object_store_client.object_list.assert_called_with(
            container=object_fakes.container_name_2,
            delimiter='=',
        )

        self.assertEqual(self.columns, columns)
        self.assertEqual(self.datalist, tuple(data))

    def test_object_list_objects_marker(self):
        self.object_store_client.object_list.return_value = [
            copy.deepcopy(object_fakes.OBJECT_2),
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

        self.object_store_client.object_list.assert_called_with(
            container=object_fakes.container_name_2,
            marker=object_fakes.object_name_2,
        )

        self.assertEqual(self.columns, columns)
        self.assertEqual(self.datalist, tuple(data))

    def test_object_list_objects_end_marker(self):
        self.object_store_client.object_list.return_value = [
            copy.deepcopy(object_fakes.OBJECT_2),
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

        self.object_store_client.object_list.assert_called_with(
            container=object_fakes.container_name_2,
            end_marker=object_fakes.object_name_2,
        )

        self.assertEqual(self.columns, columns)
        self.assertEqual(self.datalist, tuple(data))

    def test_object_list_objects_limit(self):
        self.object_store_client.object_list.return_value = [
            copy.deepcopy(object_fakes.OBJECT_2),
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

        self.object_store_client.object_list.assert_called_with(
            container=object_fakes.container_name_2,
            limit=2,
        )

        self.assertEqual(self.columns, columns)
        self.assertEqual(self.datalist, tuple(data))

    def test_object_list_objects_long(self):
        self.object_store_client.object_list.return_value = [
            copy.deepcopy(object_fakes.OBJECT),
            copy.deepcopy(object_fakes.OBJECT_2),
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

        self.object_store_client.object_list.assert_called_with(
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
        self.object_store_client.object_list.return_value = [
            copy.deepcopy(object_fakes.OBJECT),
            copy.deepcopy(object_fakes.OBJECT_2),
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

        self.object_store_client.object_list.assert_called_with(
            container=object_fakes.container_name,
            full_listing=True,
        )

        self.assertEqual(self.columns, columns)
        datalist = (
            (object_fakes.object_name_1,),
            (object_fakes.object_name_2,),
        )
        self.assertEqual(datalist, tuple(data))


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
