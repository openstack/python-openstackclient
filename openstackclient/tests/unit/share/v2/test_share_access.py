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

from osc_lib import exceptions
from osc_lib import utils as oscutils

from openstackclient.share.v2 import share_access
from openstackclient.tests.unit.share.v2 import fakes as share_fakes

ACCESS_RULE_ATTRIBUTES = [
    'id',
    'share_id',
    'access_level',
    'access_to',
    'access_type',
    'state',
    'access_key',
    'created_at',
    'updated_at',
    'properties',
]


class TestShareAccess(share_fakes.TestShare):
    def setUp(self):
        super().setUp()
        self.shares_mock = self.share_client.shares
        self.shares_mock.reset_mock()
        self.access_rules_mock = self.share_client.share_access_rules
        self.access_rules_mock.reset_mock()
        self.set_share_api_version('2.88')


class TestCreateShareAccessRule(TestShareAccess):
    def setUp(self):
        super().setUp()

        self.share = share_fakes.FakeShare.create_one_share(
            attrs={"is_public": False}, methods={'allow': None}
        )
        self.shares_mock.get.return_value = self.share

        self.access_rule = (
            share_fakes.FakeShareAccessRule.create_one_access_rule(
                attrs={"share_id": self.share.id}
            )
        )
        self.share.allow.return_value = self.access_rule._info
        self.access_rules_mock.get.return_value = self.access_rule

        self.cmd = share_access.CreateShareAccessRule(self.app, None)

    def test_create_basic(self):
        arglist = [self.share.id, 'user', 'demo']
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'user'),
            ('access_to', 'demo'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        self.shares_mock.get.assert_called_with(self.share.id)
        self.share.allow.assert_called_with(
            access_type='user',
            access='demo',
            access_level=None,
            metadata={},
        )
        self.assertEqual(ACCESS_RULE_ATTRIBUTES, columns)

    def test_create_with_access_level(self):
        arglist = [self.share.id, 'user', 'demo', '--access-level', 'ro']
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'user'),
            ('access_to', 'demo'),
            ('access_level', 'ro'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.share.allow.assert_called_with(
            access_type='user',
            access='demo',
            access_level='ro',
            metadata={},
        )

    def test_create_with_properties(self):
        arglist = [
            self.share.id,
            'user',
            'demo',
            '--properties',
            'key=value',
        ]
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'user'),
            ('access_to', 'demo'),
            ('properties', ['key=value']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.share.allow.assert_called_with(
            access_type='user',
            access='demo',
            access_level=None,
            metadata={'key': 'value'},
        )

    def test_create_properties_pre_v245(self):
        self.set_share_api_version('2.44')
        arglist = [
            self.share.id,
            'user',
            'demo',
            '--properties',
            'key=value',
        ]
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'user'),
            ('access_to', 'demo'),
            ('properties', ['key=value']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_create_with_lock_kwargs(self):
        arglist = [
            self.share.id,
            'user',
            'demo',
            '--lock-visibility',
            '--lock-deletion',
            '--lock-reason',
            'testing',
        ]
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'user'),
            ('access_to', 'demo'),
            ('lock_visibility', True),
            ('lock_deletion', True),
            ('lock_reason', 'testing'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.share.allow.assert_called_with(
            access_type='user',
            access='demo',
            access_level=None,
            metadata={},
            lock_visibility=True,
            lock_deletion=True,
            lock_reason='testing',
        )

    def test_create_lock_kwargs_pre_v282(self):
        self.set_share_api_version('2.81')
        arglist = [self.share.id, 'user', 'demo', '--lock-visibility']
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'user'),
            ('access_to', 'demo'),
            ('lock_visibility', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_create_lock_reason_without_lock(self):
        arglist = [
            self.share.id,
            'user',
            'demo',
            '--lock-reason',
            'testing',
        ]
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'user'),
            ('access_to', 'demo'),
            ('lock_reason', 'testing'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_create_allow_exception(self):
        self.share.allow.side_effect = Exception('boom')
        arglist = [self.share.id, 'user', 'demo']
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'user'),
            ('access_to', 'demo'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_create_with_wait_pre_v245(self):
        for version in ('2.0', '2.44'):
            with self.subTest(version=version):
                self.set_share_api_version(version)
                parsed_args = self.check_parser(
                    self.cmd, [self.share.id, 'user', 'demo', '--wait'], []
                )
                self.assertRaisesRegex(
                    exceptions.CommandError,
                    '2.45 and higher',
                    self.cmd.take_action,
                    parsed_args,
                )
                self.share.allow.assert_not_called()
                self.access_rules_mock.get.assert_not_called()

    def test_create_pre_v245_without_wait(self):
        self.set_share_api_version('2.0')
        parsed_args = self.check_parser(
            self.cmd, [self.share.id, 'user', 'demo'], []
        )
        self.cmd.take_action(parsed_args)

        self.share.allow.assert_called_once_with(
            access_type='user',
            access='demo',
            access_level=None,
            metadata={},
        )
        self.access_rules_mock.get.assert_not_called()

    def test_create_with_wait_active(self):
        self.set_share_api_version('2.45')
        self.access_rule.state = 'active'
        parsed_args = self.check_parser(
            self.cmd, [self.share.id, 'user', 'demo', '--wait'], []
        )

        with mock.patch.object(oscutils.time, 'sleep') as sleep:
            columns, _data = self.cmd.take_action(parsed_args)

        self.assertEqual(ACCESS_RULE_ATTRIBUTES, columns)
        sleep.assert_not_called()

    def test_create_with_wait(self):
        arglist = [self.share.id, 'user', 'demo', '--wait']
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'user'),
            ('access_to', 'demo'),
            ('wait', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        with mock.patch.object(oscutils, 'wait_for_status', return_value=True):
            columns, _data = self.cmd.take_action(parsed_args)

        self.assertEqual(ACCESS_RULE_ATTRIBUTES, columns)

    def test_create_with_wait_error(self):
        arglist = [self.share.id, 'user', 'demo', '--wait']
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'user'),
            ('access_to', 'demo'),
            ('wait', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        self.access_rule.state = 'error'
        with mock.patch.object(oscutils.time, 'sleep') as sleep:
            self.assertRaisesRegex(
                exceptions.CommandError,
                'is in error state',
                self.cmd.take_action,
                parsed_args,
            )

        sleep.assert_not_called()
        self.access_rules_mock.get.assert_called_once_with(self.access_rule.id)


class TestDeleteShareAccessRule(TestShareAccess):
    def setUp(self):
        super().setUp()

        self.share = share_fakes.FakeShare.create_one_share(
            methods={'deny': None}
        )
        self.shares_mock.get.return_value = self.share
        self.access_rule = (
            share_fakes.FakeShareAccessRule.create_one_access_rule(
                attrs={"share_id": self.share.id}
            )
        )

        self.cmd = share_access.DeleteShareAccessRule(self.app, None)

    def test_delete_basic(self):
        arglist = [self.share.id, self.access_rule.id]
        verifylist = [
            ('share', self.share.id),
            ('id', self.access_rule.id),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.shares_mock.get.assert_called_with(self.share.id)
        self.share.deny.assert_called_with(self.access_rule.id)
        self.assertIsNone(result)

    def test_delete_with_unrestrict(self):
        arglist = [self.share.id, self.access_rule.id, '--unrestrict']
        verifylist = [
            ('share', self.share.id),
            ('id', self.access_rule.id),
            ('unrestrict', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.share.deny.assert_called_with(
            self.access_rule.id, unrestrict=True
        )

    def test_delete_unrestrict_pre_v282(self):
        self.set_share_api_version('2.81')
        arglist = [self.share.id, self.access_rule.id, '--unrestrict']
        verifylist = [
            ('share', self.share.id),
            ('id', self.access_rule.id),
            ('unrestrict', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_delete_with_wait(self):
        arglist = [self.share.id, self.access_rule.id, '--wait']
        verifylist = [
            ('share', self.share.id),
            ('id', self.access_rule.id),
            ('wait', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        with mock.patch.object(oscutils, 'wait_for_delete', return_value=True):
            result = self.cmd.take_action(parsed_args)

        self.assertIsNone(result)

    def test_delete_with_wait_error(self):
        arglist = [self.share.id, self.access_rule.id, '--wait']
        verifylist = [
            ('share', self.share.id),
            ('id', self.access_rule.id),
            ('wait', True),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        with mock.patch.object(
            oscutils, 'wait_for_delete', return_value=False
        ):
            self.assertRaises(
                exceptions.CommandError, self.cmd.take_action, parsed_args
            )

    def test_delete_with_wait_error_state(self):
        self.access_rule.state = 'error'
        self.access_rules_mock.get.return_value = self.access_rule
        parsed_args = self.check_parser(
            self.cmd, [self.share.id, self.access_rule.id, '--wait'], []
        )

        with mock.patch.object(oscutils.time, 'sleep') as sleep:
            self.assertRaisesRegex(
                exceptions.CommandError,
                'access rule entered an error state',
                self.cmd.take_action,
                parsed_args,
            )

        sleep.assert_not_called()
        self.access_rules_mock.get.assert_called_once_with(self.access_rule.id)

    def test_delete_with_wait_pre_v245(self):
        for version in ('2.0', '2.44'):
            with self.subTest(version=version):
                self.set_share_api_version(version)
                parsed_args = self.check_parser(
                    self.cmd,
                    [self.share.id, self.access_rule.id, '--wait'],
                    [],
                )
                self.assertRaisesRegex(
                    exceptions.CommandError,
                    '2.45 and higher',
                    self.cmd.take_action,
                    parsed_args,
                )
                self.share.deny.assert_not_called()
                self.access_rules_mock.get.assert_not_called()

    def test_delete_pre_v245_without_wait(self):
        self.set_share_api_version('2.0')
        parsed_args = self.check_parser(
            self.cmd, [self.share.id, self.access_rule.id], []
        )
        self.cmd.take_action(parsed_args)

        self.share.deny.assert_called_once_with(self.access_rule.id)
        self.access_rules_mock.get.assert_not_called()

    def test_delete_deny_exception(self):
        self.share.deny.side_effect = Exception('boom')
        arglist = [self.share.id, self.access_rule.id]
        verifylist = [
            ('share', self.share.id),
            ('id', self.access_rule.id),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )


class TestListShareAccessRule(TestShareAccess):
    columns = [
        'ID',
        'Access Type',
        'Access To',
        'Access Level',
        'State',
        'Access Key',
        'Created At',
        'Updated At',
    ]

    def setUp(self):
        super().setUp()

        self.share = share_fakes.FakeShare.create_one_share(
            methods={'access_list': None}
        )
        self.shares_mock.get.return_value = self.share

        self.access_rule_1 = (
            share_fakes.FakeShareAccessRule.create_one_access_rule(
                attrs={"share_id": self.share.id}
            )
        )
        self.access_rule_2 = (
            share_fakes.FakeShareAccessRule.create_one_access_rule(
                attrs={"share_id": self.share.id, "access_to": "admin"}
            )
        )
        self.access_rules = [self.access_rule_1, self.access_rule_2]
        self.access_rules_mock.access_list.return_value = self.access_rules

        self.cmd = share_access.ListShareAccessRule(self.app, None)

    def test_list_basic(self):
        arglist = [self.share.id]
        verifylist = [('share', self.share.id)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.shares_mock.get.assert_called_with(self.share.id)
        self.access_rules_mock.access_list.assert_called_with(self.share, {})
        self.assertEqual(self.columns, columns)
        self.assertEqual(2, len(list(data)))

    def test_list_with_properties(self):
        arglist = [self.share.id, '--properties', 'key=value']
        verifylist = [
            ('share', self.share.id),
            ('properties', ['key=value']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.access_rules_mock.access_list.assert_called_with(
            self.share, {'metadata': {'key': 'value'}}
        )

    def test_list_properties_pre_v245(self):
        self.set_share_api_version('2.44')
        arglist = [self.share.id, '--properties', 'key=value']
        verifylist = [
            ('share', self.share.id),
            ('properties', ['key=value']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_list_with_extended_filters(self):
        arglist = [
            self.share.id,
            '--access-type',
            'ip',
            '--access-to',
            '10.0.0.0/0',
        ]
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'ip'),
            ('access_to', '10.0.0.0/0'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.access_rules_mock.access_list.assert_called_with(
            self.share, {'access_type': 'ip', 'access_to': '10.0.0.0/0'}
        )

    def test_list_with_properties_and_extended_filters(self):
        parsed_args = self.check_parser(
            self.cmd,
            [
                self.share.id,
                '--properties',
                'key=value',
                '--access-type',
                'ip',
                '--access-to',
                '10.0.0.0/0',
            ],
            [],
        )
        self.cmd.take_action(parsed_args)

        self.access_rules_mock.access_list.assert_called_once_with(
            self.share,
            {
                'metadata': {'key': 'value'},
                'access_type': 'ip',
                'access_to': '10.0.0.0/0',
            },
        )

    def test_list_extended_filters_pre_v282(self):
        self.set_share_api_version('2.81')
        arglist = [self.share.id, '--access-type', 'ip']
        verifylist = [
            ('share', self.share.id),
            ('access_type', 'ip'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_list_pre_v245_uses_share_access_list(self):
        self.set_share_api_version('2.44')
        self.share.access_list.return_value = self.access_rules
        arglist = [self.share.id]
        verifylist = [('share', self.share.id)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.share.access_list.assert_called_once_with()
        self.access_rules_mock.access_list.assert_not_called()

    def test_list_columns_pre_v221_v233(self):
        self.set_share_api_version('2.20')
        self.share.access_list.return_value = self.access_rules
        arglist = [self.share.id]
        verifylist = [('share', self.share.id)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        expected_columns = [
            'ID',
            'Access Type',
            'Access To',
            'Access Level',
            'State',
        ]
        self.assertEqual(expected_columns, columns)


class TestShowShareAccessRule(TestShareAccess):
    def setUp(self):
        super().setUp()

        self.access_rule = (
            share_fakes.FakeShareAccessRule.create_one_access_rule(attrs={})
        )
        self.access_rules_mock.get.return_value = self.access_rule

        self.cmd = share_access.ShowShareAccessRule(self.app, None)

    def test_show_basic(self):
        arglist = [self.access_rule.id]
        verifylist = [('access_id', self.access_rule.id)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, _data = self.cmd.take_action(parsed_args)

        self.access_rules_mock.get.assert_called_with(self.access_rule.id)
        self.assertEqual(ACCESS_RULE_ATTRIBUTES, columns)

    def test_show_pre_v245(self):
        self.set_share_api_version('2.44')
        arglist = [self.access_rule.id]
        verifylist = [('access_id', self.access_rule.id)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )


class TestSetShareAccessRule(TestShareAccess):
    def setUp(self):
        super().setUp()

        self.access_rule = (
            share_fakes.FakeShareAccessRule.create_one_access_rule(attrs={})
        )
        self.access_rules_mock.get.return_value = self.access_rule

        self.cmd = share_access.SetShareAccessRule(self.app, None)

    def test_set_property(self):
        arglist = [self.access_rule.id, '--property', 'key1=value1']
        verifylist = [
            ('access_id', self.access_rule.id),
            ('property', {'key1': 'value1'}),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.access_rules_mock.set_metadata.assert_called_with(
            self.access_rule, {'key1': 'value1'}
        )
        self.assertIsNone(result)

    def test_set_property_pre_v245(self):
        self.set_share_api_version('2.44')
        arglist = [self.access_rule.id, '--property', 'key1=value1']
        verifylist = [
            ('access_id', self.access_rule.id),
            ('property', {'key1': 'value1'}),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_set_access_level(self):
        arglist = [self.access_rule.id, '--access-level', 'ro']
        verifylist = [
            ('access_id', self.access_rule.id),
            ('access_level', 'ro'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.access_rules_mock.set_access_level.assert_called_with(
            self.access_rule, 'ro'
        )
        self.assertIsNone(result)

    def test_set_access_level_pre_v288(self):
        self.set_share_api_version('2.87')
        arglist = [self.access_rule.id, '--access-level', 'ro']
        verifylist = [
            ('access_id', self.access_rule.id),
            ('access_level', 'ro'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_set_metadata_exception(self):
        self.access_rules_mock.set_metadata.side_effect = Exception('boom')
        arglist = [self.access_rule.id, '--property', 'key1=value1']
        verifylist = [
            ('access_id', self.access_rule.id),
            ('property', {'key1': 'value1'}),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_set_access_level_exception(self):
        self.access_rules_mock.set_access_level.side_effect = Exception('boom')
        arglist = [self.access_rule.id, '--access-level', 'ro']
        verifylist = [
            ('access_id', self.access_rule.id),
            ('access_level', 'ro'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )


class TestUnsetShareAccessRule(TestShareAccess):
    def setUp(self):
        super().setUp()

        self.access_rule = (
            share_fakes.FakeShareAccessRule.create_one_access_rule(attrs={})
        )
        self.access_rules_mock.get.return_value = self.access_rule

        self.cmd = share_access.UnsetShareAccessRule(self.app, None)

    def test_unset_property(self):
        arglist = [self.access_rule.id, '--property', 'key1']
        verifylist = [
            ('access_id', self.access_rule.id),
            ('property', ['key1']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.access_rules_mock.unset_metadata.assert_called_with(
            self.access_rule, ['key1']
        )
        self.assertIsNone(result)

    def test_unset_no_property_raises(self):
        arglist = [self.access_rule.id]
        verifylist = [('access_id', self.access_rule.id)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_unset_pre_v245(self):
        self.set_share_api_version('2.44')
        arglist = [self.access_rule.id, '--property', 'key1']
        verifylist = [
            ('access_id', self.access_rule.id),
            ('property', ['key1']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_unset_metadata_exception(self):
        self.access_rules_mock.unset_metadata.side_effect = Exception('boom')
        arglist = [self.access_rule.id, '--property', 'key1']
        verifylist = [
            ('access_id', self.access_rule.id),
            ('property', ['key1']),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )
