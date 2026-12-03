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

from openstackclient.object import common
from openstackclient.tests.unit import utils


class TestGetAccountId(utils.TestCase):
    def test_get_account_id(self):
        for endpoint, expected in (
            ('https://swift.example.com/v1/AUTH_project', 'AUTH_project'),
            (
                'https://swift.example.com/v1/AUTH_project?query=value#fragment',
                'AUTH_project',
            ),
            ('https://swift.example.com/v1/AUTH_project/', ''),
            ('https://swift.example.com', ''),
            ('', ''),
            (None, ''),
        ):
            with self.subTest(endpoint=endpoint):
                client = mock.Mock(spec=object_store_v1.Proxy)
                client.get_endpoint.return_value = endpoint
                self.assertEqual(expected, common.get_account_id(client))
                client.get_endpoint.assert_called_once_with()
