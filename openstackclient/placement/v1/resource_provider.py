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
from typing import Any
import uuid

from openstack import utils as sdk_utils
from osc_lib import exceptions
from osc_lib import utils

from openstackclient import command
from openstackclient.i18n import _
from openstackclient.placement.v1 import common

# SDK attribute names that map to the user-visible column names
_RP_COLUMNS: tuple[str, ...] = ('uuid', 'name', 'generation')
_RP_FIELDS: tuple[str, ...] = ('id', 'name', 'generation')
_RP_COLUMNS_V14 = (*_RP_COLUMNS, 'root_provider_uuid', 'parent_provider_uuid')
_RP_FIELDS_V14 = (*_RP_FIELDS, 'root_provider_id', 'parent_provider_id')


class CreateResourceProvider(command.ShowOne):
    """Create a new resource provider"""

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            '--parent-provider',
            metavar='<parent_provider>',
            help=(
                'UUID of the parent provider. Omit for no parent. '
                '(requires at least --os-placement-api-version 1.14)'
            ),
        )
        parser.add_argument(
            '--uuid', metavar='<uuid>', help='UUID of the resource provider'
        )
        parser.add_argument(
            'name', metavar='<name>', help='Name of the resource provider'
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[Any]]:
        placement_client = self.app.client_manager.sdk_connection.placement

        provider_uuid = parsed_args.uuid or str(uuid.uuid4())
        kwargs: dict[str, Any] = {
            'name': parsed_args.name,
            'id': provider_uuid,
        }
        if parsed_args.parent_provider:
            if not sdk_utils.supports_microversion(placement_client, '1.14'):
                msg = _(
                    '--os-placement-api-version 1.14 or greater is required '
                    'to support the --parent-provider option'
                )
                raise exceptions.CommandError(msg)
            kwargs['parent_provider_uuid'] = parsed_args.parent_provider

        rp = placement_client.create_resource_provider(**kwargs)
        # Before microversion 1.20, POST returns 201 with no body. Fetch by
        # the UUID sent on create, avoiding an ambiguous name-or-ID lookup.
        if rp.generation is None:
            rp = placement_client.get_resource_provider(provider_uuid)

        if sdk_utils.supports_microversion(placement_client, '1.14'):
            return _RP_COLUMNS_V14, utils.get_item_properties(
                rp, _RP_FIELDS_V14
            )
        return _RP_COLUMNS, utils.get_item_properties(rp, _RP_FIELDS)


