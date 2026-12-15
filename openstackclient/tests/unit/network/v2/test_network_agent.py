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

from unittest.mock import call

from osc_lib import exceptions

from openstackclient.network.v2 import network_agent
from openstackclient.tests.unit.network.v2 import fakes as network_fakes
from openstackclient.tests.unit import utils as tests_utils


class TestNetworkAgent(network_fakes.TestNetworkV2):
    def setUp(self):
        super().setUp()


class TestAddNetworkToAgent(TestNetworkAgent):
    net = network_fakes.create_one_network()
    agent = network_fakes.create_one_network_agent()

    def setUp(self):
        super().setUp()

        self.network_client.get_agent.return_value = self.agent
        self.network_client.find_network.return_value = self.net
        self.network_client.name = self.network_client.find_network.name

        self.cmd = network_agent.AddNetworkToAgent(self.app, None)

    def test_show_no_options(self):
        arglist = []
        verifylist = []

        # Missing required args should bail here
        self.assertRaises(
            tests_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_add_network_to_dhcp_agent(self):
        arglist = ['--dhcp', self.agent.id, self.net.id]
        verifylist = [
            ('dhcp', True),
            ('agent_id', self.agent.id),
            ('network', self.net.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.network_client.add_dhcp_agent_to_network.assert_called_once_with(
            self.agent, self.net
        )


class TestAddRouterAgent(TestNetworkAgent):
    _router = network_fakes.create_one_router()
    _agent = network_fakes.create_one_network_agent()

    def setUp(self):
        super().setUp()

        self.network_client.get_agent.return_value = self._agent
        self.network_client.find_router.return_value = self._router

        self.cmd = network_agent.AddRouterToAgent(self.app, None)

    def test_add_no_options(self):
        arglist = []
        verifylist = []

        # Missing agent ID will cause command to bail
        self.assertRaises(
            tests_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_add_router_required_options(self):
        arglist = [
            self._agent.id,
            self._router.id,
            '--l3',
        ]
        verifylist = [
            ('l3', True),
            ('agent_id', self._agent.id),
            ('router', self._router.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.network_client.add_router_to_agent.assert_called_with(
            self._agent, self._router, ha_chassis_priority=None
        )
        self.assertIsNone(result)

    def test_add_router_with_ha_chassis_priority(self):
        arglist = [
            self._agent.id,
            self._router.id,
            '--l3',
            '--ha-chassis-priority',
            '100',
        ]
        verifylist = [
            ('l3', True),
            ('agent_id', self._agent.id),
            ('router', self._router.id),
            ('ha_chassis_priority', 100),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.network_client.add_router_to_agent.assert_called_with(
            self._agent,
            self._router,
            ha_chassis_priority=100,
        )
        self.assertIsNone(result)


class TestDeleteNetworkAgent(TestNetworkAgent):
    network_agents = network_fakes.create_network_agents(count=2)

    def setUp(self):
        super().setUp()
        self.network_client.delete_agent.return_value = None

        # Get the command object to test
        self.cmd = network_agent.DeleteNetworkAgent(self.app, None)

    def test_network_agent_delete(self):
        arglist = [
            self.network_agents[0].id,
        ]
        verifylist = [
            ('network_agent', [self.network_agents[0].id]),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        result = self.cmd.take_action(parsed_args)
        self.network_client.delete_agent.assert_called_once_with(
            self.network_agents[0].id, ignore_missing=False
        )
        self.assertIsNone(result)

    def test_multi_network_agents_delete(self):
        arglist = []

        for n in self.network_agents:
            arglist.append(n.id)
        verifylist = [
            ('network_agent', arglist),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        result = self.cmd.take_action(parsed_args)

        calls = []
        for n in self.network_agents:
            calls.append(call(n.id, ignore_missing=False))
        self.network_client.delete_agent.assert_has_calls(calls)
        self.assertIsNone(result)

    def test_multi_network_agents_delete_with_exception(self):
        arglist = [
            self.network_agents[0].id,
            'unexist_network_agent',
        ]
        verifylist = [
            (
                'network_agent',
                [self.network_agents[0].id, 'unexist_network_agent'],
            ),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        delete_mock_result = [True, exceptions.CommandError]
        self.network_client.delete_agent.side_effect = delete_mock_result

        try:
            self.cmd.take_action(parsed_args)
            self.fail('CommandError should be raised.')
        except exceptions.CommandError as e:
            self.assertEqual('1 of 2 network agents failed to delete.', str(e))

        self.network_client.delete_agent.assert_any_call(
            self.network_agents[0].id, ignore_missing=False
        )
        self.network_client.delete_agent.assert_any_call(
            'unexist_network_agent', ignore_missing=False
        )


class TestListNetworkAgent(TestNetworkAgent):
    network_agents = network_fakes.create_network_agents(count=3)

    columns = (
        'ID',
        'Agent Type',
        'Host',
        'Availability Zone',
        'Alive',
        'State',
        'Binary',
    )
    data = []
    for agent in network_agents:
        data.append(
            (
                agent.id,
                agent.agent_type,
                agent.host,
                agent.availability_zone,
                network_agent.AliveColumn(agent.is_alive),
                network_agent.AdminStateColumn(agent.is_admin_state_up),
                agent.binary,
            )
        )

    def setUp(self):
        super().setUp()

        self.network_client.agents.return_value = self.network_agents
        self.network_client.routers_hosting_l3_agents.return_value = (
            self.network_agents
        )

        _testagent = network_fakes.create_one_network_agent()
        self.network_client.get_agent.return_value = _testagent
        self.network_client.get_agent.return_value = _testagent

        self._testnetwork = network_fakes.create_one_network()
        self.network_client.find_network.return_value = self._testnetwork
        self.network_client.network_hosting_dhcp_agents.return_value = (
            self.network_agents
        )

        self._testrouter = network_fakes.create_one_router()
        self.network_client.find_router.return_value = self._testrouter

        # Get the command object to test
        self.cmd = network_agent.ListNetworkAgent(self.app, None)

    def test_network_agents_list(self):
        arglist = []
        verifylist = []

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.agents.assert_called_once_with(**{})
        self.assertEqual(self.columns, columns)
        self.assertCountEqual(self.data, list(data))

    def test_network_agents_list_with_long_option(self):
        arglist = ['--long']
        verifylist = [('long', True)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.agents.assert_called_once_with(**{})
        self.assertEqual(self.columns, columns)
        self.assertCountEqual(self.data, list(data))

    def test_network_agents_list_pagination(self):
        arglist = [
            '--marker',
            self.network_agents[0].id,
            '--limit',
            '1',
        ]
        verifylist = [
            ('marker', self.network_agents[0].id),
            ('limit', 1),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.agents.assert_called_once_with(
            **{
                'marker': self.network_agents[0].id,
                'limit': 1,
            }
        )
        self.assertEqual(self.columns, columns)
        self.assertEqual(self.data, list(data))

    def test_network_agents_list_agent_type(self):
        arglist = [
            '--agent-type',
            'dhcp',
        ]
        verifylist = [
            ('agent_type', 'dhcp'),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.agents.assert_called_once_with(
            **{
                'agent_type': 'DHCP agent',
            }
        )
        self.assertEqual(self.columns, columns)
        self.assertCountEqual(self.data, list(data))

    def test_network_agents_list_host(self):
        arglist = [
            '--host',
            self.network_agents[0].host,
        ]
        verifylist = [
            ('host', self.network_agents[0].host),
        ]
        parsed_args = self.check_parser(self.cmd, arglist, verifylist)

        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.agents.assert_called_once_with(
            **{
                'host': self.network_agents[0].host,
            }
        )
        self.assertEqual(self.columns, columns)
        self.assertCountEqual(self.data, list(data))

    def test_network_agents_list_networks(self):
        arglist = [
            '--network',
            self._testnetwork.id,
        ]
        verifylist = [
            ('network', self._testnetwork.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.network_hosting_dhcp_agents.assert_called_once_with(
            self._testnetwork
        )
        self.assertEqual(self.columns, columns)
        self.assertCountEqual(self.data, list(data))

    def test_network_agents_list_routers(self):
        arglist = [
            '--router',
            self._testrouter.id,
        ]
        verifylist = [('router', self._testrouter.id), ('long', False)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.routers_hosting_l3_agents.assert_called_once_with(
            self._testrouter
        )

        self.assertEqual(self.columns, columns)
        self.assertCountEqual(self.data, list(data))

    def test_network_agents_list_routers_with_long_option(self):
        router_agents = [
            network_fakes.create_one_network_agent(
                attrs={'ha_state': 'active', 'ha_chassis_priority': 32767}
            ),
            network_fakes.create_one_network_agent(
                attrs={'ha_state': 'standby', 'ha_chassis_priority': 32766}
            ),
        ]
        self.network_client.routers_hosting_l3_agents.return_value = (
            router_agents
        )
        arglist = [
            '--router',
            self._testrouter.id,
            '--long',
        ]
        verifylist = [('router', self._testrouter.id), ('long', True)]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.routers_hosting_l3_agents.assert_called_once_with(
            self._testrouter
        )

        # Add the 'HA State' and 'HA Chassis Priority' columns and the
        # corresponding data.
        router_agent_columns = (
            *self.columns,
            'HA State',
            'HA Chassis Priority',
        )
        router_agent_data = [
            (
                agent.id,
                agent.agent_type,
                agent.host,
                agent.availability_zone,
                network_agent.AliveColumn(agent.is_alive),
                network_agent.AdminStateColumn(agent.is_admin_state_up),
                agent.binary,
                agent.ha_state,
                agent.ha_chassis_priority,
            )
            for agent in router_agents
        ]

        self.assertEqual(router_agent_columns, columns)
        self.assertCountEqual(router_agent_data, list(data))


class TestRemoveNetworkFromAgent(TestNetworkAgent):
    net = network_fakes.create_one_network()
    agent = network_fakes.create_one_network_agent()

    def setUp(self):
        super().setUp()

        self.network_client.get_agent.return_value = self.agent
        self.network_client.find_network.return_value = self.net
        self.network_client.name = self.network_client.find_network.name

        self.cmd = network_agent.RemoveNetworkFromAgent(self.app, None)

    def test_show_no_options(self):
        arglist = []
        verifylist = []

        # Missing required args should bail here
        self.assertRaises(
            tests_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_network_agents_list_routers_no_arg(self):
        arglist = [
            '--routers',
        ]
        verifylist = []

        # Missing required args should bail here
        self.assertRaises(
            tests_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_network_from_dhcp_agent(self):
        arglist = ['--dhcp', self.agent.id, self.net.id]
        verifylist = [
            ('dhcp', True),
            ('agent_id', self.agent.id),
            ('network', self.net.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        self.cmd.take_action(parsed_args)

        self.network_client.remove_dhcp_agent_from_network.assert_called_once_with(
            self.agent, self.net
        )


class TestRemoveRouterAgent(TestNetworkAgent):
    _router = network_fakes.create_one_router()
    _agent = network_fakes.create_one_network_agent()

    def setUp(self):
        super().setUp()

        self.network_client.get_agent.return_value = self._agent
        self.network_client.find_router.return_value = self._router

        self.cmd = network_agent.RemoveRouterFromAgent(self.app, None)

    def test_remove_no_options(self):
        arglist = []
        verifylist = []

        # Missing agent ID will cause command to bail
        self.assertRaises(
            tests_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_remove_router_required_options(self):
        arglist = [
            '--l3',
            self._agent.id,
            self._router.id,
        ]
        verifylist = [
            ('l3', True),
            ('agent_id', self._agent.id),
            ('router', self._router.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.network_client.remove_router_from_agent.assert_called_with(
            self._agent, self._router
        )
        self.assertIsNone(result)


class TestSetNetworkAgentRouter(TestNetworkAgent):
    def setUp(self):
        super().setUp()
        self._router = network_fakes.create_one_router()
        self._agent = network_fakes.create_one_network_agent()
        self.network_client.get_agent.return_value = self._agent
        self.network_client.find_router.return_value = self._router
        self.cmd = network_agent.SetNetworkAgentRouter(self.app, None)

    def test_set_no_options(self):
        arglist = []
        verifylist = []

        self.assertRaises(
            tests_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_set_router_missing_ha_chassis_priority(self):
        arglist = [
            self._agent.id,
            self._router.id,
        ]
        verifylist = []

        self.assertRaises(
            tests_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_set_router_with_ha_chassis_priority(self):
        arglist = [
            '--ha-chassis-priority',
            '200',
            self._agent.id,
            self._router.id,
        ]
        verifylist = [
            ('agent_id', self._agent.id),
            ('router', self._router.id),
            ('ha_chassis_priority', 200),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        self.network_client.update_router_in_agent.assert_called_with(
            self._agent,
            self._router,
            ha_chassis_priority=200,
        )
        self.assertIsNone(result)


class TestSetNetworkAgent(TestNetworkAgent):
    _network_agent = network_fakes.create_one_network_agent()

    def setUp(self):
        super().setUp()
        self.network_client.update_agent.return_value = None
        self.network_client.get_agent.return_value = self._network_agent

        # Get the command object to test
        self.cmd = network_agent.SetNetworkAgent(self.app, None)

    def test_set_nothing(self):
        arglist = [
            self._network_agent.id,
        ]
        verifylist = [
            ('network_agent', self._network_agent.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        attrs = {}
        self.network_client.update_agent.assert_called_once_with(
            self._network_agent, **attrs
        )
        self.assertIsNone(result)

    def test_set_all(self):
        arglist = [
            '--description',
            'new_description',
            '--enable',
            self._network_agent.id,
        ]
        verifylist = [
            ('description', 'new_description'),
            ('enable', True),
            ('disable', False),
            ('network_agent', self._network_agent.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        attrs = {
            'description': 'new_description',
            'admin_state_up': True,
            'is_admin_state_up': True,
        }
        self.network_client.update_agent.assert_called_once_with(
            self._network_agent, **attrs
        )
        self.assertIsNone(result)

    def test_set_with_disable(self):
        arglist = [
            '--disable',
            self._network_agent.id,
        ]
        verifylist = [
            ('enable', False),
            ('disable', True),
            ('network_agent', self._network_agent.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        result = self.cmd.take_action(parsed_args)

        attrs = {
            'admin_state_up': False,
            'is_admin_state_up': False,
        }
        self.network_client.update_agent.assert_called_once_with(
            self._network_agent, **attrs
        )
        self.assertIsNone(result)


class TestShowNetworkAgent(TestNetworkAgent):
    _network_agent = network_fakes.create_one_network_agent()

    columns = (
        'admin_state_up',
        'agent_type',
        'alive',
        'availability_zone',
        'binary',
        'configuration',
        'created_at',
        'description',
        'ha_chassis_priority',
        'ha_state',
        'host',
        'id',
        'last_heartbeat_at',
        'resources_synced',
        'started_at',
        'topic',
    )
    data = (
        network_agent.AdminStateColumn(_network_agent.is_admin_state_up),
        _network_agent.agent_type,
        network_agent.AliveColumn(_network_agent.is_alive),
        _network_agent.availability_zone,
        _network_agent.binary,
        _network_agent.configuration,
        _network_agent.created_at,
        _network_agent.description,
        # NOTE(ralonsoh): `ha_chassis_priority` column is still not supported
        # by the API. See LP#2103521.
        None,
        _network_agent.ha_state,
        _network_agent.host,
        _network_agent.id,
        _network_agent.last_heartbeat_at,
        _network_agent.resources_synced,
        _network_agent.started_at,
        _network_agent.topic,
    )

    def setUp(self):
        super().setUp()
        self.network_client.get_agent.return_value = self._network_agent

        # Get the command object to test
        self.cmd = network_agent.ShowNetworkAgent(self.app, None)

    def test_show_no_options(self):
        arglist = []
        verifylist = []

        # Missing required args should bail here
        self.assertRaises(
            tests_utils.ParserException,
            self.check_parser,
            self.cmd,
            arglist,
            verifylist,
        )

    def test_show_all_options(self):
        arglist = [
            self._network_agent.id,
        ]
        verifylist = [
            ('network_agent', self._network_agent.id),
        ]

        parsed_args = self.check_parser(self.cmd, arglist, verifylist)
        columns, data = self.cmd.take_action(parsed_args)

        self.network_client.get_agent.assert_called_once_with(
            self._network_agent.id
        )
        self.assertColumnsDataSubset(self.columns, self.data, columns, data)
