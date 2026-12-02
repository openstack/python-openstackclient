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

from openstack.object_store import v1 as object_store_v1
from openstack.object_store.v1 import account as _account
from osc_lib.cli import format_columns

from openstackclient.object.v1 import account
from openstackclient.tests.unit.object.v1 import fakes as object_fakes
from openstackclient.tests.unit import utils


class TestAccount(utils.TestCommand):
    def setUp(self):
        super().setUp()
        self.app.client_manager.sdk_connection.object_store = mock.Mock(
            spec=object_store_v1.Proxy
        )
        self.object_store_client = (
            self.app.client_manager.sdk_connection.object_store
        )


class TestAccountSet(TestAccount):
    def setUp(self):
        super().setUp()
        self.cmd = account.SetAccount(self.app, None)

    def test_account_set(self):
        arglist = ['--property', 'first=one', '--property', 'second=two']
        parsed_args = self.check_parser(
            self.cmd,
            arglist,
            [('property', {'first': 'one', 'second': 'two'})],
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_client.set_account_metadata.assert_called_once_with(
            first='one', second='two'
        )

    def test_account_set_non_ascii(self):
        arglist = [
            '--property',
            'first=one',
            '--property',
            'non-ascii-value=café',
            '--property',
            'café=non-ascii-key',
        ]
        parsed_args = self.check_parser(self.cmd, arglist, [])
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_client.set_account_metadata.assert_called_once_with(
            first='one'
        )
        self.assertIn(
            'Cannot set property non-ascii-value to non-ascii value',
            self.log.output,
        )
        self.assertIn(
            'Cannot set property café to non-ascii value', self.log.output
        )

    def test_account_set_only_non_ascii(self):
        parsed_args = self.check_parser(
            self.cmd, ['--property', 'key=café'], []
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_client.set_account_metadata.assert_not_called()

    def test_account_set_no_property(self):
        self.assertRaises(
            utils.ParserException, self.check_parser, self.cmd, [], []
        )


class TestAccountShow(TestAccount):
    def setUp(self):
        super().setUp()
        self.cmd = account.ShowAccount(self.app, None)
        self.object_store_client.get_endpoint.return_value = (
            object_fakes.ENDPOINT
        )

    def test_account_show(self):
        for metadata in (
            {},
            {'first': 'one', 'second': 'two'},
        ):
            with self.subTest(metadata=metadata):
                self.object_store_client.reset_mock()
                resource = _account.Account(
                    account_bytes_used=1024,
                    account_container_count=2,
                    account_object_count=3,
                )
                resource.metadata = metadata
                self.object_store_client.get_account_metadata.return_value = (
                    resource
                )
                parsed_args = self.check_parser(self.cmd, [], [])
                columns, data = self.cmd.take_action(parsed_args)
                self.object_store_client.get_account_metadata.assert_called_once_with()
                self.object_store_client.get_endpoint.assert_called_once_with()
                expected_columns = (
                    'Account',
                    'Bytes',
                    'Containers',
                    'Objects',
                )
                expected_data = (object_fakes.ACCOUNT_ID, 1024, 2, 3)
                if metadata:
                    expected_columns += ('properties',)
                    expected_data += (format_columns.DictColumn(metadata),)
                self.assertEqual(expected_columns, columns)
                self.assertItemEqual(expected_data, data)

    def test_account_show_counters(self):
        for count in (0, None):
            with self.subTest(count=count):
                self.object_store_client.reset_mock()
                resource = _account.Account(
                    account_bytes_used=count,
                    account_container_count=count,
                    account_object_count=count,
                )
                resource.metadata = {}
                self.object_store_client.get_account_metadata.return_value = (
                    resource
                )
                parsed_args = self.check_parser(self.cmd, [], [])
                columns, data = self.cmd.take_action(parsed_args)
                self.assertEqual(
                    ('Account', 'Bytes', 'Containers', 'Objects'), columns
                )
                self.assertEqual(
                    (object_fakes.ACCOUNT_ID, count, count, count), data
                )


class TestAccountUnset(TestAccount):
    def setUp(self):
        super().setUp()
        self.cmd = account.UnsetAccount(self.app, None)

    def test_account_unset(self):
        arglist = ['--property', 'first', '--property', 'second']
        parsed_args = self.check_parser(
            self.cmd, arglist, [('property', ['first', 'second'])]
        )
        self.assertIsNone(self.cmd.take_action(parsed_args))
        self.object_store_client.delete_account_metadata.assert_called_once_with(
            ['first', 'second']
        )

    def test_account_unset_no_property(self):
        self.assertRaises(
            utils.ParserException, self.check_parser, self.cmd, [], []
        )
