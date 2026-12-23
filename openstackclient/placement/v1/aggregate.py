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
from collections.abc import Iterable
from typing import Any

from openstack import utils as sdk_utils
from osc_lib import exceptions

from openstackclient import command
from openstackclient.i18n import _

BASE_URL = '/resource_providers/{uuid}/aggregates'
FIELDS = ('uuid',)


class SetAggregate(command.Lister):
    """Associate a list of aggregates with the resource provider.

    Each request cleans up previously associated resource provider
    aggregates entirely and sets the new ones. Passing empty aggregate
    UUID list will remove all associations with aggregates for the
    particular resource provider.

    This command requires at least ``--os-placement-api-version 1.1``.
    """

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'uuid', metavar='<uuid>', help='UUID of the resource provider'
        )
        parser.add_argument(
            '--aggregate',
            metavar='<aggregate_uuid>',
            help=(
                'UUID of the aggregate. Specify multiple times to associate '
                'a resource provider with multiple aggregates.'
            ),
            action='append',
            default=[],
        )
        parser.add_argument(
            '--generation',
            metavar='<resource_provider_generation>',
            type=int,
            help=(
                'The generation of resource provider. Must match the server-'
                'side generation of the resource provider or the operation '
                'will fail '
                '(requires at least --os-placement-api-version 1.19)'
            ),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[tuple[str, ...], Iterable[tuple[Any, ...]]]:
        placement_client = self.app.client_manager.sdk_connection.placement

        if not sdk_utils.supports_microversion(placement_client, '1.1'):
            msg = _(
                "--os-placement-api-version 1.1 or greater is required to "
                "support the 'aggregate set' command"
            )
            raise exceptions.CommandError(msg)

        aggregate = parsed_args.aggregate
        generation = None
        if parsed_args.generation is not None:
            if not sdk_utils.supports_microversion(placement_client, '1.19'):
                msg = _(
                    '--os-placement-api-version 1.19 or greater is required '
                    'to support the --generation option'
                )
                raise exceptions.CommandError(msg)
            generation = parsed_args.generation

        if not sdk_utils.supports_microversion(placement_client, '1.19'):
            rp = placement_client.set_resource_provider_aggregates(
                parsed_args.uuid, *aggregate
            )
        else:
            if generation is None:
                raise exceptions.CommandError(
                    'A generation must be specified.'
                )
            # Fetch the RP, override generation with the user-provided value
            # (for explicit conflict detection), then call set_aggregates.
            rp = placement_client.get_resource_provider(parsed_args.uuid)
            rp.generation = generation
            rp = rp.set_aggregates(placement_client, aggregates=aggregate)

        return FIELDS, [(a,) for a in rp.aggregates]


class ListAggregate(command.Lister):
    """List resource provider aggregates.

    This command requires at least ``--os-placement-api-version 1.1``.
    """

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

        if not sdk_utils.supports_microversion(placement_client, '1.1'):
            msg = _(
                "--os-placement-api-version 1.1 or greater is required to "
                "support the 'aggregate list' command"
            )
            raise exceptions.CommandError(msg)

        rp = placement_client.fetch_resource_provider_aggregates(
            parsed_args.uuid
        )
        return FIELDS, [(a,) for a in rp.aggregates]
