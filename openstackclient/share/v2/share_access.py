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
from collections.abc import Iterable
from typing import Any

from manilaclient import api_versions
from osc_lib.cli import parseractions
from osc_lib import exceptions
from osc_lib import utils as oscutils

from openstackclient import command
from openstackclient.i18n import _
from openstackclient.share import utils as share_utils

ACCESS_RULE_ATTRIBUTES = [
    'id',
    'share_id',
    'access_level',
    'access_to',
    'access_type',
    'state',
    'access_key',
    'created_at',
    'updated_at',
    'properties',
]


class CreateShareAccessRule(command.ShowOne):
    """Create a new share access rule."""

    _description = _("Create new share access rule")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'share',
            metavar="<share>",
            help=_('Name or ID of the NAS share to modify.'),
        )
        parser.add_argument(
            'access_type',
            metavar="<access_type>",
            help=_(
                'Access rule type (only "ip", "user" (user or group), '
                '"cert" or "cephx" are supported).'
            ),
        )
        parser.add_argument(
            'access_to',
            metavar="<access_to>",
            help=_('Value that defines access.'),
        )
        parser.add_argument(
            '--properties',
            type=str,
            nargs='*',
            metavar='<key=value>',
            help=_(
                'Space separated list of key=value pairs of properties. '
                'OPTIONAL: Default=None. '
                'Available only for API microversion >= 2.45.'
            ),
        )
        parser.add_argument(
            '--access-level',
            metavar="<access_level>",
            type=str,
            default=None,
            choices=['rw', 'ro'],
            help=_(
                'Share access level ("rw" and "ro" access levels '
                'are supported). Defaults to rw.'
            ),
        )
        parser.add_argument(
            "--wait",
            action='store_true',
            help=_(
                "Wait for share access rule creation. "
                "Only available with API version >= 2.45."
            ),
        )
        parser.add_argument(
            "--lock-visibility",
            action='store_true',
            default=False,
            help=_(
                "Whether the sensitive fields of the access rule are "
                "redacted to other users. Only available with API "
                "version >= 2.82."
            ),
        )
        parser.add_argument(
            "--lock-deletion",
            action='store_true',
            default=False,
            help=_(
                "When enabled, a 'delete' lock will be placed against the "
                "rule and the rule cannot be deleted while the lock "
                "exists. Only available with API version >= 2.82."
            ),
        )
        parser.add_argument(
            '--lock-reason',
            metavar="<lock_reason>",
            type=str,
            default=None,
            help=_(
                "Reason for locking the access rule. Should only be "
                "provided alongside a deletion or visibility lock. "
                "Only available with API version >= 2.82."
            ),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[list[str], tuple[Any, ...]]:
        share_client = self.app.client_manager.share

        if (
            parsed_args.wait
            and share_client.api_version < api_versions.APIVersion("2.45")
        ):
            raise exceptions.CommandError(
                "Waiting for share access rule creation is only available "
                "with API microversion 2.45 and higher."
            )

        share = oscutils.find_resource(share_client.shares, parsed_args.share)

        lock_kwargs = {}
        if parsed_args.lock_visibility:
            lock_kwargs['lock_visibility'] = parsed_args.lock_visibility
        if parsed_args.lock_deletion:
            lock_kwargs['lock_deletion'] = parsed_args.lock_deletion
        if parsed_args.lock_reason:
            lock_kwargs['lock_reason'] = parsed_args.lock_reason

        if lock_kwargs and share_client.api_version < api_versions.APIVersion(
            "2.82"
        ):
            raise exceptions.CommandError(
                "Restricted access rules are only available starting "
                "from API version 2.82."
            )

        if lock_kwargs.get('lock_reason') and not (
            lock_kwargs.get('lock_visibility')
            or lock_kwargs.get('lock_deletion')
        ):
            raise exceptions.CommandError(
                "Lock reason can only be set while locking the deletion "
                "or visibility."
            )

        properties = {}
        if parsed_args.properties:
            if share_client.api_version >= api_versions.APIVersion("2.45"):
                properties = share_utils.extract_properties(
                    parsed_args.properties
                )
            else:
                raise exceptions.CommandError(
                    "Adding properties to access rules is supported only "
                    "with API microversion 2.45 and beyond."
                )

        try:
            access_rule = share.allow(
                access_type=parsed_args.access_type,
                access=parsed_args.access_to,
                access_level=parsed_args.access_level,
                metadata=properties,
                **lock_kwargs,
            )
        except Exception as e:
            raise exceptions.CommandError(
                f"Failed to create access rule for share "
                f"'{parsed_args.share}': {e}"
            )

        if parsed_args.wait:
            if not oscutils.wait_for_status(
                status_f=share_client.share_access_rules.get,
                res_id=access_rule['id'],
                status_field='state',
            ):
                raise exceptions.CommandError(
                    f"Share access rule '{access_rule['id']}' is in "
                    f"error state."
                )
            access_rule = oscutils.find_resource(
                share_client.share_access_rules, access_rule['id']
            )._info

        access_rule['properties'] = share_utils.format_properties(
            access_rule.pop('metadata', {})
        )

        return (
            ACCESS_RULE_ATTRIBUTES,
            oscutils.get_dict_properties(access_rule, ACCESS_RULE_ATTRIBUTES),
        )


class DeleteShareAccessRule(command.Command):
    """Delete a share access rule."""

    _description = _("Delete a share access rule")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'share',
            metavar="<share>",
            help=_('Name or ID of the NAS share to modify.'),
        )
        parser.add_argument(
            'id',
            metavar="<id>",
            help=_('ID of the access rule to be deleted.'),
        )
        parser.add_argument(
            "--wait",
            action='store_true',
            default=False,
            help=_(
                "Wait for share access rule deletion. "
                "Only available with API version >= 2.45."
            ),
        )
        parser.add_argument(
            "--unrestrict",
            action='store_true',
            default=False,
            help=_(
                "Seek access rule deletion despite restrictions. Only "
                "available with API version >= 2.82."
            ),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        share_client = self.app.client_manager.share

        if (
            parsed_args.wait
            and share_client.api_version < api_versions.APIVersion("2.45")
        ):
            raise exceptions.CommandError(
                "Waiting for share access rule deletion is only available "
                "with API microversion 2.45 and higher."
            )

        share = oscutils.find_resource(share_client.shares, parsed_args.share)

        kwargs = {}
        if parsed_args.unrestrict:
            if share_client.api_version < api_versions.APIVersion("2.82"):
                raise exceptions.CommandError(
                    "Restricted access rules are only available starting "
                    "from API version 2.82."
                )
            kwargs['unrestrict'] = True

        try:
            share.deny(parsed_args.id, **kwargs)
            if parsed_args.wait:
                if not oscutils.wait_for_delete(
                    manager=share_client.share_access_rules,
                    res_id=parsed_args.id,
                    status_field='state',
                ):
                    raise exceptions.CommandError(
                        'access rule entered an error state or timed out '
                        'while waiting for deletion'
                    )
        except Exception as e:
            raise exceptions.CommandError(
                f"Failed to delete share access rule '{parsed_args.id}' "
                f"for share '{parsed_args.share}': {e}"
            )


class ListShareAccessRule(command.Lister):
    """List share access rules."""

    _description = _("List share access rules")

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'share', metavar="<share>", help=_('Name or ID of the share.')
        )
        parser.add_argument(
            '--properties',
            type=str,
            nargs='*',
            metavar='<key=value>',
            default=None,
            help=_(
                'Filter results by properties (key=value). '
                'OPTIONAL: Default=None. '
                'Available only for API microversion >= 2.45.'
            ),
        )
        parser.add_argument(
            "--access-type",
            metavar="<access_type>",
            default=None,
            help=_(
                "Filter access rules by the access type. Available only "
                "for API microversion >= 2.82."
            ),
        )
        parser.add_argument(
            "--access-key",
            metavar="<access_key>",
            default=None,
            help=_(
                "Filter access rules by the access key. Available only "
                "for API microversion >= 2.82."
            ),
        )
        parser.add_argument(
            "--access-to",
            metavar="<access_to>",
            default=None,
            help=_(
                "Filter access rules by the access to field. Available "
                "only for API microversion >= 2.82."
            ),
        )
        parser.add_argument(
            "--access-level",
            metavar="<access_level>",
            default=None,
            help=_(
                "Filter access rules by the access level. Available "
                "only for API microversion >= 2.82."
            ),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[list[str], Iterable[tuple[Any, ...]]]:
        share_client = self.app.client_manager.share

        share = oscutils.find_resource(share_client.shares, parsed_args.share)

        extended_filters = {
            'access_type': parsed_args.access_type,
            'access_key': parsed_args.access_key,
            'access_to': parsed_args.access_to,
            'access_level': parsed_args.access_level,
        }

        if any(
            extended_filters.values()
        ) and share_client.api_version < api_versions.APIVersion("2.82"):
            raise exceptions.CommandError(
                "Filtering access rules by access_type, access_key, "
                "access_to and access_level is available starting from "
                "API version 2.82."
            )

        search_opts: dict[str, Any] = {}
        if share_client.api_version >= api_versions.APIVersion("2.82"):
            for key, value in extended_filters.items():
                if value:
                    search_opts[key] = value

        if share_client.api_version >= api_versions.APIVersion("2.45"):
            if parsed_args.properties:
                search_opts['metadata'] = share_utils.extract_properties(
                    parsed_args.properties
                )
            access_list = share_client.share_access_rules.access_list(
                share, search_opts
            )
        elif parsed_args.properties:
            raise exceptions.CommandError(
                "Filtering access rules by properties is supported only "
                "with API microversion 2.45 and beyond."
            )
        else:
            access_list = share.access_list()

        columns = [
            'ID',
            'Access Type',
            'Access To',
            'Access Level',
            'State',
        ]
        if share_client.api_version >= api_versions.APIVersion("2.21"):
            columns.append('Access Key')
        if share_client.api_version >= api_versions.APIVersion("2.33"):
            columns.append('Created At')
            columns.append('Updated At')

        data = (oscutils.get_item_properties(a, columns) for a in access_list)

        return (columns, data)


class ShowShareAccessRule(command.ShowOne):
    """Display a share access rule."""

    _description = _(
        "Display a share access rule. Available for API "
        "microversion 2.45 and higher."
    )

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'access_id',
            metavar="<access-id>",
            help=_('ID of the NAS share access rule.'),
        )
        return parser

    def take_action(
        self, parsed_args: argparse.Namespace
    ) -> tuple[list[str], tuple[Any, ...]]:
        share_client = self.app.client_manager.share

        if share_client.api_version < api_versions.APIVersion("2.45"):
            raise exceptions.CommandError(
                "Displaying share access rule details is only available "
                "with API microversion 2.45 and higher."
            )

        access_rule = share_client.share_access_rules.get(
            parsed_args.access_id
        )
        access_rule._info['properties'] = share_utils.format_properties(
            access_rule._info.pop('metadata', {})
        )

        return (
            ACCESS_RULE_ATTRIBUTES,
            oscutils.get_dict_properties(
                access_rule._info, ACCESS_RULE_ATTRIBUTES
            ),
        )


