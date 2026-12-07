import unittest

from lucid_distribution.founding import default_data_dir
from lucid_distribution.toolkit import Integration, ToolkitRegistry, ToolStatus


class TestToolkitRegistry(unittest.TestCase):
    def setUp(self):
        self.registry = ToolkitRegistry.load(default_data_dir() / "toolkit.json")

    def test_all_six_named_tools_are_registered(self):
        names = {entry.name for entry in self.registry.entries()}
        self.assertEqual(
            names,
            {
                "VariTheory",
                "fif-ears",
                "Reactor",
                "Frozen In Flames Channel Strip",
                "Scale System",
                "Kindling",
            },
        )

    def test_shipped_tools_are_marked_shipped(self):
        shipped = {entry.name for entry in self.registry.shipped()}
        self.assertIn("VariTheory", shipped)
        self.assertIn("fif-ears", shipped)
        self.assertIn("Reactor", shipped)
        self.assertIn("Scale System", shipped)

    def test_kindling_is_not_overstated(self):
        kindling = self.registry.get("Kindling")
        self.assertEqual(kindling.tool_status, ToolStatus.PARTIAL)

    def test_reactor_integration_is_interface_only(self):
        reactor = self.registry.get("reactor")
        self.assertEqual(reactor.tool_status, ToolStatus.SHIPPED)
        self.assertEqual(reactor.service_integration, Integration.INTERFACE_ONLY)
        interface_only = {e.name for e in self.registry.interface_only_integrations()}
        self.assertEqual(interface_only, {"Reactor"})


if __name__ == "__main__":
    unittest.main()
