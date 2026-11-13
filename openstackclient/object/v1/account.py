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
#

"""Account v1 action implementations"""

import argparse
from collections.abc import Iterable, Sequence
import logging
from typing import Any
import urllib.parse

from openstack.object_store.v1 import account as _account
from osc_lib.cli import format_columns
from osc_lib.cli import parseractions
from osc_lib import utils

from openstackclient import command
from openstackclient.i18n import _


LOG = logging.getLogger(__name__)


def _format_account(
    account: _account.Account,
    account_id: str,
) -> tuple[
    tuple[str, ...], tuple[str | int | format_columns.DictColumn | None, ...]
]:
    columns = (
        'account_bytes_used',
        'account_container_count',
        'account_object_count',
    )
    column_headers: tuple[str, ...] = (
        'Account',
        'Bytes',
        'Containers',
        'Objects',
    )
    data: tuple[str | int | format_columns.DictColumn | None, ...] = (
        account_id,
        *utils.get_item_properties(account, columns),
    )
    if account.metadata:
        column_headers += ('properties',)
        data += (format_columns.DictColumn(account.metadata),)
    return column_headers, data


class SetAccount(command.Command):
    _description = _("Set account properties")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            "--property",
            metavar="<key=value>",
            required=True,
            action=parseractions.KeyValueAction,
            help=_(
                "Set a property on this account "
                "(repeat option to set multiple properties)"
            ),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        client = self.app.client_manager.sdk_connection.object_store
        properties = {}
        for key, value in parsed_args.property.items():
            if not utils.is_ascii(key) or not utils.is_ascii(value):
                LOG.error('Cannot set property %s to non-ascii value', key)
                continue
            properties[key] = value
        if properties:
            client.set_account_metadata(**properties)


class ShowAccount(command.ShowOne):
    _description = _("Display account details")

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[Any]]:
        client = self.app.client_manager.sdk_connection.object_store
        account = client.get_account_metadata()
        endpoint = urllib.parse.urlparse(client.get_endpoint() or '')
        return _format_account(account, endpoint.path.split('/')[-1])


class UnsetAccount(command.Command):
    _description = _("Unset account properties")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            '--property',
            metavar='<key>',
            required=True,
            action='append',
            default=[],
            help=_(
                'Property to remove from account '
                '(repeat option to remove multiple properties)'
            ),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        client = self.app.client_manager.sdk_connection.object_store
        client.delete_account_metadata(parsed_args.property)
