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

import uuid

from tempest.lib import exceptions

from openstackclient.tests.functional import base


RP_PREFIX = 'osc-placement-functional-tests-'

ARGUMENTS_MISSING = 'the following arguments are required'
ARGUMENTS_REQUIRED = 'the following arguments are required: %s'


class BaseTestCase(base.TestCase):
    VERSION = '1.0'
    error: str

    @classmethod
    def openstack(
        cls,
        cmd,
        *,
        cloud=base.ADMIN_CLOUD,
        fail_ok=False,
        parse_output=False,
        may_print_to_stderr=False,
    ):
        if cls.VERSION is not None:
            cmd = f'--os-placement-api-version {cls.VERSION} ' + cmd
        output = super().openstack(
            cmd, cloud=cloud, fail_ok=fail_ok, parse_output=parse_output
        )
        if may_print_to_stderr:
            return output, cls.error
        return output

    @classmethod
    def execute(cls, cmd, *, fail_ok=False):
        output, cls.error = base.execute_with_stderr(cmd, fail_ok=fail_ok)
        return output

    def _cleanup(self, cmd):
        try:
            self.openstack(cmd)
        except exceptions.CommandFailed as exc:
            # Ignore only resources already deleted by the test.
            message = str(exc).lower()
            if (
                'not found' not in message
                and '404' not in message
                and 'no resource provider' not in message
            ):
                raise

    def resource_provider_create(self, name='', parent_provider_uuid=None):
        if not name:
            name = RP_PREFIX + uuid.uuid4().hex

        to_exec = 'resource provider create ' + name
        if parent_provider_uuid is not None:
            to_exec += ' --parent-provider ' + parent_provider_uuid
        provider_uuid = str(uuid.uuid4())
        to_exec += ' --uuid ' + provider_uuid
        # Register before the request: even an HTTP failure can happen after
        # the server has committed the new resource.
        self.addCleanup(
            self._cleanup, 'resource provider delete ' + provider_uuid
        )
        return self.openstack(to_exec, parse_output=True)

    def resource_provider_set(self, uuid, name, parent_provider_uuid=None):
        to_exec = 'resource provider set ' + uuid + ' --name ' + name
        if parent_provider_uuid is not None:
            to_exec += ' --parent-provider ' + parent_provider_uuid
        return self.openstack(to_exec, parse_output=True)

    def resource_provider_show(self, uuid, allocations=False):
        cmd = 'resource provider show ' + uuid
        if allocations:
            cmd = cmd + ' --allocations'

        return self.openstack(cmd, parse_output=True)

    def resource_provider_list(
        self,
        uuid=None,
        name=None,
        resources=None,
        in_tree=None,
        required=None,
        forbidden=None,
        member_of=None,
    ):
        to_exec = 'resource provider list'
        if uuid:
            to_exec += ' --uuid ' + uuid
        if name:
            to_exec += ' --name ' + name
        if resources:
            to_exec += ' ' + ' '.join(f'--resource {r}' for r in resources)
        if in_tree:
            to_exec += ' --in-tree ' + in_tree
        if required:
            to_exec += ' ' + ' '.join(f'--required {t}' for t in required)
        if forbidden:
            to_exec += ' ' + ' '.join(f'--forbidden {f}' for f in forbidden)
        if member_of:
            to_exec += ' ' + ' '.join([f'--member-of {m}' for m in member_of])

        return self.openstack(to_exec, parse_output=True)

    def resource_provider_delete(self, uuid):
        return self.openstack('resource provider delete ' + uuid)

    def resource_allocation_show(self, consumer_uuid, columns=()):
        cmd = 'resource provider allocation show ' + consumer_uuid
        cmd += ' '.join(f' --column {c}' for c in columns)
        return self.openstack(cmd, parse_output=True)

    def resource_allocation_set(
        self,
        consumer_uuid,
        allocations,
        project_id=None,
        user_id=None,
        consumer_type=None,
        parse_output=True,
        may_print_to_stderr=False,
    ):
        cmd = 'resource provider allocation set {allocs} {uuid}'.format(
            uuid=consumer_uuid,
            allocs=' '.join(f'--allocation {a}' for a in allocations),
        )
        if project_id:
            cmd += f' --project-id {project_id}'
        if user_id:
            cmd += f' --user-id {user_id}'
        if consumer_type:
            cmd += f' --consumer-type {consumer_type}'
        self.addCleanup(
            self._cleanup,
            'resource provider allocation delete ' + consumer_uuid,
        )
        return self.openstack(
            cmd,
            parse_output=parse_output,
            may_print_to_stderr=may_print_to_stderr,
        )

    def resource_allocation_unset(
        self,
        consumer_uuid,
        provider=None,
        resource_class=None,
        parse_output=True,
        columns=(),
    ):
        cmd = f'resource provider allocation unset {consumer_uuid}'
        if resource_class:
            cmd += ' ' + ' '.join(
                f'--resource-class {rc}' for rc in resource_class
            )
        if provider:
            # --provider can be specified multiple times so if we only get
            # a single string value convert to a list.
            if isinstance(provider, str):
                provider = [provider]
            cmd += ' ' + ' '.join(
                f'--provider {rp_uuid}' for rp_uuid in provider
            )

        cmd += ' '.join(f' --column {c}' for c in columns)

        result = self.openstack(cmd, parse_output=parse_output)

        def cleanup(uuid):
            try:
                self.openstack('resource provider allocation delete ' + uuid)
            except exceptions.CommandFailed as exc:
                # may have already been deleted by a test case
                message = str(exc).lower()
                if (
                    'not found' not in message
                    and '404' not in message
                    and 'no resource provider' not in message
                ):
                    raise

        self.addCleanup(cleanup, consumer_uuid)

        return result

    def resource_allocation_delete(self, consumer_uuid):
        cmd = 'resource provider allocation delete ' + consumer_uuid
        return self.openstack(cmd)

    def resource_inventory_show(
        self,
        uuid,
        resource_class,
        *,
        include_used=False,
    ):
        resource = self.openstack(
            f'resource provider inventory show {uuid} {resource_class}',
            parse_output=True,
        )
        if not include_used:
            del resource['used']

        return resource

    def resource_inventory_list(self, uuid, *, include_used=False):
        resources = self.openstack(
            f'resource provider inventory list {uuid}',
            parse_output=True,
        )
        if not include_used:
            for resource in resources:
                del resource['used']

        return resources

    def resource_inventory_delete(self, uuid, resource_class=None):
        cmd = f'resource provider inventory delete {uuid}'
        if resource_class:
            cmd += ' --resource-class ' + resource_class
        self.openstack(cmd)

    def resource_inventory_set(self, uuid, *resources, **kwargs):
        opts = []
        if kwargs.get('aggregate'):
            opts.append('--aggregate')
        if kwargs.get('amend'):
            opts.append('--amend')
        if kwargs.get('dry_run'):
            opts.append('--dry-run')
        fmt = 'resource provider inventory set {uuid} {resources} {opts}'
        cmd = fmt.format(
            uuid=uuid,
            resources=' '.join([f'--resource {r}' for r in resources]),
            opts=' '.join(opts),
        )
        return self.openstack(cmd, parse_output=True)

    def resource_inventory_class_set(self, uuid, resource_class, **kwargs):
        opts = [f'--{k}={v}' for k, v in kwargs.items()]
        cmd = (
            'resource provider inventory class set {uuid} {rc} {opts}'.format(
                uuid=uuid, rc=resource_class, opts=' '.join(opts)
            )
        )
        return self.openstack(cmd, parse_output=True)

    def resource_provider_aggregate_list(self, uuid):
        return self.openstack(
            'resource provider aggregate list ' + uuid, parse_output=True
        )

    def resource_provider_aggregate_set(self, uuid, *aggregates, **kwargs):
        generation = kwargs.get('generation')
        cmd = f'resource provider aggregate set {uuid} '
        cmd += ' '.join(f'--aggregate {aggregate}' for aggregate in aggregates)
        if generation is not None:
            cmd += f' --generation {generation}'
        return self.openstack(cmd, parse_output=True)

    def resource_class_list(self):
        return self.openstack('resource class list', parse_output=True)

    def resource_class_show(self, name):
        return self.openstack('resource class show ' + name, parse_output=True)

    def resource_class_create(self, name):
        if name.startswith('CUSTOM_OSC_'):
            self.addCleanup(self._cleanup, 'resource class delete ' + name)
        return self.openstack('resource class create ' + name)

    def resource_class_set(self, name):
        self.addCleanup(self._cleanup, 'resource class delete ' + name)
        return self.openstack('resource class set ' + name)

    def resource_class_delete(self, name):
        return self.openstack('resource class delete ' + name)
