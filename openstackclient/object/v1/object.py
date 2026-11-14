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

"""Object v1 action implementations"""

import argparse
import logging
from collections.abc import Iterable, Sequence
from typing import Any

from openstack.object_store.v1 import obj as _obj
from osc_lib.cli import format_columns
from osc_lib.cli import parseractions
from osc_lib import exceptions
from osc_lib import utils

from openstackclient import command
from openstackclient.common import pagination
from openstackclient.i18n import _
from openstackclient.object import common


LOG = logging.getLogger(__name__)


def _format_object(
    obj: _obj.Object,
    account_id: str,
) -> tuple[
    tuple[str, ...], tuple[str | int | format_columns.DictColumn | None, ...]
]:
    column_map = {
        'container': 'container',
        'content_type': 'content-type',
        'id': 'object',
    }
    for attr, header in (
        ('content_length', 'content-length'),
        ('last_modified_at', 'last-modified'),
        ('etag', 'etag'),
        ('manifest', 'x-object-manifest'),
    ):
        if getattr(obj, attr) is not None:
            column_map[attr] = header
    if obj.metadata:
        column_map['metadata'] = 'properties'
    column_headers, columns = zip(
        *sorted((header, attr) for attr, header in column_map.items())
    )
    return (
        ('account', *column_headers),
        (
            account_id,
            *utils.get_item_properties(
                obj,
                columns,
                formatters={'metadata': format_columns.DictColumn},
            ),
        ),
    )


class CreateObject(command.Lister):
    _description = _("Upload object to container")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'container',
            metavar='<container>',
            help=_('Container for new object'),
        )
        parser.add_argument(
            'objects',
            metavar='<filename>',
            nargs="+",
            help=_('Local filename(s) to upload'),
        )
        parser.add_argument(
            '--name',
            metavar='<name>',
            help=_(
                'Upload a file and rename it. '
                'Can only be used when uploading a single object'
            ),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[tuple[Any, ...]]]:
        if parsed_args.name:
            if len(parsed_args.objects) > 1:
                msg = _(
                    'Attempting to upload multiple objects and '
                    'using --name is not permitted'
                )
                raise exceptions.CommandError(msg)
        client = self.app.client_manager.sdk_connection.object_store
        results = []
        for obj in parsed_args.objects:
            if len(obj) > 1024:
                LOG.warning(
                    _(
                        'Object name is %s characters long, default limit'
                        ' is 1024'
                    ),
                    len(obj),
                )
            with open(obj, 'rb') as stream:
                data = client.create_object(
                    parsed_args.container,
                    parsed_args.name or obj,
                    data=stream,
                    generate_checksums=False,
                )
            # The data upload path always returns the created object.
            assert data is not None
            results.append(data)

        columns = ("object", "container", "etag")
        return (
            columns,
            (
                utils.get_item_properties(s, ('name', 'container', 'etag'))
                for s in results
            ),
        )


class DeleteObject(command.Command):
    _description = _("Delete object from container")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'container',
            metavar='<container>',
            help=_('Delete object(s) from <container>'),
        )
        parser.add_argument(
            'objects',
            metavar='<object>',
            nargs="+",
            help=_('Object(s) to delete'),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        client = self.app.client_manager.sdk_connection.object_store
        for obj in parsed_args.objects:
            # Delete only the named object, not any SLO segments it references.
            resource = _obj.Object(
                id=obj,
                container=parsed_args.container,
                is_static_large_object=False,
            )
            client.delete_object(resource, ignore_missing=False)


class ListObject(command.Lister):
    _description = _("List objects")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            "container",
            metavar="<container>",
            help=_("Container to list"),
        )
        parser.add_argument(
            "--prefix",
            metavar="<prefix>",
            help=_("Filter list using <prefix>"),
        )
        parser.add_argument(
            "--delimiter",
            metavar="<delimiter>",
            help=_("Roll up items with <delimiter>"),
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
            help=_('List all objects in container (default is 10000)'),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[tuple[Any, ...]]]:
        columns: tuple[str, ...] = ('Name',)
        if parsed_args.long:
            columns += ('Bytes', 'Hash', 'Content Type', 'Last Modified')

        kwargs = {}
        if parsed_args.prefix:
            kwargs['prefix'] = parsed_args.prefix
        if parsed_args.delimiter:
            kwargs['delimiter'] = parsed_args.delimiter
        if parsed_args.marker:
            kwargs['marker'] = parsed_args.marker
        if parsed_args.end_marker:
            kwargs['end_marker'] = parsed_args.end_marker
        if parsed_args.limit:
            kwargs['limit'] = parsed_args.limit
        kwargs['paginated'] = parsed_args.all

        data = self.app.client_manager.sdk_connection.object_store.objects(
            container=parsed_args.container, **kwargs
        )

        return (
            columns,
            (
                utils.get_item_properties(
                    s,
                    (
                        'name',
                        'content_length',
                        'etag',
                        'content_type',
                        'last_modified_at',
                    )
                    if parsed_args.long
                    else ('name',),
                )
                for s in data
            ),
        )


