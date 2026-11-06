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

import argparse
from collections.abc import Iterable, Sequence
import itertools
from typing import Any, cast

from openstack.placement.v1 import resource_provider_inventory as _inventory
from openstack import utils as sdk_utils
from osc_lib import exceptions

from openstackclient import command
from openstackclient.i18n import _

FIELDS = {
    # optional fields
    'allocation_ratio': (
        'It is used in determining whether consumption '
        'of the resource of the provider can exceed '
        'physical constraints. For example, for a vCPU resource '
        'with: allocation_ratio = 16.0, total = 8. '
        'Overall capacity is equal to 128 vCPUs.'
    ),
    'min_unit': (
        'A minimum amount any single allocation against an inventory can have.'
    ),
    'max_unit': (
        'A maximum amount any single allocation against an inventory can have.'
    ),
    'reserved': (
        'The amount of the resource a provider has reserved for its own use.'
    ),
    'step_size': (
        'A representation of the divisible amount of the resource '
        'that may be requested. For example, step_size = 5 means '
        'that only values divisible by 5 (5, 10, 15, etc.) '
        'can be requested.'
    ),
    # required fields
    'total': (
        'The actual amount of the resource that the provider can accommodate.'
    ),
}
RC_HELP = (
    '<resource_class> is an entity that indicates standard or '
    'deployer-specific resources that can be provided by a resource '
    'provider. For example, VCPU, MEMORY_MB, DISK_GB.'
)


def parse_resource_argument(resource: str) -> tuple[str, str, int | float]:
    parts = resource.split('=')
    if len(parts) != 2:
        raise ValueError('Resource argument must have "name=value" format')

    name, value = parts
    parts = name.split(':')
    if len(parts) == 2:
        name, field = parts
    elif len(parts) == 1:
        name = parts[0]
        field = 'total'
    else:
        raise ValueError('Resource argument can contain only one colon')

    if not all([name, field, value]):
        raise ValueError('Name, field and value must be not empty')

    if field not in FIELDS:
        raise ValueError(f'Unknown inventory field {field}')

    if field == 'allocation_ratio':
        return name, field, float(value)
    else:
        return name, field, int(value)


