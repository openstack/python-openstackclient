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
from osc_lib import exceptions

from openstackclient.share import utils as share_utils
from openstackclient.tests.unit import utils


class TestExtractExtraSpecs(utils.TestCase):
    def test_boolean_specs(self):
        for key in (
            'snapshot_support',
            'create_share_from_snapshot_support',
            'revert_to_snapshot_support',
            'mount_snapshot_support',
        ):
            for value in (
                'true',
                'TRUE',
                '1',
                'yes',
                'on',
                't',
                'y',
                'false',
                'FALSE',
                '0',
                'no',
                'off',
                'f',
                'n',
            ):
                with self.subTest(key=key, value=value):
                    self.assertEqual(
                        {key: value.capitalize()},
                        share_utils.extract_extra_specs(
                            {}, [f'{key}={value}']
                        ),
                    )

    def test_invalid_boolean_specs(self):
        for value in ('invalid', '', '2'):
            with self.subTest(value=value):
                self.assertRaisesRegex(
                    exceptions.CommandError,
                    'invalid value',
                    share_utils.extract_extra_specs,
                    {},
                    [f'snapshot_support={value}'],
                )

    def test_group_boolean_specs(self):
        for value in ('true', 'false', '0', 'no'):
            with self.subTest(value=value):
                self.assertEqual(
                    {'consistent_snapshot_support': value.capitalize()},
                    share_utils.extract_group_specs(
                        {}, [f'consistent_snapshot_support={value}']
                    ),
                )

    def test_non_boolean_specs(self):
        self.assertEqual(
            {'existing': 'value', 'custom': 'a=b'},
            share_utils.extract_extra_specs(
                {'existing': 'value'}, ['custom=a=b']
            ),
        )

    def test_duplicate_spec(self):
        self.assertRaisesRegex(
            exceptions.CommandError,
            'specified twice',
            share_utils.extract_extra_specs,
            {'key': 'one'},
            ['key=two'],
        )

    def test_malformed_spec(self):
        self.assertRaisesRegex(
            exceptions.CommandError,
            'key=value pairs',
            share_utils.extract_extra_specs,
            {},
            ['malformed'],
        )
