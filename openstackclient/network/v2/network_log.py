# Copyright 2017-2018 FUJITSU LIMITED.
# All Rights Reserved
#
#    Licensed under the Apache License, Version 2.0 (the "License"); you may
#    not use this file except in compliance with the License. You may obtain
#    a copy of the License at
#
#         http://www.apache.org/licenses/LICENSE-2.0
#
#    Unless required by applicable law or agreed to in writing, software
#    distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
#    WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
#    License for the specific language governing permissions and limitations
#    under the License.

import argparse
import logging
from collections.abc import Iterable, Sequence
from typing import Any

from cliff import columns as cliff_columns
from openstack.network.v2 import network_log as _net_log
from osc_lib.cli import identity as identity_utils
from osc_lib import exceptions
from osc_lib import utils
from osc_lib.utils import columns as column_util

from openstackclient import command
from openstackclient.i18n import _
from openstackclient.identity import common as identity_common


LOG = logging.getLogger(__name__)

_attr_map = [
    ('id', 'ID', column_util.LIST_BOTH),
    ('description', 'Description', column_util.LIST_LONG_ONLY),
    ('enabled', 'Enabled', column_util.LIST_BOTH),
    ('name', 'Name', column_util.LIST_BOTH),
    ('target_id', 'Target', column_util.LIST_LONG_ONLY),
    ('project_id', 'Project', column_util.LIST_LONG_ONLY),
    ('resource_id', 'Resource', column_util.LIST_LONG_ONLY),
    ('resource_type', 'Type', column_util.LIST_BOTH),
    ('event', 'Event', column_util.LIST_LONG_ONLY),
    ('summary', 'Summary', column_util.LIST_SHORT_ONLY),
]

# 'summary' is a computed column only shown in the (short) list output, so it
# must be excluded from the column map used by the show/create commands.
_attr_map_dict = {x[0]: x[1] for x in _attr_map if x[0] != 'summary'}


class SummaryColumn(cliff_columns.FormattableColumn[Any]):
    def human_readable(self) -> str:
        log = self._value
        event = 'Event: ' + (log.event.upper() if log.event else 'ALL')
        port = '(port) ' + log.target_id if log.target_id else ''
        if log.resource_id:
            res = f'({log.resource_type}) {log.resource_id}'
        else:
            res = ''
        t_prefix = 'Logged: '
        if port and res:
            t = f'{res} on {port}'
        else:
            # Either of res and port is empty, so concatenation works fine
            t = res + port
        target = t_prefix + t if t else t_prefix + '(None specified)'
        return ',\n'.join([event, target])

    def machine_readable(self) -> dict[str, Any]:
        log = self._value
        return {
            'event': log.event.upper() if log.event else 'ALL',
            'resource_type': log.resource_type,
            'resource_id': log.resource_id,
            'target_id': log.target_id,
        }


def _get_columns(
    item: _net_log.Log,
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    hidden_columns = ['location', 'tenant_id']
    return utils.get_osc_show_columns_for_sdk_resource(
        item, _attr_map_dict, hidden_columns
    )


def _get_common_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        '--description',
        metavar='<description>',
        help=_('Description of the network log'),
    )
    enable_group = parser.add_mutually_exclusive_group()
    enable_group.add_argument(
        '--enable',
        action='store_const',
        const=True,
        dest='enabled',
        default=None,
        help=_('Enable this log'),
    )
    enable_group.add_argument(
        '--disable',
        action='store_const',
        const=False,
        dest='enabled',
        default=None,
        help=_('Disable this log (default is enabled)'),
    )


class CreateNetworkLog(command.ShowOne):
    _description = _("Create a new network log")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        _get_common_parser(parser)
        identity_utils.add_project_owner_option_to_parser(parser)
        parser.add_argument(
            'name', metavar='<name>', help=_('Name for the network log')
        )
        parser.add_argument(
            '--event',
            metavar='{ALL,ACCEPT,DROP}',
            choices=['ALL', 'ACCEPT', 'DROP'],
            type=lambda string: string.upper(),
            help=_('An event to store with log'),
        )
        # NOTE(yushiro) '--resource-type' is managed by following command:
        # "openstack network loggable resources list". Therefore, this option
        # shouldn't have "choices" like ['security_group', 'firewall_group']
        parser.add_argument(
            '--resource-type',
            metavar='<resource-type>',
            required=True,
            type=lambda string: string.lower(),
            help=_(
                "Network log type(s). "
                "(use 'network loggable resources list' to see supported "
                "type(s))"
            ),
        )
        parser.add_argument(
            '--resource',
            metavar='<resource>',
            help=_(
                'Name or ID of resource (security group or firewall group) '
                'that used for logging. You can control for logging target '
                'combination with --target option.'
            ),
        )
        parser.add_argument(
            '--target',
            metavar='<target>',
            help=_(
                'Port (name or ID) for logging. You can control '
                'for logging target combination with --resource option.'
            ),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[Any]]:
        client = self.app.client_manager.network
        attrs: dict[str, Any] = {'resource_type': parsed_args.resource_type}
        if parsed_args.project is not None:
            attrs['project_id'] = identity_common.find_project_id_sdk(
                self.app.client_manager.sdk_connection.identity,
                parsed_args.project,
                parsed_args.project_domain,
            )
        if parsed_args.resource:
            match parsed_args.resource_type:
                case 'security_group':
                    resource_id = client.find_security_group(
                        parsed_args.resource, ignore_missing=False
                    ).id
                case 'firewall_group':
                    resource_id = client.find_firewall_group(
                        parsed_args.resource, ignore_missing=False
                    ).id
                case _:
                    msg = _(
                        "Unsupported resource type '%(resource_type)s' for "
                        "--resource. Use 'openstack network loggable "
                        "resources list' to see supported types."
                    ) % {'resource_type': parsed_args.resource_type}
                    raise exceptions.CommandError(msg)
            attrs['resource_id'] = resource_id
        if parsed_args.target:
            # NOTE(yushiro) Currently, we're supporting only port
            attrs['target_id'] = client.find_port(
                parsed_args.target, ignore_missing=False
            ).id
        if parsed_args.event:
            attrs['event'] = parsed_args.event
        if parsed_args.enabled is not None:
            attrs['enabled'] = parsed_args.enabled
        attrs['name'] = parsed_args.name
        if parsed_args.description is not None:
            attrs['description'] = parsed_args.description
        obj = client.create_log(**attrs)
        display_columns, columns = _get_columns(obj)
        data = utils.get_item_properties(obj, columns)
        return (display_columns, data)