class SetInventory(command.Lister):
    """Replaces the set of inventory records for the resource provider.

    Note that by default this is a full replacement of the existing inventory.
    If you want to retain the existing inventory and add a new resource class
    inventory, you must specify all resource class inventory, old and new, or
    specify the ``--amend`` option.

    If a specific inventory field is not specified for a given resource class,
    it is assumed to be the total, i.e. ``--resource VCPU=16`` is equivalent to
    ``--resource VCPU:total=16``.

    Example::

        openstack resource provider inventory set <uuid> \
            --resource VCPU=16 \
            --resource MEMORY_MB=2048 \
            --resource MEMORY_MB:step_size=128
    """

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'uuid',
            metavar='<uuid>',
            help='UUID of the resource provider or UUID of the aggregate, '
            'if --aggregate is specified',
        )
        fields_help = '\n'.join(f'{f} - {FIELDS[f].lower()}' for f in FIELDS)
        parser.add_argument(
            '--resource',
            metavar='<resource_class>:<inventory_field>=<value>',
            help='String describing resource.\n' + RC_HELP + '\n'
            '<inventory_field> (optional) can be:\n' + fields_help,
            default=[],
            action='append',
        )
        parser.add_argument(
            '--aggregate',
            action='store_true',
            help='If this option is specified, the inventories for all '
            'resource providers that are members of the aggregate will '
            'be set. This option requires at least '
            '``--os-placement-api-version 1.3``',
        )
        parser.add_argument(
            '--amend',
            action='store_true',
            help='If this option is specified, the inventories will be '
            'amended instead of being fully replaced',
        )
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='If this option is specified, the inventories that would be '
            'set will be returned without actually setting any '
            'inventories',
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[tuple[str, ...], Iterable[tuple[Any, ...]]]:
        placement_client = self.app.client_manager.sdk_connection.placement

        if parsed_args.aggregate:
            if not sdk_utils.supports_microversion(placement_client, '1.3'):
                msg = _(
                    '--os-placement-api-version 1.3 or greater is required '
                    "to support the 'inventory set --aggregate' option"
                )
                raise exceptions.CommandError(msg)
            rps = list(
                placement_client.resource_providers(member_of=parsed_args.uuid)
            )
            if not rps:
                raise exceptions.CommandError(
                    f'No resource providers found in aggregate with '
                    f'uuid {parsed_args.uuid}.'
                )
        else:
            rps = [placement_client.get_resource_provider(parsed_args.uuid)]

        resources_list: list[
            tuple[
                str,
                list[_inventory.ResourceProviderInventory]
                | dict[str, dict[str, Any]],
            ]
        ] = []
        ret = 0
        for rp in rps:
            inventories: dict[str, dict[str, Any]] = {}

            if parsed_args.amend:
                existing = list(
                    placement_client.resource_provider_inventories(rp.id)
                )
                for inv in existing:
                    inventories[inv.resource_class] = {
                        f: getattr(inv, f)
                        for f in FIELDS
                        if getattr(inv, f) is not None
                    }

            for r in parsed_args.resource:
                name, field, value = parse_resource_argument(r)
                if name not in inventories:
                    inventories[name] = {}
                inventories[name][field] = value

            try:
                if not parsed_args.dry_run:
                    placement_client.set_resource_provider_inventories(
                        rp.id, inventories, rp.generation
                    )
                    updated_inventories = list(
                        placement_client.resource_provider_inventories(rp.id)
                    )
                    resources_list.append((rp.id, updated_inventories))
                else:
                    resources_list.append((rp.id, inventories))
            except Exception as exp:
                if parsed_args.aggregate:
                    self.log.error(
                        _(
                            'Failed to set inventory for '
                            'resource provider %(rp)s: %(exp)s.'
                        ),
                        {'rp': rp.id, 'exp': exp},
                    )
                    ret += 1
                    continue
                raise

        if ret > 0:
            msg = _(
                'Failed to set inventory for %(ret)s of %(total)s '
                'resource providers.'
            ) % {'ret': ret, 'total': len(rps)}
            raise exceptions.CommandError(msg)

        fields: tuple[str, ...] = ('resource_class', *FIELDS)

        def get_rows_from_objects(
            inv_list: list[_inventory.ResourceProviderInventory],
            rp_uuid: str | None = None,
        ) -> Iterable[tuple[Any, ...]]:
            prepend = (rp_uuid,) if rp_uuid else ()
            return (
                (
                    *prepend,
                    inv.resource_class,
                    *tuple(getattr(inv, f) for f in FIELDS),
                )
                for inv in inv_list
            )

        def get_rows_from_dict(
            inv_dict: dict[str, dict[str, Any]],
            rp_uuid: str | None = None,
        ) -> Iterable[tuple[Any, ...]]:
            prepend = (rp_uuid,) if rp_uuid else ()
            return (
                (*prepend, rc, *tuple(inv.get(f) for f in FIELDS))
                for rc, inv in inv_dict.items()
            )

        if parsed_args.aggregate:
            rows: Iterable[Any] = ()
            for rp_id, result in resources_list:
                # Dry runs store dictionaries; normal runs store SDK objects.
                # mypy cannot infer this link to dry_run, so cast accordingly.
                if parsed_args.dry_run:
                    subrows = get_rows_from_dict(
                        cast(dict[str, dict[str, Any]], result), rp_uuid=rp_id
                    )
                else:
                    subrows = get_rows_from_objects(
                        cast(
                            list[_inventory.ResourceProviderInventory], result
                        ),
                        rp_uuid=rp_id,
                    )
                rows = itertools.chain(rows, subrows)
            fields = ('resource_provider', *fields)
            return fields, rows
        else:
            rp_id, result = resources_list[0]
            # As above, dry_run determines the stored type, making these casts
            # safe even though mypy cannot infer that relationship.
            if parsed_args.dry_run:
                return fields, get_rows_from_dict(
                    cast(dict[str, dict[str, Any]], result)
                )
            else:
                return fields, get_rows_from_objects(
                    cast(list[_inventory.ResourceProviderInventory], result)
                )


