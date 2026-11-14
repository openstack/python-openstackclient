#   Copyright 2013 Nebula Inc.
#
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

"""Container v1 action implementations"""

import argparse
import logging
from collections.abc import Iterable, Sequence
from typing import Any

from openstack.object_store.v1 import container as _container
from openstack.object_store.v1 import obj as _obj
from osc_lib.cli import format_columns
from osc_lib.cli import parseractions
from osc_lib import utils

from openstackclient import command
from openstackclient.common import pagination
from openstackclient.i18n import _
from openstackclient.object import common

LOG = logging.getLogger(__name__)


def _format_container(
    container: _container.Container,
    account_id: str,
) -> tuple[
    tuple[str, ...], tuple[str | int | format_columns.DictColumn | None, ...]
]:
    column_map = {
        'bytes_used': 'bytes_used',
        'name': 'container',
        'object_count': 'object_count',
        'storage_policy': 'storage_policy',
    }
    for attr, header in (
        ('read_ACL', 'read_acl'),
        ('write_ACL', 'write_acl'),
        ('sync_to', 'sync_to'),
        ('sync_key', 'sync_key'),
    ):
        if getattr(container, attr) is not None:
            column_map[attr] = header
    if container.metadata:
        column_map['metadata'] = 'properties'
    column_headers, columns = zip(
        *sorted((header, attr) for attr, header in column_map.items())
    )
    return (
        ('account', *column_headers),
        (
            account_id,
            *utils.get_item_properties(
                container,
                columns,
                mixed_case_fields=['read_ACL', 'write_ACL'],
                formatters={'metadata': format_columns.DictColumn},
            ),
        ),
    )


class CreateContainer(command.Lister):
    _description = _("Create new container")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)

        read_acl_group = parser.add_mutually_exclusive_group()
        read_acl_group.add_argument(
            '--public',
            action='store_true',
            default=False,
            help="Make the container publicly readable",
        )
        read_acl_group.add_argument(
            '--read-acl',
            help=_('Read ACL string'),
        )

        parser.add_argument(
            '--storage-policy',
            help="Specify a particular storage policy to use.",
        )
        parser.add_argument(
            'containers',
            metavar='<container-name>',
            nargs="+",
            help=_('New container name(s)'),
        )
        parser.add_argument(
            '--write-acl',
            help=_('Write ACL string'),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[tuple[Any, ...]]]:
        client = self.app.client_manager.sdk_connection.object_store
        account_id = common.get_account_id(client)
        results = []
        for container in parsed_args.containers:
            if len(container) > 256:
                msg = _(
                    'Container name is %d characters long, the default limit'
                    ' is 256'
                )
                LOG.warning(msg, len(container))
            attrs = {}
            if parsed_args.public:
                attrs['read_ACL'] = '.r:*,.rlistings'
            elif parsed_args.read_acl is not None:
                attrs['read_ACL'] = parsed_args.read_acl
            if parsed_args.write_acl is not None:
                attrs['write_ACL'] = parsed_args.write_acl
            if parsed_args.storage_policy is not None:
                attrs['storage_policy'] = parsed_args.storage_policy
            data = client.create_container(container, **attrs)
            results.append((account_id, data.name, data.transaction_id))

        columns = ("account", "container", "x-trans-id")
        return (
            columns,
            results,
        )


