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

import argparse
import logging
from typing import Any, cast

from manilaclient import api_versions
from manilaclient import exceptions as manila_exceptions
from manilaclient.v2 import share_types as share_types_client
from osc_lib import exceptions
from osc_lib import utils as oscutils

from openstackclient import command
from openstackclient.common import envvars
from openstackclient.i18n import _
from openstackclient.share import utils as share_utils

LOG = logging.getLogger(__name__)

ATTRIBUTES = [
    'id',
    'name',
    'visibility',
    'is_default',
    'required_extra_specs',
    'optional_extra_specs',
    'description',
]


def find_share_type(
    manager: share_types_client.ShareTypeManager, name_or_id: str
) -> share_types_client.ShareType:
    """Find a share type without treating its name as the default alias."""
    if name_or_id != 'default':
        return cast(
            share_types_client.ShareType,
            oscutils.find_resource(manager, name_or_id),
        )

    # GET /types/default returns the configured default, which need not be
    # the share type whose name is literally 'default'.
    try:
        return cast(
            share_types_client.ShareType,
            manager.find(name=name_or_id),
        )
    except manila_exceptions.NotFound:
        raise exceptions.CommandError(
            _("No sharetype with a name or ID of '%s' exists.") % name_or_id
        )
    except manila_exceptions.NoUniqueMatch:
        raise exceptions.CommandError(
            _("More than one sharetype exists with the name '%s'.")
            % name_or_id
        )


def format_share_type(
    share_type: Any, formatter: str = 'table'
) -> dict[str, Any]:
    """Reshape a ShareType resource's _info dict for display.

    Mirrors format_share_group_type() in openstackclient/share/utils.py:
    converts the API's 'share_type_access:is_public' boolean into a
    'visibility' string, and splits extra_specs into required/optional
    buckets.

    required_extra_specs comes straight from the API response (see
    ShareType.required_extra_specs in manilaclient/v2/share_types.py,
    populated from info['required_extra_specs']) rather than being
    inferred client-side.
    """
    data: dict[str, Any] = share_type._info.copy()

    legacy_is_public = data.pop('os-share-type-access:is_public', None)
    is_public = data.pop('share_type_access:is_public', legacy_is_public)
    data['visibility'] = 'public' if is_public else 'private'

    required_extra_specs = dict(share_type.required_extra_specs or {})
    all_extra_specs = dict(data.get('extra_specs', {}) or {})
    optional_extra_specs = {
        k: v
        for k, v in all_extra_specs.items()
        if k not in required_extra_specs
    }

    if formatter == 'table':
        data['required_extra_specs'] = share_utils.format_properties(
            required_extra_specs
        )
        data['optional_extra_specs'] = share_utils.format_properties(
            optional_extra_specs
        )
    else:
        data['required_extra_specs'] = required_extra_specs
        data['optional_extra_specs'] = optional_extra_specs

    data.pop('extra_specs', None)
    data.pop('links', None)

    return data