class SetShareAccessRule(command.Command):
    """Set properties on a share access rule."""

    _description = _(
        "Set properties on a share access rule. Available for API "
        "microversion 2.45 and higher."
    )

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'access_id',
            metavar="<access-id>",
            help=_('ID of the NAS share access rule.'),
        )
        parser.add_argument(
            '--property',
            metavar='<key=value>',
            default={},
            action=parseractions.KeyValueAction,
            help=_(
                'Set a property on this share access rule. '
                '(Repeat option to set multiple properties.) '
                'Available only for API microversion >= 2.45.'
            ),
        )
        parser.add_argument(
            "--access-level",
            metavar="<access_level>",
            default=None,
            choices=['rw', 'ro'],
            help=_(
                'Share access level ("rw" and "ro" access levels '
                'are supported) to set. Available only for API '
                'microversion >= 2.88.'
            ),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        share_client = self.app.client_manager.share

        if (
            parsed_args.property
            and share_client.api_version < api_versions.APIVersion("2.45")
        ):
            raise exceptions.CommandError(
                "Setting properties on an access rule is supported only "
                "with API microversion 2.45 and higher."
            )

        if (
            parsed_args.access_level
            and share_client.api_version < api_versions.APIVersion("2.88")
        ):
            raise exceptions.CommandError(
                "Setting access level on an access rule is supported "
                "only with API microversion 2.88 and higher."
            )

        access_rule = share_client.share_access_rules.get(
            parsed_args.access_id
        )

        if parsed_args.property:
            try:
                share_client.share_access_rules.set_metadata(
                    access_rule, parsed_args.property
                )
            except Exception as e:
                raise exceptions.CommandError(
                    f"Failed to set properties on share access rule "
                    f"'{access_rule.id}': {e}"
                )

        if parsed_args.access_level:
            try:
                share_client.share_access_rules.set_access_level(
                    access_rule, parsed_args.access_level
                )
            except Exception as e:
                raise exceptions.CommandError(
                    f"Failed to set access level on share access rule "
                    f"'{access_rule.id}': {e}"
                )


class UnsetShareAccessRule(command.Command):
    """Unset properties on a share access rule."""

    _description = _(
        "Unset properties on a share access rule. Available for API "
        "microversion 2.45 and higher."
    )

    def get_parser(self, prog_name: str) -> argparse.ArgumentParser:
        parser = super().get_parser(prog_name)
        parser.add_argument(
            'access_id',
            metavar="<access-id>",
            help=_('ID of the NAS share access rule.'),
        )
        parser.add_argument(
            '--property',
            metavar='<key>',
            action='append',
            help=_(
                'Remove a property from the share access rule. '
                '(Repeat option to remove multiple properties.) '
                'Available only for API microversion >= 2.45.'
            ),
        )
        return parser

    def take_action(self, parsed_args: argparse.Namespace) -> None:
        share_client = self.app.client_manager.share

        if share_client.api_version < api_versions.APIVersion("2.45"):
            raise exceptions.CommandError(
                "Unsetting properties on an access rule is available "
                "only for API microversion 2.45 and higher."
            )

        if not parsed_args.property:
            raise exceptions.CommandError(
                "Please specify '--property <key>' to unset a property."
            )

        access_rule = share_client.share_access_rules.get(
            parsed_args.access_id
        )
        try:
            share_client.share_access_rules.unset_metadata(
                access_rule, parsed_args.property
            )
        except Exception as e:
            raise exceptions.CommandError(
                f"Failed to unset properties on share access rule "
                f"'{access_rule.id}': {e}"
            )
