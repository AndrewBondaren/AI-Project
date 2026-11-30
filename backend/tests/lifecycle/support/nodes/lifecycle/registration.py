"""Explicit registrations for the mock Lifecycle family."""
from app.application.engine.registration.nodeRegistry import NodeRegistry
from app.application.engine.runtime.execution.pythonNodeExecutor import PythonNodeExecutor
from tests.lifecycle.support import nodeContracts as c
from tests.lifecycle.support.nodes.lifecycle.createANode import CreateANode
from tests.lifecycle.support.nodes.lifecycle.createBNode import CreateBNode
from tests.lifecycle.support.nodes.lifecycle.replaceANode import ReplaceANode
from tests.lifecycle.support.nodes.lifecycle.replaceBNode import ReplaceBNode
from tests.lifecycle.support.nodes.lifecycle.endANode import EndANode
from tests.lifecycle.support.nodes.lifecycle.endBNode import EndBNode
from tests.lifecycle.support.nodes.lifecycle.reactivateANode import ReactivateANode
from tests.lifecycle.support.nodes.lifecycle.reactivateBNode import ReactivateBNode
from tests.lifecycle.support.nodes.lifecycle.sectionABNode import SectionABNode


def register_mock_nodes(registry: NodeRegistry) -> None:
    registry.register_python(CreateANode, PythonNodeExecutor, c.CREATEA_CONTRACT)
    registry.register_python(CreateBNode, PythonNodeExecutor, c.CREATEB_CONTRACT)
    registry.register_python(ReplaceANode, PythonNodeExecutor, c.REPLACEA_CONTRACT)
    registry.register_python(ReplaceBNode, PythonNodeExecutor, c.REPLACEB_CONTRACT)
    registry.register_python(EndANode, PythonNodeExecutor, c.ENDA_CONTRACT)
    registry.register_python(EndBNode, PythonNodeExecutor, c.ENDB_CONTRACT)
    registry.register_python(ReactivateANode, PythonNodeExecutor, c.REACTIVATEA_CONTRACT)
    registry.register_python(ReactivateBNode, PythonNodeExecutor, c.REACTIVATEB_CONTRACT)
    registry.register_python(SectionABNode, PythonNodeExecutor, c.SECTIONAB_CONTRACT)