class CreateShareType(command.ShowOne):
    """Create new share type."""

    _description = _("Create new share type")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'name',
            metavar="<name>",
            help=_('Share type name'),
        )
        parser.add_argument(
            'spec_driver_handles_share_servers',
            metavar="<spec_driver_handles_share_servers>",
            help=_(
                "Required extra specification. "
                "Valid values are 'true' and 'false'"
            ),
        )
        parser.add_argument(
            "--description",
            metavar="<description>",
            default=None,
            help=_(
                "Share type description. "
                "Available only for microversion >= 2.41."
            ),
        )
        parser.add_argument(
            "--snapshot-support",
            metavar="<snapshot_support>",
            default=None,
            help=_(
                "Boolean extra spec used for filtering of back ends "
                "by their capability to create share snapshots."
            ),
        )
        parser.add_argument(
            "--create-share-from-snapshot-support",
            metavar="<create_share_from_snapshot_support>",
            default=None,
            help=_(
                "Boolean extra spec used for filtering of back ends "
                "by their capability to create shares from snapshots."
            ),
        )
        parser.add_argument(
            "--revert-to-snapshot-support",
            metavar="<revert_to_snapshot_support>",
            default=None,
            help=_(
                "Boolean extra spec used for filtering of back ends "
                "by their capability to revert shares to snapshots. "
                "(Default is False)."
            ),
        )
        parser.add_argument(
            "--mount-snapshot-support",
            metavar="<mount_snapshot_support>",
            default=None,
            help=_(
                "Boolean extra spec used for filtering of back ends "
                "by their capability to mount share snapshots. "
                "(Default is False)."
            ),
        )
        parser.add_argument(
            "--extra-specs",
            metavar='<key=value>',
            nargs='*',
            default=None,
            help=_(
                "Extra specs key and value of share type that will be "
                "used for share type creation. OPTIONAL: Default=None. "
                "example --extra-specs thin_provisioning='<is> True', "
                "replication_type=readable."
            ),
        )
        parser.add_argument(
            '--public',
            metavar="<public>",
            default='true',
            help=_('Make type accessible to the public (default true).'),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[tuple[str, ...], tuple[Any, ...]]:
        share_client = self.app.client_manager.share

        kwargs: dict[str, Any] = {'name': parsed_args.name}

        try:
            kwargs['spec_driver_handles_share_servers'] = (
                envvars.bool_from_str(
                    parsed_args.spec_driver_handles_share_servers,
                    strict=True,
                )
            )
        except ValueError as e:
            raise exceptions.CommandError(
                f"Argument spec_driver_handles_share_servers is not valid: {e}"
            )

        if parsed_args.description is not None:
            if share_client.api_version < api_versions.APIVersion("2.41"):
                raise exceptions.CommandError(
                    "Adding description to share type "
                    "is only available with API microversion >= 2.41"
                )
            kwargs['description'] = parsed_args.description

        try:
            kwargs['is_public'] = envvars.bool_from_str(
                parsed_args.public, strict=True
            )
        except ValueError as e:
            raise exceptions.CommandError(
                f"Argument --public is not valid: {e}"
            )

        extra_specs: dict[str, Any] = {}
        if parsed_args.extra_specs:
            for item in parsed_args.extra_specs:
                key = item.split('=', 1)[0]
                if key == 'driver_handles_share_servers':
                    raise exceptions.CommandError(
                        "'driver_handles_share_servers' is already set "
                        "via the positional argument."
                    )
            extra_specs = share_utils.extract_extra_specs(
                extra_specs, parsed_args.extra_specs
            )

        bool_spec_args = {
            'snapshot_support': parsed_args.snapshot_support,
            'create_share_from_snapshot_support': (
                parsed_args.create_share_from_snapshot_support
            ),
            'revert_to_snapshot_support': (
                parsed_args.revert_to_snapshot_support
            ),
            'mount_snapshot_support': parsed_args.mount_snapshot_support,
        }
        for key, value in bool_spec_args.items():
            if value is not None:
                extra_specs = share_utils.extract_extra_specs(
                    extra_specs, [f"{key}={value}"]
                )

        kwargs['extra_specs'] = extra_specs

        share_type = share_client.share_types.create(**kwargs)
        data = format_share_type(share_type, parsed_args.formatter)

        return (
            tuple(ATTRIBUTES),
            tuple(data.get(a, '') for a in ATTRIBUTES),
        )


class DeleteShareType(command.Command):
    """Delete a share type."""

    _description = _("Delete a share type")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'share_types',
            metavar="<share_types>",
            nargs="+",
            help=_("Name or ID of the share type(s) to delete"),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        share_client = self.app.client_manager.share
        result = 0

        for share_type in parsed_args.share_types:
            try:
                share_type_obj = find_share_type(
                    share_client.share_types, share_type
                )
                share_client.share_types.delete(share_type_obj)
            except Exception as e:
                result += 1
                LOG.error(
                    "Failed to delete share type with name or ID '%s': %s",
                    share_type,
                    e,
                )

        if result > 0:
            total = len(parsed_args.share_types)
            msg = f"{result} of {total} share types failed to delete."
            raise exceptions.CommandError(msg)


class SetShareType(command.Command):
    """Set share type properties."""

    _description = _("Set share type properties")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'share_type',
            metavar="<share_type>",
            help=_("Name or ID of the share type to modify"),
        )
        parser.add_argument(
            "--extra-specs",
            metavar='<key=value>',
            nargs='*',
            default=None,
            help=_(
                "Extra specs key and value of share type that will be "
                "used for share type creation. OPTIONAL: Default=None. "
                "example --extra-specs thin_provisioning='<is> True', "
                "replication_type=readable."
            ),
        )
        parser.add_argument(
            '--public',
            metavar="<public>",
            default=None,
            help=_(
                'New visibility of the share type. If set to True, '
                'share type will be available to all projects in the '
                'cloud. Available only for microversion >= 2.50'
            ),
        )
        parser.add_argument(
            "--description",
            metavar="<description>",
            default=None,
            help=_(
                "New description of share type. "
                "Available only for microversion >= 2.50"
            ),
        )
        parser.add_argument(
            '--name',
            metavar="<name>",
            default=None,
            help=_(
                'New name of share type. '
                'Available only for microversion >= 2.50'
            ),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        share_client = self.app.client_manager.share

        share_type = find_share_type(
            share_client.share_types, parsed_args.share_type
        )

        can_update = share_client.api_version >= api_versions.APIVersion(
            '2.50'
        )

        kwargs: dict[str, Any] = {}
        for arg_name in ('name', 'description'):
            value = getattr(parsed_args, arg_name)
            if value is not None:
                if not can_update:
                    raise exceptions.CommandError(
                        f"Setting (new) {arg_name} on share type "
                        "is only available with API microversion >= 2.50"
                    )
                kwargs[arg_name] = value

        if parsed_args.public is not None:
            if not can_update:
                raise exceptions.CommandError(
                    "Setting visibility on share type "
                    "is only available with API microversion >= 2.50"
                )
            try:
                kwargs['is_public'] = envvars.bool_from_str(
                    parsed_args.public, strict=True
                )
            except ValueError as e:
                raise exceptions.CommandError(
                    f"Argument --public is not valid: {e}"
                )

        # Validate all local input before making either update request.
        extra_specs = {}
        if parsed_args.extra_specs:
            extra_specs = share_utils.extract_extra_specs(
                extra_specs={}, specs_to_add=parsed_args.extra_specs
            )

        if kwargs:
            try:
                share_type.update(**kwargs)
            except Exception as e:
                raise exceptions.CommandError(
                    f"Failed to update share type properties: {e}"
                )

        if extra_specs:
            try:
                share_type.set_keys(extra_specs)
            except Exception as e:
                raise exceptions.CommandError(
                    f"Failed to set share type extra specs: {e}"
                )


class UnsetShareType(command.Command):
    """Unset share type extra specs."""

    _description = _("Unset share type extra specs")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'share_type',
            metavar="<share_type>",
            help=_("Name or ID of the share type to modify"),
        )
        parser.add_argument(
            'extra_specs',
            metavar='<key>',
            nargs='+',
            help=_('Remove extra_specs from this share type'),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        share_client = self.app.client_manager.share

        share_type = find_share_type(
            share_client.share_types, parsed_args.share_type
        )

        try:
            share_type.unset_keys(parsed_args.extra_specs)
        except Exception as e:
            raise exceptions.CommandError(
                f"Failed to remove share type extra spec(s): {e}"
            )


class ListShareType(command.Lister):
    """List share types."""

    _description = _("List share types")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            '--all',
            action='store_true',
            default=False,
            help=_(
                'Display all share types whatever public or private. '
                'Default=False. (Admin only)'
            ),
        )
        parser.add_argument(
            '--extra-specs',
            metavar='<key=value>',
            nargs='*',
            default=None,
            help=_(
                'Filter share types with extra specs (key=value). '
                'Available only for API microversion >= 2.43. '
                'OPTIONAL: Default=None.'
            ),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[list[str], Any]:
        share_client = self.app.client_manager.share

        search_opts: dict[str, Any] = {}
        if parsed_args.extra_specs:
            if share_client.api_version < api_versions.APIVersion("2.43"):
                raise exceptions.CommandError(
                    "Filtering by 'extra_specs' is only available with "
                    "API microversion >= 2.43"
                )
            search_opts['extra_specs'] = share_utils.extract_extra_specs(
                extra_specs={}, specs_to_add=parsed_args.extra_specs
            )

        share_types = share_client.share_types.list(
            search_opts=search_opts, show_all=parsed_args.all
        )

        formatted = [
            format_share_type(s, parsed_args.formatter) for s in share_types
        ]

        columns = share_utils.format_column_headers(ATTRIBUTES)
        data = (
            tuple(item.get(a, '') for a in ATTRIBUTES) for item in formatted
        )

        return (columns, data)


class ShowShareType(command.ShowOne):
    """Display share type details."""

    _description = _("Display share type details")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'share_type',
            metavar="<share_type>",
            help=_("Share type to display (name or ID)"),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[tuple[str, ...], tuple[Any, ...]]:
        share_client = self.app.client_manager.share

        share_type = find_share_type(
            share_client.share_types, parsed_args.share_type
        )

        data = format_share_type(share_type, parsed_args.formatter)

        return (
            tuple(ATTRIBUTES),
            tuple(data.get(a, '') for a in ATTRIBUTES),
        )