class DeleteNetworkLog(command.Command):
    _description = _("Delete network log(s)")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'network_log',
            metavar='<network-log>',
            nargs='+',
            help=_('Network log(s) to delete (name or ID)'),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        client = self.app.client_manager.network
        result = 0
        for log_res in parsed_args.network_log:
            try:
                obj = client.find_log(log_res, ignore_missing=False)
                client.delete_log(obj)
            except Exception as e:
                result += 1
                LOG.error(
                    _(
                        "Failed to delete network log with "
                        "name or ID '%(network_log)s': %(e)s"
                    ),
                    {'network_log': log_res, 'e': e},
                )

        if result > 0:
            total = len(parsed_args.network_log)
            msg = _(
                "%(result)s of %(total)s network log(s) failed to delete"
            ) % {'result': result, 'total': total}
            raise exceptions.CommandError(msg)


class ListLoggableResource(command.Lister):
    _description = _("List supported loggable resources")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        # TODO(lajoskatona): Remove this option in a future release. It is
        # only kept for compatibility with the neutronclient command.
        parser.add_argument(
            '--long',
            action='store_true',
            help=argparse.SUPPRESS,
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[tuple[Any, ...]]]:
        client = self.app.client_manager.network
        data = client.loggable_resources()
        return (
            ['Supported types'],
            (utils.get_item_properties(s, ['type']) for s in data),
        )


class ListNetworkLog(command.Lister):
    _description = _("List network logs")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            '--long',
            action='store_true',
            help=_("List additional fields in output"),
        )
        # TODO(yushiro): We'll support filtering in the future.
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[tuple[Any, ...]]]:
        client = self.app.client_manager.network
        headers, columns = column_util.get_column_definitions(
            _attr_map, long_listing=parsed_args.long
        )
        data = client.logs()
        # 'summary' is computed from several attributes of the log,
        # compute it separately with SummaryColumn.
        attr_columns = tuple(c for c in columns if c != 'summary')

        def _get_row(log: _net_log.Log) -> tuple[Any, ...]:
            row = utils.get_item_properties(log, attr_columns)
            if 'summary' in columns:
                row += (SummaryColumn(log),)
            return row

        return (headers, (_get_row(s) for s in data))


class SetNetworkLog(command.Command):
    _description = _("Set network log properties")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        _get_common_parser(parser)
        parser.add_argument(
            'network_log',
            metavar='<network-log>',
            help=_('Network log to set (name or ID)'),
        )
        parser.add_argument(
            '--name', metavar='<name>', help=_('Name of the network log')
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        client = self.app.client_manager.network
        obj = client.find_log(parsed_args.network_log, ignore_missing=False)
        attrs: dict[str, Any] = {}
        if parsed_args.enabled is not None:
            attrs['enabled'] = parsed_args.enabled
        if parsed_args.name is not None:
            attrs['name'] = parsed_args.name
        if parsed_args.description is not None:
            attrs['description'] = parsed_args.description
        try:
            client.update_log(obj, **attrs)
        except Exception as e:
            msg = _("Failed to set network log '%(logging)s': %(e)s") % {
                'logging': parsed_args.network_log,
                'e': e,
            }
            raise exceptions.CommandError(msg)


class ShowNetworkLog(command.ShowOne):
    _description = _("Display network log details")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'network_log',
            metavar='<network-log>',
            help=_('Network log to show (name or ID)'),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[Any]]:
        client = self.app.client_manager.network
        obj = client.find_log(parsed_args.network_log, ignore_missing=False)
        display_columns, columns = _get_columns(obj)
        data = utils.get_item_properties(obj, columns)
        return (display_columns, data)