class SaveObject(command.Command):
    _description = _("Save object locally")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            "--file",
            metavar="<filename>",
            help=_(
                "Destination filename (defaults to object name); using '-'"
                " as the filename will print the file to stdout"
            ),
        )
        parser.add_argument(
            'container',
            metavar='<container>',
            help=_('Download <object> from <container>'),
        )
        parser.add_argument(
            "object",
            metavar="<object>",
            help=_("Object to save"),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        common.save_object(
            self.app.client_manager.sdk_connection.object_store,
            parsed_args.container,
            parsed_args.object,
            parsed_args.file,
            stdout=(
                self.app.stdout.buffer
                if (parsed_args.file or parsed_args.object) == '-'
                else None
            ),
        )


class SetObject(command.Command):
    _description = _("Set object properties")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'container',
            metavar='<container>',
            help=_('Modify <object> from <container>'),
        )
        parser.add_argument(
            'object',
            metavar='<object>',
            help=_('Object to modify'),
        )
        parser.add_argument(
            "--property",
            metavar="<key=value>",
            required=True,
            action=parseractions.KeyValueAction,
            help=_(
                "Set a property on this object "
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
            properties['X-Object-Meta-' + key.lower()] = value
        if properties:
            obj = client.get_object_metadata(
                parsed_args.object, container=parsed_args.container
            )
            # Qualify existing custom metadata too, so the SDK does not
            # interpret names such as content_type as system metadata.
            obj.metadata = {
                'X-Object-Meta-' + key: value
                for key, value in obj.metadata.items()
            }
            # FIXME(stephenfin): The SDK filters out empty updates before
            # merging metadata. It shouldn't do so. Workaround this by removing
            # those keys from the cached metadata so the replacement POST still
            # deletes them, including when all keys are removed.
            for key, value in properties.items():
                if not value:
                    obj.metadata.pop(key, None)
            client.set_object_metadata(obj, **properties)


class ShowObject(command.ShowOne):
    _description = _("Display object details")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'container',
            metavar='<container>',
            help=_('Display <object> from <container>'),
        )
        parser.add_argument(
            'object',
            metavar='<object>',
            help=_('Object to display'),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[Sequence[str], Iterable[Any]]:
        client = self.app.client_manager.sdk_connection.object_store
        obj = client.get_object_metadata(
            parsed_args.object, container=parsed_args.container
        )
        return _format_object(obj, common.get_account_id(client))


class UnsetObject(command.Command):
    _description = _("Unset object properties")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'container',
            metavar='<container>',
            help=_('Modify <object> from <container>'),
        )
        parser.add_argument(
            'object',
            metavar='<object>',
            help=_('Object to modify'),
        )
        parser.add_argument(
            '--property',
            metavar='<key>',
            required=True,
            action='append',
            default=[],
            help=_(
                'Property to remove from object '
                '(repeat option to remove multiple properties)'
            ),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        client = self.app.client_manager.sdk_connection.object_store
        obj = client.get_object_metadata(
            parsed_args.object, container=parsed_args.container
        )
        if not obj.metadata:
            return
        # Keep custom properties separate from system metadata when the SDK
        # builds the replacement metadata sent in the POST request.
        obj.metadata = {
            'X-Object-Meta-' + key: value
            for key, value in obj.metadata.items()
        }
        client.delete_object_metadata(
            obj,
            keys=[
                'X-Object-Meta-' + key.lower() for key in parsed_args.property
            ],
        )