class ListResourceProvider(command.Lister):
    """List resource providers"""

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            '--uuid', metavar='<uuid>', help='UUID of the resource provider'
        )
        parser.add_argument(
            '--name', metavar='<name>', help='Name of the resource provider'
        )
        parser.add_argument(
            '--resource',
            metavar='<resource_class>=<value>',
            default=[],
            action='append',
            help=(
                'A resource class value pair indicating an amount of '
                'resource of a specified class that a provider must have the '
                'capacity to serve. May be repeated. '
                '(requires at least --os-placement-api-version 1.4)'
            ),
        )
        parser.add_argument(
            '--in-tree',
            metavar='<in_tree>',
            help=(
                'Restrict listing to the same "provider tree" as the '
                'specified provider UUID. '
                '(requires at least --os-placement-api-version 1.14)'
            ),
        )
        parser.add_argument(
            '--required',
            metavar='<required>',
            action='append',
            default=[],
            help=(
                'A required trait. May be repeated. Resource providers '
                'must collectively contain all of the required traits. '
                'This option requires at least '
                '``--os-placement-api-version 1.18``. '
                'Since ``--os-placement-api-version 1.39`` the value of '
                'this parameter can be a comma separated list of trait names '
                'to express OR relationship between those traits.'
            ),
        )
        parser.add_argument(
            '--forbidden',
            metavar='<forbidden>',
            action='append',
            default=[],
            help=(
                'A forbidden trait. May be repeated. Returned resource '
                'providers must not contain any of the specified traits. '
                'This option requires at least '
                '``--os-placement-api-version 1.22``.'
            ),
        )
        parser.add_argument(
            '--member-of',
            default=[],
            action='append',
            metavar='<member_of>',
            help=(
                'A list of comma-separated UUIDs of the resource provider '
                'aggregates. The returned resource providers must be '
                'associated with at least one of the aggregates identified '
                'by uuid. This param requires at least '
                '``--os-placement-api-version 1.3`` and can be repeated to '
                'add(restrict) the condition with '
                '``--os-placement-api-version 1.24`` or greater. '
                'For example, to get candidates either in agg1 or in agg2 '
                'and definitely in agg3, specify:\n\n'
                '``--member_of <agg1>,<agg2> --member_of <agg3>``'
            ),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[tuple[str, ...], Iterable[tuple[Any, ...]]]:
        placement_client = self.app.client_manager.sdk_connection.placement

        filters: dict[str, Any] = {}
        if parsed_args.name:
            filters['name'] = parsed_args.name
        if parsed_args.uuid:
            filters['uuid'] = parsed_args.uuid
        if parsed_args.resource:
            if not sdk_utils.supports_microversion(placement_client, '1.4'):
                msg = _(
                    '--os-placement-api-version 1.4 or greater is required '
                    'to support the --resource option'
                )
                raise exceptions.CommandError(msg)
            filters['resources'] = ','.join(
                r.replace('=', ':') for r in parsed_args.resource
            )
        if parsed_args.in_tree:
            if not sdk_utils.supports_microversion(placement_client, '1.14'):
                msg = _(
                    '--os-placement-api-version 1.14 or greater is required '
                    'to support the --in-tree option'
                )
                raise exceptions.CommandError(msg)
            filters['in_tree'] = parsed_args.in_tree

        # ResourceProvider's automatic version selection may be older than
        # these filters. Select a sufficient version explicitly when the user
        # has not configured one; never override an explicit microversion.
        filter_microversions = []
        required_traits = []
        if parsed_args.required:
            if not sdk_utils.supports_microversion(placement_client, '1.18'):
                msg = _(
                    '--os-placement-api-version 1.18 or greater is required '
                    'to support the --required option'
                )
                raise exceptions.CommandError(msg)
            if any(',' in r for r in parsed_args.required):
                if not sdk_utils.supports_microversion(
                    placement_client, '1.39'
                ):
                    msg = _(
                        '--os-placement-api-version 1.39 or greater is '
                        'required to support OR trait expressions'
                    )
                    raise exceptions.CommandError(msg)
                filter_microversions.append('1.39')
            required_traits = parsed_args.required

        forbidden_traits = []
        if parsed_args.forbidden:
            if not sdk_utils.supports_microversion(placement_client, '1.22'):
                msg = _(
                    '--os-placement-api-version 1.22 or greater is required '
                    'to support the --forbidden option'
                )
                raise exceptions.CommandError(msg)
            filter_microversions.append('1.22')
            forbidden_traits = ['!' + f for f in parsed_args.forbidden]

        required_params = common.get_required_query_param_from_args(
            required_traits, forbidden_traits
        )
        if required_params:
            filters['required'] = required_params

        if parsed_args.member_of:
            if not sdk_utils.supports_microversion(placement_client, '1.3'):
                msg = _(
                    '--os-placement-api-version 1.3 or greater is required '
                    'to support the --member-of option'
                )
                raise exceptions.CommandError(msg)
            if len(parsed_args.member_of) > 1:
                if not sdk_utils.supports_microversion(
                    placement_client, '1.24'
                ):
                    msg = _(
                        '--os-placement-api-version 1.24 or greater is '
                        'required to repeat the --member-of option'
                    )
                    raise exceptions.CommandError(msg)
                filter_microversions.append('1.24')
            filters['member_of'] = [
                'in:' + aggs for aggs in parsed_args.member_of
            ]

        if (
            placement_client.default_microversion is None
            and filter_microversions
        ):
            filters['microversion'] = max(
                filter_microversions,
                key=lambda v: tuple(int(part) for part in v.split('.')),
            )

        rps = list(placement_client.resource_providers(**filters))

        if sdk_utils.supports_microversion(placement_client, '1.14'):
            columns = _RP_COLUMNS_V14
            fields = _RP_FIELDS_V14
        else:
            columns = _RP_COLUMNS
            fields = _RP_FIELDS

        rows = (utils.get_item_properties(rp, fields) for rp in rps)
        return columns, rows


class ShowResourceProvider(command.ShowOne):
    """Show resource provider details"""

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'uuid', metavar='<uuid>', help='UUID of the resource provider'
        )
        parser.add_argument(
            '--allocations',
            action='store_true',
            help='include the info on allocations of the provider resources',
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[Any]]:
        placement_client = self.app.client_manager.sdk_connection.placement

        rp = placement_client.get_resource_provider(parsed_args.uuid)

        if sdk_utils.supports_microversion(placement_client, '1.14'):
            columns = _RP_COLUMNS_V14
            fields = _RP_FIELDS_V14
        else:
            columns = _RP_COLUMNS
            fields = _RP_FIELDS

        data = list(utils.get_item_properties(rp, fields))

        if parsed_args.allocations:
            allocs = {}
            for allocation in placement_client.resource_provider_allocations(
                parsed_args.uuid
            ):
                entry = {'resources': allocation.resources}
                # Preserve the API output shape, including a nullable consumer
                # generation from microversion 1.28 onwards.
                if allocation.microversion is not None and tuple(
                    int(part) for part in allocation.microversion.split('.')
                ) >= (1, 28):
                    entry['consumer_generation'] = (
                        allocation.consumer_generation
                    )
                allocs[allocation.consumer_id] = entry
            columns = (*columns, 'allocations')
            data.append(allocs)

        return columns, data


