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

import time
from typing import Any, cast
import uuid

from openstackclient.tests.functional import base


class ShareTestCase(base.TestCase):
    """Common functional test bits for Share (Manila) commands"""

    def wait_for_status(
        self,
        object_name,
        object_id,
        expected_status='available',
        wait=300,
        interval=5,
    ):
        """Wait until a share resource reaches an expected status"""
        failures = ['error']
        total_sleep = 0
        while total_sleep < wait:
            cmd_output = self.openstack(
                f'{object_name} show {object_id}',
                parse_output=True,
            )
            status = cmd_output.get('status', '').lower()
            if status == expected_status:
                break
            self.assertNotIn(status, failures)
            time.sleep(interval)
            total_sleep += interval
        else:
            self.fail(
                f'{object_name} {object_id} did not reach status '
                f'{expected_status} after {wait} seconds.'
            )

    def create_share_network(
        self,
        name: str | None = None,
        add_cleanup: bool = True,
        neutron_net_id: str | None = None,
        neutron_subnet_id: str | None = None,
    ) -> dict[str, Any]:
        """Create a share network, with cleanup"""
        name = name or uuid.uuid4().hex
        cmd = f'share network create --name {name}'
        if neutron_net_id:
            cmd += f' --neutron-net-id {neutron_net_id}'
        if neutron_subnet_id:
            cmd += f' --neutron-subnet-id {neutron_subnet_id}'
        share_network = self.openstack(cmd, parse_output=True)
        if add_cleanup:
            self.addCleanup(
                self.openstack,
                f'share network delete {share_network["id"]}',
            )
        return cast(dict[str, Any], share_network)

    def create_share_type(
        self,
        name=None,
        dhss=False,
        public=True,
        add_cleanup=True,
    ):
        """Create a share type, with cleanup"""
        name = name or uuid.uuid4().hex
        share_type = self.openstack(
            f'share type create {name} {dhss} --public {public}',
            parse_output=True,
        )
        if add_cleanup:
            self.addCleanup(
                self.openstack,
                f'share type delete {share_type["id"]}',
            )
        return share_type

    def create_share(
        self,
        share_protocol: str = 'NFS',
        size: int = 1,
        name: str | None = None,
        share_type: str | None = None,
        share_network: str | None = None,
        wait: bool = True,
        add_cleanup: bool = True,
    ) -> dict[str, Any]:
        """Create a share, with cleanup"""
        name = name or uuid.uuid4().hex
        cmd = f'share create {share_protocol} {size} --name {name}'
        if share_type:
            cmd += f' --share-type {share_type}'
        if share_network:
            cmd += f' --share-network {share_network}'
        # Do not use the legacy CLI waiter: it logs provisioning errors
        # without failing, and cleanup must be registered before waiting.
        share = self.openstack(cmd, parse_output=True)

        if add_cleanup:
            self.addCleanup(
                self.openstack,
                f'share delete {share["id"]} --wait',
            )
        if wait:
            self.wait_for_status('share', share['id'])
            share = self.openstack(
                f'share show {share["id"]}', parse_output=True
            )
            self.assertEqual('available', share['status'])
        return cast(dict[str, Any], share)

    def create_share_server(self) -> dict[str, Any]:
        """Provision an isolated share and return its active share server."""
        name = uuid.uuid4().hex
        network = self.openstack(f'network create {name}', parse_output=True)
        self.addCleanup(self.openstack, f'network delete {network["id"]}')
        subnet = self.openstack(
            f'subnet create {name} --network {network["id"]} '
            '--subnet-range 192.0.2.0/24',
            parse_output=True,
        )
        self.addCleanup(self.openstack, f'subnet delete {subnet["id"]}')
        share_type = self.create_share_type(dhss=True)
        share_network = self.create_share_network(
            neutron_net_id=network['id'], neutron_subnet_id=subnet['id']
        )
        # Register before share cleanup so LIFO cleanup deletes the share
        # first, then any server retained on this test-owned network.
        self.addCleanup(self._delete_share_servers, share_network['id'])
        share = self.create_share(
            share_type=share_type['id'],
            share_network=share_network['id'],
        )
        server_id = share['share_server_id']
        self.assertTrue(server_id, 'Available share has no share server')
        server = self.openstack(
            f'share server show {server_id}', parse_output=True
        )
        self.assertEqual('active', server['status'])
        return cast(dict[str, Any], server)

    def _delete_share_servers(self, share_network_id: str) -> None:
        servers = self.openstack(
            f'share server list --share-network {share_network_id}',
            parse_output=True,
        )
        for server in servers:
            self.openstack(f'share server delete {server["ID"]} --wait')
