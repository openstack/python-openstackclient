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

from unittest import mock
import uuid

from openstack.placement.v1 import resource_provider as _resource_provider
from openstack.test import fakes as sdk_fakes
from osc_lib import exceptions

from openstackclient.placement.v1 import aggregate
from openstackclient.tests.unit.placement.v1 import fakes as placement_fakes
from openstackclient.tests.unit import utils as test_utils


class TestSetAggregate(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        self.rp_uuid = str(uuid.uuid4())
        self.agg_uuid = str(uuid.uuid4())
        self.cmd = aggregate.SetAggregate(self.app, None)
        self.expected_columns = ('uuid',)

    def test_set_aggregate_no_options_v1(self):
        self.set_placement_api_version('1.1')
        rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            id=self.rp_uuid,
            aggregates=[],
        )
        self.placement_client.set_resource_provider_aggregates.return_value = (
            rp
        )

        arglist = [self.rp_uuid]
        verifylist = [('uuid', self.rp_uuid), ('aggregate', [])]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.set_resource_provider_aggregates.assert_called_once_with(
            self.rp_uuid
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual([], list(data))

    def test_set_aggregate_v1(self):
        self.set_placement_api_version('1.1')
        rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            id=self.rp_uuid,
            aggregates=[self.agg_uuid],
        )
        self.placement_client.set_resource_provider_aggregates.return_value = (
            rp
        )

        arglist = [self.rp_uuid, '--aggregate', self.agg_uuid]
        verifylist = [
            ('uuid', self.rp_uuid),
            ('aggregate', [self.agg_uuid]),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.set_resource_provider_aggregates.assert_called_once_with(
            self.rp_uuid, self.agg_uuid
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual([(self.agg_uuid,)], list(data))

    def test_set_aggregate_pre_v1(self):
        arglist = [self.rp_uuid, '--aggregate', self.agg_uuid]
        verifylist = [
            ('uuid', self.rp_uuid),
            ('aggregate', [self.agg_uuid]),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_set_aggregate_v19(self):
        self.set_placement_api_version('1.19')
        rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            id=self.rp_uuid,
            aggregates=[self.agg_uuid],
            generation=9,
        )
        updated_rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            id=self.rp_uuid,
            aggregates=[self.agg_uuid],
            generation=6,
        )
        self.placement_client.get_resource_provider.return_value = rp
        rp.set_aggregates = mock.Mock(return_value=updated_rp)

        arglist = [
            self.rp_uuid,
            '--aggregate',
            self.agg_uuid,
            '--generation',
            '5',
        ]
        verifylist = [
            ('uuid', self.rp_uuid),
            ('aggregate', [self.agg_uuid]),
            ('generation', 5),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.get_resource_provider.assert_called_once_with(
            self.rp_uuid
        )
        self.assertEqual(5, rp.generation)
        rp.set_aggregates.assert_called_once_with(
            self.placement_client, aggregates=[self.agg_uuid]
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual([(self.agg_uuid,)], list(data))

    def test_set_aggregate_v19_no_generation(self):
        self.set_placement_api_version('1.19')
        arglist = [self.rp_uuid, '--aggregate', self.agg_uuid]
        verifylist = [
            ('uuid', self.rp_uuid),
            ('aggregate', [self.agg_uuid]),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_no_input(self):
        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            [],
            [],
        )
        self.assertEqual([], self.placement_client.mock_calls)


class TestListAggregate(placement_fakes.TestPlacement):
    def setUp(self):
        super().setUp()
        self.rp_uuid = str(uuid.uuid4())
        self.agg_uuid = str(uuid.uuid4())
        self.rp = sdk_fakes.generate_fake_resource(
            _resource_provider.ResourceProvider,
            id=self.rp_uuid,
            aggregates=[self.agg_uuid],
            generation=1,
        )
        self.cmd = aggregate.ListAggregate(self.app, None)
        self.expected_columns = ('uuid',)

    def test_list_aggregate_v1(self):
        self.set_placement_api_version('1.1')
        self.placement_client.fetch_resource_provider_aggregates.return_value = self.rp

        arglist = [self.rp_uuid]
        verifylist = [('uuid', self.rp_uuid)]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.placement_client.fetch_resource_provider_aggregates.assert_called_once_with(
            self.rp_uuid
        )
        self.assertEqual(self.expected_columns, columns)
        self.assertEqual([(self.agg_uuid,)], list(data))

    def test_list_aggregate_pre_v1(self):
        arglist = [self.rp_uuid]
        verifylist = [
            ('uuid', self.rp_uuid),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.assertRaises(
            exceptions.CommandError, self.cmd.take_action, parsed_args
        )

    def test_no_input(self):
        self.assertRaises(
            test_utils.ParserException,
            self.check_parser,
            self.cmd,
            [],
            [],
        )
        self.assertEqual([], self.placement_client.mock_calls)