class DeleteContainer(command.Command):
    _description = _("Delete container")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            '--recursive',
            '-r',
            action='store_true',
            default=False,
            help=_('Recursively delete objects and container'),
        )
        parser.add_argument(
            'containers',
            metavar='<container>',
            nargs="+",
            help=_('Container(s) to delete'),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        client = self.app.client_manager.sdk_connection.object_store
        for container in parsed_args.containers:
            if parsed_args.recursive:
                for obj in client.objects(container):
                    # Preserve manifest-only deletion. Segment objects in
                    # this container are deleted through the listing itself.
                    resource = _obj.Object(
                        id=obj.id,
                        container=container,
                        is_static_large_object=False,
                    )
                    client.delete_object(resource, ignore_missing=False)
            client.delete_container(container, ignore_missing=False)


class ListContainer(command.Lister):
    _description = _("List containers")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            "--prefix",
            metavar="<prefix>",
            help=_("Filter list using <prefix>"),
        )
        pagination.add_marker_pagination_option_to_parser(
            parser, include_max_items=False
        )
        parser.add_argument(
            "--end-marker",
            metavar="<end-marker>",
            help=_("End anchor for paging"),
        )
        parser.add_argument(
            '--long',
            action='store_true',
            default=False,
            help=_('List additional fields in output'),
        )
        parser.add_argument(
            '--all',
            action='store_true',
            default=False,
            help=_('List all containers (default is 10000)'),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[tuple[Any, ...]]]:
        columns: tuple[str, ...] = ('Name',)
        if parsed_args.long:
            columns += ('Bytes', 'Count')

        kwargs = {}
        if parsed_args.prefix:
            kwargs['prefix'] = parsed_args.prefix
        if parsed_args.marker:
            kwargs['marker'] = parsed_args.marker
        if parsed_args.end_marker:
            kwargs['end_marker'] = parsed_args.end_marker
        if parsed_args.limit:
            kwargs['limit'] = parsed_args.limit
        kwargs['paginated'] = parsed_args.all

        data = self.app.client_manager.sdk_connection.object_store.containers(
            **kwargs
        )

        return (
            columns,
            (utils.get_item_properties(s, columns) for s in data),
        )


class SaveContainer(command.Command):
    _description = _("Save container contents locally")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'container',
            metavar='<container>',
            help=_('Container to save'),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        client = self.app.client_manager.sdk_connection.object_store
        for obj in client.objects(parsed_args.container):
            common.save_object(
                client,
                parsed_args.container,
                obj.name,
                stdout=self.app.stdout.buffer if obj.name == '-' else None,
            )


class SetContainer(command.Command):
    _description = _("Set container properties")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'container',
            metavar='<container>',
            help=_('Container to modify'),
        )
        parser.add_argument(
            "--property",
            metavar="<key=value>",
            action=parseractions.KeyValueAction,
            help=_(
                "Set a property on this container "
                "(repeat option to set multiple properties)"
            ),
        )
        parser.add_argument(
            '--read-acl',
            help=_('Read ACL string'),
        )
        parser.add_argument(
            '--write-acl',
            help=_('Write ACL string'),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        client = self.app.client_manager.sdk_connection.object_store
        properties = {}
        for key, value in (parsed_args.property or {}).items():
            if not utils.is_ascii(key) or not utils.is_ascii(value):
                LOG.error('Cannot set property %s to non-ascii value', key)
                continue
            # --property always sets custom metadata, never system headers.
            properties['X-Container-Meta-' + key] = value
        if parsed_args.read_acl is not None:
            properties['read_ACL'] = parsed_args.read_acl
        if parsed_args.write_acl is not None:
            properties['write_ACL'] = parsed_args.write_acl
        if properties:
            client.set_container_metadata(
                parsed_args.container, refresh=False, **properties
            )


class ShowContainer(command.ShowOne):
    _description = _("Display container details")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'container',
            metavar='<container>',
            help=_('Container to display'),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[Any]]:
        client = self.app.client_manager.sdk_connection.object_store
        container = client.get_container_metadata(parsed_args.container)
        return _format_container(container, common.get_account_id(client))


class UnsetContainer(command.Command):
    _description = _("Unset container properties")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'container',
            metavar='<container>',
            help=_('Container to modify'),
        )
        parser.add_argument(
            '--property',
            metavar='<key>',
            action='append',
            default=[],
            help=_(
                'Property to remove from container '
                '(repeat option to remove multiple properties)'
            ),
        )
        parser.add_argument(
            '--read-acl',
            action='store_true',
            default=False,
            help=_("Remove read ACL"),
        )
        parser.add_argument(
            '--write-acl',
            action='store_true',
            default=False,
            help=_("Remove write ACL"),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        client = self.app.client_manager.sdk_connection.object_store
        if parsed_args.property:
            client.delete_container_metadata(
                parsed_args.container,
                ['X-Container-Meta-' + key for key in parsed_args.property],
            )
        properties = {}
        if parsed_args.read_acl:
            properties['read_ACL'] = ''
        if parsed_args.write_acl:
            properties['write_ACL'] = ''
        if properties:
            client.set_container_metadata(
                parsed_args.container, refresh=False, **properties
            )