class SetResourceProvider(command.ShowOne):
    """Update an existing resource provider"""

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'uuid', metavar='<uuid>', help='UUID of the resource provider'
        )
        parser.add_argument(
            '--name',
            metavar='<name>',
            help='A new name of the resource provider',
            required=True,
        )
        parser.add_argument(
            '--parent-provider',
            metavar='<parent_provider>',
            help=(
                'UUID of the parent provider. Can only be set if the resource '
                'provider has no parent yet. This option requires at least '
                '--os-placement-api-version 1.14.'
            ),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[Any]]:
        placement_client = self.app.client_manager.sdk_connection.placement

        kwargs: dict[str, Any] = {'name': parsed_args.name}
        # Not knowing the previous state of a resource the client cannot catch
        # it, but if the user tries to re-parent a resource provider the server
        # returns an easy to understand error:
        #     Unable to save resource provider RP-ID:
        #     Object action update failed because:
        #     re-parenting a provider is not currently allowed.
        #     (HTTP 400)
        if parsed_args.parent_provider:
            if not sdk_utils.supports_microversion(placement_client, '1.14'):
                msg = _(
                    '--os-placement-api-version 1.14 or greater is required '
                    'to support the --parent-provider option'
                )
                raise exceptions.CommandError(msg)
            kwargs['parent_provider_id'] = parsed_args.parent_provider

        rp = placement_client.update_resource_provider(
            parsed_args.uuid, **kwargs
        )

        if sdk_utils.supports_microversion(placement_client, '1.14'):
            return _RP_COLUMNS_V14, utils.get_item_properties(
                rp, _RP_FIELDS_V14
            )
        return _RP_COLUMNS, utils.get_item_properties(rp, _RP_FIELDS)


class DeleteResourceProvider(command.Command):
    """Delete a resource provider"""

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'uuid', metavar='<uuid>', help='UUID of the resource provider'
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        placement_client = self.app.client_manager.sdk_connection.placement
        placement_client.delete_resource_provider(
            parsed_args.uuid, ignore_missing=False
        )