class SetClassInventory(command.ShowOne):
    """Replace the inventory record of the class for the resource provider.

    Example::

        openstack resource provider inventory class set <uuid> VCPU \
            --total 16 \
            --max_unit 4 \
            --reserved 1
    """

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'uuid', metavar='<uuid>', help='UUID of the resource provider'
        )
        parser.add_argument('resource_class', metavar='<class>', help=RC_HELP)
        for name, help in FIELDS.items():
            hyphen_name = name.replace('_', '-')
            parser.add_argument(
                '--' + hyphen_name,
                dest=name,
                metavar=f'<{name}>',
                required=name in ('total',),
                type=float if name in ('allocation_ratio',) else int,
                help=help,
            )
            if hyphen_name != name:
                parser.add_argument(
                    '--' + name,
                    dest=name,
                    metavar=f'<{name}>',
                    type=float if name in ('allocation_ratio',) else int,
                    help=argparse.SUPPRESS,
                )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[Any]]:
        placement_client = self.app.client_manager.sdk_connection.placement

        rp = placement_client.get_resource_provider(parsed_args.uuid)

        field_values = {}
        for field in FIELDS:
            value = getattr(parsed_args, field, None)
            if value is not None:
                field_values[field] = value

        rpi = placement_client.update_resource_provider_inventory(
            parsed_args.resource_class,
            resource_provider=parsed_args.uuid,
            resource_provider_generation=rp.generation,
            **field_values,
        )

        return (
            tuple(FIELDS),
            tuple(getattr(rpi, f) for f in FIELDS),
        )


class DeleteInventory(command.Command):
    """Delete the inventory.

    Depending on the resource class argument presence, delete all inventory for
    a given resource provider or for a resource provider/class pair.

    Delete all inventories for given resource provider requires at least
    ``--os-placement-api-version 1.5``.
    """

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'uuid', metavar='<uuid>', help='UUID of the resource provider'
        )
        parser.add_argument(
            '--resource-class',
            metavar='<resource_class>',
            help=(
                RC_HELP + '\n'
                'This argument can be omitted starting with '
                '``--os-placement-api-version 1.5``. If it is omitted all '
                'inventories of the specified resource provider '
                'will be deleted.'
            ),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        placement_client = self.app.client_manager.sdk_connection.placement

        if parsed_args.resource_class is not None:
            placement_client.delete_resource_provider_inventory(
                parsed_args.resource_class,
                resource_provider=parsed_args.uuid,
                ignore_missing=False,
            )
        else:
            if not sdk_utils.supports_microversion(placement_client, '1.5'):
                msg = _(
                    '--os-placement-api-version 1.5 or greater is required '
                    'to delete all inventories for a resource provider. '
                    'Specify --resource-class to delete a specific inventory.'
                )
                raise exceptions.CommandError(msg)
            placement_client.delete_resource_provider_inventories(
                parsed_args.uuid
            )


class ShowInventory(command.ShowOne):
    """Show the inventory for a given resource provider/class pair."""

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'uuid', metavar='<uuid>', help='UUID of the resource provider'
        )
        parser.add_argument(
            'resource_class', metavar='<resource_class>', help=RC_HELP
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[Any]]:
        placement_client = self.app.client_manager.sdk_connection.placement

        rpi = placement_client.get_resource_provider_inventory(
            parsed_args.resource_class,
            resource_provider=parsed_args.uuid,
        )
        rp_with_usages = placement_client.fetch_resource_provider_usages(
            parsed_args.uuid
        )
        used = rp_with_usages.usages.get(parsed_args.resource_class, 0)

        fields = (*FIELDS, 'used')
        data = (*tuple(getattr(rpi, f) for f in FIELDS), used)
        return fields, data


class ListInventory(command.Lister):
    """List inventories for a given resource provider."""

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'uuid', metavar='<uuid>', help='UUID of the resource provider'
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[tuple[str, ...], Iterable[tuple[Any, ...]]]:
        placement_client = self.app.client_manager.sdk_connection.placement

        inventories = list(
            placement_client.resource_provider_inventories(parsed_args.uuid)
        )
        rp_with_usages = placement_client.fetch_resource_provider_usages(
            parsed_args.uuid
        )

        fields = ('resource_class', *FIELDS, 'used')
        rows = (
            (
                inv.resource_class,
                *tuple(getattr(inv, f) for f in FIELDS),
                rp_with_usages.usages.get(inv.resource_class, 0),
            )
            for inv in inventories
        )
        return fields, rows
